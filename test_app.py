import json
import os
import sys
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, roc_auc_score, brier_score_loss

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from db import db_manager
from models.predictor import ckd_predictor
from models.train_pipeline import load_and_clean_dataset, ALL_FEATURES


def test_independent_labeled_test_set():
    """Verify genuine performance on the 120 unseen stratified test records."""
    df = load_and_clean_dataset()
    _, X_test, _, y_test = train_test_split(
        df[ALL_FEATURES], df['target'], test_size=0.30, stratify=df['target'], random_state=42
    )
    preds = []
    probs = []
    for _, row in X_test.iterrows():
        payload = {k: (None if pd.isna(row[k]) else row[k]) for k in ALL_FEATURES}
        if payload['hemo'] is None:
            payload['hemo'] = 12.6
        if payload['sg'] is None:
            payload['sg'] = 1.020
        if payload['htn'] is None:
            payload['htn'] = 'no'
        res = ckd_predictor.predict(payload)
        preds.append(res['prediction'])
        probs.append(res['probability_ckd'])

    acc = accuracy_score(y_test, preds)
    rec = recall_score(y_test, preds)
    prec = precision_score(y_test, preds)
    tn, fp, fn, tp = confusion_matrix(y_test, preds).ravel()
    spec = tn / (tn + fp)
    f1 = f1_score(y_test, preds)
    auc = roc_auc_score(y_test, probs)
    brier = brier_score_loss(y_test, probs)

    print(f"Independent Test Set (n={len(y_test)}): Acc={acc:.4f}, Prec={prec:.4f}, Rec={rec:.4f}, Spec={spec:.4f}, F1={f1:.4f}, AUC={auc:.4f}, Brier={brier:.4f}")
    assert acc >= 0.90
    assert brier < 0.05


def test_distinct_patient_predictions():
    """Different patient profiles must yield distinct, medically sensible probabilities."""
    healthy = ckd_predictor.predict({
        'age': 34, 'bp': 70, 'bgr': 95, 'bu': 22, 'sc': 0.8,
        'sod': 140, 'pot': 4.2, 'hemo': 15.6, 'sg': 1.025,
        'al': 0, 'su': 0, 'htn': 'no', 'dm': 'no', 'pe': 'no', 'ane': 'no'
    })
    borderline = ckd_predictor.predict({
        'age': 50, 'bp': 80, 'bgr': 115, 'bu': 34, 'sc': 1.1,
        'sod': 138, 'pot': 4.5, 'hemo': 12.2, 'sg': 1.020,
        'al': 0, 'su': 0, 'htn': 'no', 'dm': 'no', 'pe': 'no', 'ane': 'no'
    })
    creat_high = ckd_predictor.predict({
        'age': 52, 'bp': 90, 'bgr': 150, 'bu': 60, 'sc': 3.2,
        'sod': 135, 'pot': 5.0, 'hemo': 13.8, 'sg': 1.020,
        'al': 3, 'su': 1, 'htn': 'no', 'dm': 'yes', 'pe': 'no', 'ane': 'no'
    })
    severe = ckd_predictor.predict({
        'age': 62, 'bp': 95, 'bgr': 180, 'bu': 68, 'sc': 3.9,
        'sod': 132, 'pot': 5.4, 'hemo': 7.2, 'sg': 1.010,
        'al': 3, 'su': 2, 'htn': 'yes', 'dm': 'yes', 'pe': 'yes', 'ane': 'yes'
    })

    print("Distinct patient risk probabilities:",
          healthy['probability_ckd_percent'],
          borderline['probability_ckd_percent'],
          creat_high['probability_ckd_percent'],
          severe['probability_ckd_percent'])

    assert healthy['prediction'] == 0
    assert healthy['probability_ckd_percent'] < 20.0
    assert creat_high['prediction'] == 1
    assert severe['prediction'] == 1
    assert healthy['probability_ckd'] < borderline['probability_ckd'] < severe['probability_ckd']
    assert 'disclaimer' in healthy


def test_public_and_protected_routes_and_no_demo_login():
    client = app.test_client()

    # Public pages return 200
    for r in ['/', '/predict', '/about', '/contact', '/login', '/register']:
        resp = client.get(r)
        assert resp.status_code == 200, f"Public route {r} failed with status {resp.status_code}"

    # Protected dashboard redirects to login when unauthenticated
    dash_unauth = client.get('/dashboard')
    assert dash_unauth.status_code == 302
    assert '/login' in dash_unauth.headers.get('Location', '')

    # Protected APIs reject unauthenticated callers with 401
    assert client.get('/api/stats').status_code == 401
    assert client.get('/api/predictions').status_code == 401
    assert client.get('/api/reports/download/1').status_code == 401

    # Verify demo login is completely removed from login page and auth.js
    login_html = client.get('/login').get_data(as_text=True)
    assert 'btn-fill-demo' not in login_html
    assert 'Demo Login' not in login_html
    assert 'dr.vineetha' not in login_html

    auth_js_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'js', 'auth.js')
    with open(auth_js_path, 'r', encoding='utf-8') as f:
        auth_js = f.read()
    assert 'initDemoLogin' not in auth_js
    assert 'Password@123' not in auth_js
    assert 'dr.vineetha' not in auth_js


def test_auth_validation_predict_and_dashboard():
    client = app.test_client()
    email = f"verify_user_{int(os.getpid())}@example.test"
    password = "RealUserPass!2026"

    try:
        # 1. Invalid login attempts before registration must fail with 401
        bad_user = client.post('/api/auth/login', json={'email': email, 'password': password})
        assert bad_user.status_code == 401

        # 2. Register genuine user
        reg_resp = client.post('/api/auth/register', json={'email': email, 'password': password})
        assert reg_resp.status_code == 200
        assert reg_resp.get_json()['success'] is True

        # 3. Logout and test wrong password rejection
        assert client.post('/api/auth/logout').status_code == 200
        wrong_pw = client.post('/api/auth/login', json={'email': email, 'password': 'WrongPassword'})
        assert wrong_pw.status_code == 401

        # 4. Login with genuine credentials
        login_resp = client.post('/api/auth/login', json={'email': email, 'password': password})
        assert login_resp.status_code == 200
        assert login_resp.get_json()['success'] is True

        # 5. Dashboard and stats are now accessible
        assert client.get('/dashboard').status_code == 200
        stats_resp = client.get('/api/stats')
        assert stats_resp.status_code == 200
        assert stats_resp.get_json()['success'] is True

        # 6. Predictor page shows form when authenticated
        predict_html = client.get('/predict').get_data(as_text=True)
        assert 'ckd-prediction-form' in predict_html

        # 7. Invalid / out-of-range inputs return 400
        invalid_cases = [
            {'patient_name': '', 'patient_age': 40, 'hemo': 14.0, 'sg': 1.020, 'htn': 'no'},
            {'patient_name': 'Alice', 'patient_age': 200, 'hemo': 14.0, 'sg': 1.020, 'htn': 'no'},
            {'patient_name': 'Alice', 'patient_age': 40, 'hemo': 50.0, 'sg': 1.020, 'htn': 'no'},
            {'patient_name': 'Alice', 'patient_age': 40, 'hemo': 'abc', 'sg': 1.020, 'htn': 'no'},
            {'patient_name': 'Alice', 'patient_age': 40, 'hemo': 14.0, 'sg': 1.500, 'htn': 'no'},
            {'patient_name': 'Alice', 'patient_age': 40, 'hemo': 14.0, 'sg': 1.020, 'htn': 'maybe'},
            {'patient_name': 'Alice', 'patient_age': 40, 'hemo': 14.0, 'sg': 1.020, 'htn': 'no', 'sc': -2},
        ]
        for bad in invalid_cases:
            r = client.post('/api/predict', json=bad)
            assert r.status_code == 400, f"Expected 400 for {bad}, got {r.status_code}"

        # 8. Valid CKD-positive submission & PDF download
        payload = {
            'patient_name': 'Temp Verify Patient',
            'patient_id': 'TMP-VERIFY-1',
            'patient_age': 58,
            'patient_gender': 'Male',
            'hemo': 8.2,
            'sg': 1.010,
            'htn': 'yes',
            'sc': 3.4,
            'bu': 62,
            'bgr': 165,
            'al': 3,
            'bp': 95,
            'dm': 'yes'
        }
        resp = client.post('/api/predict', json=payload)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['success'] is True
        assert data['result']['prediction'] == 1
        assert data['result']['prediction_label'] == 'CKD Detected'
        pred_id = data['prediction_id']

        pdf_resp = client.get(f'/api/reports/download/{pred_id}')
        assert pdf_resp.status_code == 200
        assert pdf_resp.content_type == 'application/pdf'
        assert len(pdf_resp.data) > 1000

        # Clean up test prediction record
        client.delete(f'/api/predictions/{pred_id}')
    finally:
        # Clean up temporary test user
        conn = db_manager.get_connection()
        try:
            if db_manager.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM users WHERE email = %s", (email,))
                    conn.commit()
            else:
                conn.execute("DELETE FROM users WHERE email = ?", (email,))
                conn.commit()
        finally:
            conn.close()


def test_contact_submission():
    client = app.test_client()
    resp = client.post('/api/contact', json={
        'name': 'Temp Contact Test',
        'email': 'temp@example.test',
        'organization': 'Clinic',
        'subject': 'Test Inquiry',
        'message': 'Testing contact form.'
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['success'] is True
    cid = data['id']

    conn = db_manager.get_connection()
    try:
        if db_manager.db_type == 'mysql':
            with conn.cursor() as cur:
                cur.execute("DELETE FROM contacts WHERE id = %s", (cid,))
                conn.commit()
        else:
            conn.execute("DELETE FROM contacts WHERE id = ?", (cid,))
            conn.commit()
    finally:
        conn.close()


def test_kidney_chatbot():
    client = app.test_client()

    # Empty message rejected
    empty_resp = client.post('/api/chat', json={'message': '   '})
    assert empty_resp.status_code == 400
    assert empty_resp.get_json()['success'] is False

    # Relevant CKD queries and lab-value guidance
    queries = [
        ('What are the early symptoms of CKD?', 'symptom'),
        ('My serum creatinine is 2.4 mg/dL, what does that mean?', 'creatinine'),
        ('What diet and prevention tips help protect kidneys?', 'sodium'),
        ('How do I use the CKD screening predictor here?', 'predict'),
        ('What is the weather in Tokyo tomorrow?', 'kidney'),
    ]
    forbidden_terms = ('xgboost', 'shap', 'scikit-learn', 'sqlite')
    for prompt, expected_substr in queries:
        r = client.post('/api/chat', json={'message': prompt})
        assert r.status_code == 200
        body = r.get_json()
        assert body['success'] is True
        assert isinstance(body['reply'], str) and len(body['reply']) > 40
        assert isinstance(body['suggestions'], list) and len(body['suggestions']) >= 1
        lower_reply = body['reply'].lower()
        assert expected_substr in lower_reply, f"Expected {expected_substr!r} in reply for {prompt!r}"
        for term in forbidden_terms:
            assert term not in lower_reply, f"Internal term {term!r} leaked in chatbot reply"

    # Chatbot UI rendered consistently on public routes via base.html
    for path in ('/', '/about', '/contact', '/login', '/register'):
        page = client.get(path)
        assert page.status_code == 200
        html = page.get_data(as_text=True)
        assert 'id="chatbot-launcher"' in html
        assert 'id="chatbot-window"' in html
        assert 'chatbot.js' in html


if __name__ == '__main__':
    print("Running full verification tests...")
    test_independent_labeled_test_set()
    test_distinct_patient_predictions()
    test_public_and_protected_routes_and_no_demo_login()
    test_auth_validation_predict_and_dashboard()
    test_contact_submission()
    test_kidney_chatbot()
    print("ALL TESTS PASSED SUCCESSFULLY!")
