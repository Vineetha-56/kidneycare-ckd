import os
import json
import pickle
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import MinMaxScaler, OrdinalEncoder
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, roc_auc_score, brier_score_loss, log_loss
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, 'data', 'kidney_disease.csv')
PIPELINE_PATH = os.path.join(BASE_DIR, 'models', 'ckd_clinical_pipeline.pkl')
REPORT_PATH = os.path.join(BASE_DIR, 'models', 'evaluation_report.json')

NUMERIC_FEATURES = ['age', 'bp', 'bgr', 'bu', 'sc', 'sod', 'pot', 'hemo']
ORDINAL_FEATURES = ['sg', 'al', 'su']
NOMINAL_FEATURES = ['htn', 'dm', 'pe', 'ane']
ALL_FEATURES = NUMERIC_FEATURES + ORDINAL_FEATURES + NOMINAL_FEATURES


def load_and_clean_dataset(csv_path=DATA_PATH):
    df = pd.read_csv(csv_path).replace('?', np.nan)
    for col in df.select_dtypes(include='object').columns:
        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

    for c in NUMERIC_FEATURES + ORDINAL_FEATURES:
        df[c] = pd.to_numeric(df[c], errors='coerce')

    df['target'] = df['classification'].str.lower().str.strip().map({'ckd': 1, 'notckd': 0})
    df = df.dropna(subset=['target']).reset_index(drop=True)
    df['target'] = df['target'].astype(int)
    return df


def build_pipeline():
    preprocessor = ColumnTransformer([
        ('num', Pipeline([
            ('imp', SimpleImputer(strategy='median')),
            ('scale', MinMaxScaler())
        ]), NUMERIC_FEATURES),
        ('ord', Pipeline([
            ('imp', SimpleImputer(strategy='median'))
        ]), ORDINAL_FEATURES),
        ('nom', Pipeline([
            ('imp', SimpleImputer(strategy='most_frequent')),
            ('enc', OrdinalEncoder(
                categories=[['no', 'yes']] * len(NOMINAL_FEATURES),
                handle_unknown='use_encoded_value',
                unknown_value=-1
            ))
        ]), NOMINAL_FEATURES),
    ])

    base_xgb = xgb.XGBClassifier(
        n_estimators=100,
        learning_rate=0.05,
        max_depth=2,
        reg_lambda=5.0,
        reg_alpha=0.5,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric='logloss',
        random_state=42
    )

    calibrated_clf = CalibratedClassifierCV(
        estimator=base_xgb,
        method='sigmoid',
        cv=5
    )

    return Pipeline([
        ('prep', preprocessor),
        ('clf', calibrated_clf)
    ])


def train_and_evaluate():
    df = load_and_clean_dataset()
    X = df[ALL_FEATURES].copy()
    y = df['target'].copy()

    # Data quality & leakage audit
    dup_excl_id = int(df.drop(columns=['id'], errors='ignore').duplicated().sum())
    class_counts = {int(k): int(v) for k, v in y.value_counts().to_dict().items()}

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=42
    )

    train_test_overlap = int(len(pd.merge(X_train.drop_duplicates(), X_test.drop_duplicates(), how='inner')))

    pipeline = build_pipeline()

    # 5-fold stratified CV on training set only (zero test leakage)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_acc = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring='accuracy')
    cv_auc = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring='roc_auc')
    cv_brier = -cross_val_score(pipeline, X_train, y_train, cv=cv, scoring='neg_brier_score')

    # Fit on training set and evaluate on untouched test set
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)
    y_prob = pipeline.predict_proba(X_test)[:, 1]

    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
    spec = tn / (tn + fp)

    prob_true, prob_pred = calibration_curve(y_test, y_prob, n_bins=5, strategy='quantile')

    report = {
        "dataset": {
            "total_records": int(len(df)),
            "train_records": int(len(X_train)),
            "test_records": int(len(X_test)),
            "class_balance": {"ckd": class_counts.get(1, 0), "not_ckd": class_counts.get(0, 0)},
            "duplicate_rows_excluding_id": dup_excl_id,
            "train_test_duplicate_overlap": train_test_overlap,
            "features_used": ALL_FEATURES,
        },
        "cross_validation_5fold": {
            "accuracy_mean": round(float(cv_acc.mean()), 4),
            "accuracy_std": round(float(cv_acc.std()), 4),
            "roc_auc_mean": round(float(cv_auc.mean()), 4),
            "brier_score_mean": round(float(cv_brier.mean()), 4),
        },
        "test_set_evaluation": {
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred)), 4),
            "recall_sensitivity": round(float(recall_score(y_test, y_pred)), 4),
            "specificity": round(float(spec), 4),
            "f1_score": round(float(f1_score(y_test, y_pred)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
            "brier_score": round(float(brier_score_loss(y_test, y_prob)), 4),
            "log_loss": round(float(log_loss(y_test, y_prob)), 4),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
            "calibration_bins": {
                "mean_predicted_prob": [round(float(x), 4) for x in prob_pred],
                "fraction_positives": [round(float(x), 4) for x in prob_true],
            }
        }
    }

    with open(PIPELINE_PATH, 'wb') as f:
        pickle.dump({
            "pipeline": pipeline,
            "features": ALL_FEATURES,
            "numeric_features": NUMERIC_FEATURES,
            "ordinal_features": ORDINAL_FEATURES,
            "nominal_features": NOMINAL_FEATURES,
            "evaluation": report
        }, f)

    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)

    print("Saved calibrated pipeline to:", PIPELINE_PATH)
    print("Evaluation Report:\n", json.dumps(report, indent=2))


if __name__ == '__main__':
    train_and_evaluate()
