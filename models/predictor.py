import os
import pickle
import numpy as np
import pandas as pd
import xgboost as xgb

PIPELINE_PATH = os.path.join(os.path.dirname(__file__), 'ckd_clinical_pipeline.pkl')

NUMERIC_FEATURES = ['age', 'bp', 'bgr', 'bu', 'sc', 'sod', 'pot', 'hemo']
ORDINAL_FEATURES = ['sg', 'al', 'su']
NOMINAL_FEATURES = ['htn', 'dm', 'pe', 'ane']
ALL_FEATURES = NUMERIC_FEATURES + ORDINAL_FEATURES + NOMINAL_FEATURES

# Valid clinical bounds for input validation
CLINICAL_BOUNDS = {
    'age': (1.0, 120.0, 'Age (Years)'),
    'bp': (40.0, 220.0, 'Blood Pressure (mmHg)'),
    'bgr': (20.0, 600.0, 'Blood Glucose (mg/dL)'),
    'bu': (1.0, 450.0, 'Blood Urea (mg/dL)'),
    'sc': (0.2, 80.0, 'Serum Creatinine (mg/dL)'),
    'sod': (4.0, 175.0, 'Sodium (mEq/L)'),
    'pot': (2.0, 50.0, 'Potassium (mEq/L)'),
    'hemo': (2.5, 22.0, 'Hemoglobin (g/dL)'),
    'sg': (1.000, 1.035, 'Urine Specific Gravity'),
    'al': (0.0, 5.0, 'Urine Albumin (0-5)'),
    'su': (0.0, 5.0, 'Urine Sugar (0-5)'),
}

FEATURE_LABELS = {
    'age': ('Age', 'yrs'),
    'bp': ('Blood Pressure', 'mmHg'),
    'bgr': ('Blood Glucose', 'mg/dL'),
    'bu': ('Blood Urea', 'mg/dL'),
    'sc': ('Serum Creatinine', 'mg/dL'),
    'sod': ('Sodium', 'mEq/L'),
    'pot': ('Potassium', 'mEq/L'),
    'hemo': ('Hemoglobin', 'g/dL'),
    'sg': ('Urine Specific Gravity', ''),
    'al': ('Urine Albumin', 'scale 0-5'),
    'su': ('Urine Sugar', 'scale 0-5'),
    'htn': ('Hypertension', ''),
    'dm': ('Diabetes Mellitus', ''),
    'pe': ('Pedal Edema', ''),
    'ane': ('Anemia', ''),
}


class CKDPredictor:
    def __init__(self, pipeline_path=PIPELINE_PATH):
        self.pipeline_path = pipeline_path
        self.pipeline = None
        self.features = ALL_FEATURES
        self.evaluation = {}
        self._load_pipeline()

    def _load_pipeline(self):
        if not os.path.exists(self.pipeline_path):
            from models.train_pipeline import train_and_evaluate
            train_and_evaluate()

        with open(self.pipeline_path, 'rb') as f:
            bundle = pickle.load(f)

        self.pipeline = bundle['pipeline']
        self.features = bundle.get('features', ALL_FEATURES)
        self.evaluation = bundle.get('evaluation', {})

    def _parse_yes_no(self, raw_val, field_label):
        if raw_val is None or str(raw_val).strip() == '':
            return np.nan
        val = str(raw_val).strip().lower()
        if val in ('yes', '1', 'true', 'y'):
            return 'yes'
        if val in ('no', '0', 'false', 'n'):
            return 'no'
        raise ValueError(f"Invalid value for {field_label}. Expected 'Yes' or 'No'.")

    def _parse_numeric(self, raw_val, key, required=False):
        low, high, label = CLINICAL_BOUNDS[key]
        if raw_val is None or str(raw_val).strip() == '':
            if required:
                raise ValueError(f"{label} is required.")
            return np.nan
        try:
            num = float(raw_val)
        except (ValueError, TypeError):
            raise ValueError(f"{label} must be a valid number.")
        if np.isnan(num) or num < low or num > high:
            raise ValueError(f"{label} must be between {low} and {high}.")
        return num

    def validate_and_prepare(self, raw_data):
        """
        Validates submitted clinical inputs and builds a single-row DataFrame
        in the exact feature order expected by the trained pipeline.
        """
        if not isinstance(raw_data, dict):
            raise ValueError("Invalid request payload.")

        # Map patient_age -> age if age not explicitly set
        age_raw = raw_data.get('age', raw_data.get('patient_age'))

        cleaned = {}
        provided_fields = set()

        # Primary required indicators
        cleaned['hemo'] = self._parse_numeric(raw_data.get('hemo'), 'hemo', required=True)
        provided_fields.add('hemo')

        cleaned['sg'] = self._parse_numeric(raw_data.get('sg'), 'sg', required=True)
        provided_fields.add('sg')

        htn_parsed = self._parse_yes_no(raw_data.get('htn'), 'Hypertension')
        if pd.isna(htn_parsed):
            raise ValueError("Hypertension status is required.")
        cleaned['htn'] = htn_parsed
        provided_fields.add('htn')

        # Other numeric / ordinal features (validated if supplied; np.nan if omitted)
        cleaned['age'] = self._parse_numeric(age_raw, 'age', required=False)
        if not pd.isna(cleaned['age']):
            provided_fields.add('age')

        for key in ['bp', 'bgr', 'bu', 'sc', 'sod', 'pot', 'al', 'su']:
            cleaned[key] = self._parse_numeric(raw_data.get(key), key, required=False)
            if not pd.isna(cleaned[key]):
                provided_fields.add(key)

        # Other nominal features
        for key, label in [('dm', 'Diabetes Mellitus'), ('pe', 'Pedal Edema'), ('ane', 'Anemia')]:
            val = self._parse_yes_no(raw_data.get(key), label)
            cleaned[key] = val
            if not pd.isna(val):
                provided_fields.add(key)

        df_row = pd.DataFrame([cleaned])[self.features]
        return df_row, cleaned, provided_fields

    def _compute_feature_impacts(self, df_row, cleaned, provided_fields):
        """
        Computes mean TreeSHAP log-odds contributions across the calibrated CV base estimators
        and translates them into plain-English clinical factor explanations.
        """
        prep = self.pipeline.named_steps['prep']
        cal_clf = self.pipeline.named_steps['clf']

        X_proc = prep.transform(df_row)
        dmat = xgb.DMatrix(X_proc)

        shap_folds = np.mean(
            [cc.estimator.get_booster().predict(dmat, pred_contribs=True) for cc in cal_clf.calibrated_classifiers_],
            axis=0
        )[0]

        shap_map = {feat: float(shap_folds[idx]) for idx, feat in enumerate(self.features)}

        # Prioritize factors the patient actually submitted, sorted by contribution magnitude
        factors = []
        for feat in self.features:
            if feat not in provided_fields:
                continue
            val_contrib = shap_map[feat]
            if abs(val_contrib) < 0.03:
                continue

            title, unit = FEATURE_LABELS.get(feat, (feat, ''))
            raw_v = cleaned[feat]
            if isinstance(raw_v, str):
                display_val = raw_v.capitalize()
            elif feat == 'sg':
                display_val = f"{raw_v:.3f}"
            elif feat in ('al', 'su', 'age', 'bp', 'bgr', 'bu'):
                display_val = f"{int(raw_v) if float(raw_v).is_integer() else round(raw_v, 1)}{(' ' + unit) if unit else ''}"
            else:
                display_val = f"{round(raw_v, 2)}{(' ' + unit) if unit else ''}"

            direction = "increases" if val_contrib > 0 else "lowers"
            strength = "strongly" if abs(val_contrib) >= 0.8 else ("moderately" if abs(val_contrib) >= 0.25 else "slightly")

            factors.append({
                "feature": feat,
                "label": f"{title}: {display_val}",
                "contribution": round(val_contrib, 4),
                "direction": "risk" if val_contrib > 0 else "protective",
                "impact_text": "Increases CKD Risk" if val_contrib > 0 else "Within Healthy Range",
                "summary": f"{title} ({display_val}) {strength} {direction} the estimated CKD risk."
            })

        factors.sort(key=lambda x: abs(x['contribution']), reverse=True)
        return shap_map, factors[:6]

    def predict(self, raw_data):
        if self.pipeline is None:
            self._load_pipeline()

        df_row, cleaned, provided_fields = self.validate_and_prepare(raw_data)

        prob_ckd = float(self.pipeline.predict_proba(df_row)[0, 1])
        prob_normal = float(1.0 - prob_ckd)
        prediction = 1 if prob_ckd >= 0.5 else 0

        if prob_ckd >= 0.70:
            risk_level = "High Risk"
            risk_color = "danger"
            status_text = "CKD Detected"
        elif prob_ckd >= 0.50:
            risk_level = "Moderate Risk"
            risk_color = "warning"
            status_text = "CKD Detected (Borderline Risk)"
        elif prob_ckd >= 0.30:
            risk_level = "Low-Moderate Risk"
            risk_color = "warning"
            status_text = "CKD Not Detected (Monitor Closely)"
        else:
            risk_level = "Low Risk"
            risk_color = "success"
            status_text = "CKD Not Detected"

        shap_map, key_factors = self._compute_feature_impacts(df_row, cleaned, provided_fields)

        return {
            "prediction": prediction,
            "prediction_label": "CKD Detected" if prediction == 1 else "CKD Not Detected",
            "status_text": status_text,
            "probability_ckd": round(prob_ckd, 4),
            "probability_ckd_percent": round(prob_ckd * 100, 1),
            "probability_normal_percent": round(prob_normal * 100, 1),
            "risk_level": risk_level,
            "risk_color": risk_color,
            "submitted_parameters": {
                k: (None if pd.isna(v) else v) for k, v in cleaned.items() if k in provided_fields
            },
            "explainability": {
                "shap_values": {k: round(v, 4) for k, v in shap_map.items() if k in provided_fields},
                "insights": key_factors
            },
            "disclaimer": (
                "This result is generated by an AI-based health screening tool for informational support only "
                "and is NOT a medical diagnosis. Please consult a qualified physician or nephrologist for "
                "clinical evaluation and confirmatory laboratory testing."
            )
        }


ckd_predictor = CKDPredictor()
