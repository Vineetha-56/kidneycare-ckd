import os
import json
from datetime import datetime
from flask import (
    Flask, render_template, request, jsonify, session, send_file, redirect, url_for
)
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from db import db_manager
from models.predictor import ckd_predictor
from models.chatbot import kidney_chatbot
from reports.generator import generate_ckd_pdf_report

app = Flask(__name__)
app.config.from_object(Config)

# ==========================
# Frontend Page Routes
# ==========================
@app.route('/')
def home():
    stats = db_manager.get_dashboard_stats()
    return render_template('index.html', stats=stats)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login_page', next='/dashboard'))
    stats = db_manager.get_dashboard_stats()
    recent_preds = db_manager.get_predictions(limit=15)
    return render_template('dashboard.html', stats=stats, predictions=recent_preds)

@app.route('/predict')
def predict_page():
    logged_in = 'user_id' in session
    return render_template('predict.html', logged_in=logged_in, user_name=session.get('user_name', 'User'))

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/login')
def login_page():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/register')
def register_page():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('register.html')

# ==========================
# REST API Endpoints
# ==========================

@app.route('/api/predict', methods=['POST'])
def api_predict():
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Please log in with your email and password to run predictions."}), 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"success": False, "error": "Invalid JSON request body."}), 400

    # 1. Validate patient demographics
    patient_name = str(data.get('patient_name', '')).strip()
    if not patient_name:
        return jsonify({"success": False, "error": "Patient name is required."}), 400

    patient_id = str(data.get('patient_id', '')).strip() or f"PAT-{int(datetime.now().timestamp()) % 100000:05d}"

    raw_age = data.get('patient_age', data.get('age'))
    if raw_age is None or str(raw_age).strip() == '':
        return jsonify({"success": False, "error": "Patient age is required."}), 400
    try:
        patient_age = int(float(raw_age))
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Patient age must be a valid number."}), 400
    if patient_age < 1 or patient_age > 120:
        return jsonify({"success": False, "error": "Patient age must be between 1 and 120."}), 400

    patient_gender = str(data.get('patient_gender', 'Not Specified')).strip() or 'Not Specified'

    # 2. Collect all clinical parameters (primary + secondary) for full model inference
    addl_keys = ['age', 'bp', 'bgr', 'bu', 'sc', 'sod', 'pot', 'al', 'su', 'dm', 'pe', 'ane']
    additional_features = {}
    for k in addl_keys:
        if k in data and data[k] not in [None, '']:
            additional_features[k] = data[k]

    notes = str(data.get('notes', '')).strip()

    # 3. Validate and run genuine backend prediction using submitted medical parameters
    try:
        pred_res = ckd_predictor.predict(data)
    except ValueError as ve:
        return jsonify({"success": False, "error": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": f"Prediction computation error: {str(e)}"}), 500

    submitted = pred_res['submitted_parameters']
    hemo = float(submitted['hemo'])
    sg = float(submitted['sg'])
    htn = str(submitted['htn'])

    # 4. Save to database
    user_id = session.get('user_id')
    try:
        record_id = db_manager.save_prediction(
            user_id=user_id,
            patient_id=patient_id,
            patient_name=patient_name,
            patient_age=patient_age,
            patient_gender=patient_gender,
            hemo=hemo,
            sg=sg,
            htn=htn,
            additional_features=additional_features,
            ckd_probability=pred_res['probability_ckd'],
            ckd_prediction=pred_res['prediction'],
            risk_level=pred_res['risk_level'],
            shap_contributions=pred_res['explainability']['shap_values'],
            notes=notes
        )
    except Exception as e:
        record_id = None
        print(f"[ERROR] Failed to save prediction to DB: {e}")

    return jsonify({
        "success": True,
        "prediction_id": record_id,
        "patient": {
            "id": patient_id,
            "name": patient_name,
            "age": patient_age,
            "gender": patient_gender
        },
        "result": pred_res,
        "report_url": f"/api/reports/download/{record_id}" if record_id else None
    })

@app.route('/api/stats', methods=['GET'])
def api_stats():
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    db_stats = db_manager.get_dashboard_stats()
    return jsonify({
        "success": True,
        "db_stats": db_stats
    })

@app.route('/api/predictions', methods=['GET'])
def api_predictions():
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    limit = request.args.get('limit', 50, type=int)
    user_only = request.args.get('user_only', False, type=bool)
    user_id = session.get('user_id') if user_only else None
    preds = db_manager.get_predictions(limit=limit, user_id=user_id)
    return jsonify({"success": True, "count": len(preds), "predictions": preds})

@app.route('/api/predictions/<int:pred_id>', methods=['GET'])
def api_prediction_detail(pred_id):
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    pred = db_manager.get_prediction_by_id(pred_id)
    if not pred:
        return jsonify({"success": False, "error": "Prediction not found"}), 404
    return jsonify({"success": True, "prediction": pred})

@app.route('/api/predictions/<int:pred_id>', methods=['DELETE'])
def api_prediction_delete(pred_id):
    if 'user_id' not in session:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    success = db_manager.delete_prediction(pred_id)
    return jsonify({"success": success})

@app.route('/api/reports/download/<int:pred_id>', methods=['GET'])
def api_download_report(pred_id):
    if 'user_id' not in session:
        return jsonify({"error": "Authentication required."}), 401
    pred = db_manager.get_prediction_by_id(pred_id)
    if not pred:
        return jsonify({"error": "Prediction record not found"}), 404

    clinician = session.get('user_name') or 'Registered User'
    try:
        pdf_stream = generate_ckd_pdf_report(pred, clinician_name=clinician)
        safe_name = pred.get('patient_name', 'Patient').replace(' ', '_')
        return send_file(
            pdf_stream,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"CKD_Diagnostic_Report_REP_{pred_id:05d}_{safe_name}.pdf"
        )
    except Exception as e:
        return jsonify({"error": f"PDF Generation Error: {str(e)}"}), 500

@app.route('/api/contact', methods=['POST'])
def api_contact():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    org = data.get('organization', '').strip()
    subject = data.get('subject', '').strip()
    message = data.get('message', '').strip()

    if not name or not email or not subject or not message:
        return jsonify({"success": False, "error": "Please fill out all required fields."}), 400

    try:
        contact_id = db_manager.save_contact(name, email, org, subject, message)
        return jsonify({"success": True, "message": "Thank you! Your message has been sent successfully to the research team.", "id": contact_id})
    except Exception as e:
        return jsonify({"success": False, "error": f"Database error: {str(e)}"}), 500


@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get('message', '')).strip()

    if not message:
        return jsonify({"success": False, "error": "Please enter a question about kidney health or CKD."}), 400
    if len(message) > 1000:
        return jsonify({"success": False, "error": "Message is too long. Please keep your question under 1,000 characters."}), 400

    try:
        result = kidney_chatbot.respond(message)
        return jsonify({
            "success": True,
            "reply": result["reply"],
            "suggestions": result.get("suggestions", [])
        })
    except Exception:
        return jsonify({"success": False, "error": "Unable to process your question right now. Please try again."}), 500

# ==========================
# Authentication APIs
# ==========================
@app.route('/api/auth/register', methods=['POST'])
def api_register():
    data = request.get_json() or {}
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()

    if not email or not password:
        return jsonify({"success": False, "error": "Email and password are required."}), 400

    if len(password) < 4:
        return jsonify({"success": False, "error": "Password must be at least 4 characters long."}), 400

    username = data.get('username', '').strip() or email.split('@')[0]
    full_name = data.get('full_name', '').strip() or email.split('@')[0]
    role = data.get('role', 'User').strip()

    # Check if email already registered
    existing = db_manager.get_user_by_email(email)
    if existing:
        return jsonify({"success": False, "error": "An account with this email is already registered."}), 409

    # Prevent username unique key collisions
    existing_user_name = db_manager.get_user_by_email(username)
    if existing_user_name:
        import time
        username = f"{username}_{int(time.time()) % 10000}"

    pwd_hash = generate_password_hash(password)
    try:
        user_id = db_manager.create_user(username, email, pwd_hash, full_name, role)
        session['user_id'] = user_id
        session['user_name'] = full_name
        session['user_role'] = role
        session['username'] = username
        session['email'] = email
        return jsonify({
            "success": True,
            "message": "Registration successful!",
            "user": {"id": user_id, "username": username, "email": email, "full_name": full_name, "role": role}
        })
    except Exception as e:
        return jsonify({"success": False, "error": f"Registration failed: {str(e)}"}), 500

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.get_json() or {}
    email_or_user = (data.get('email', '') or data.get('identifier', '')).strip().lower()
    password = data.get('password', '').strip()

    if not email_or_user or not password:
        return jsonify({"success": False, "error": "Please enter your email and password."}), 400

    user = db_manager.get_user_by_email(email_or_user)
    if not user:
        return jsonify({"success": False, "error": "No account found with this email. Please sign up first."}), 401

    if not check_password_hash(user['password_hash'], password):
        return jsonify({"success": False, "error": "Incorrect password. Please try again."}), 401

    session['user_id'] = user['id']
    session['user_name'] = user['full_name']
    session['user_role'] = user.get('role', 'User')
    session['username'] = user['username']
    session['email'] = user.get('email')

    return jsonify({
        "success": True,
        "message": "Login successful!",
        "user": {
            "id": user['id'],
            "username": user['username'],
            "email": user['email'],
            "full_name": user['full_name'],
            "role": user.get('role', 'User')
        }
    })

@app.route('/api/auth/logout', methods=['POST', 'GET'])
def api_logout():
    session.clear()
    if request.method == 'GET':
        return redirect(url_for('home'))
    return jsonify({"success": True, "message": "Logged out successfully."})

@app.route('/api/auth/me', methods=['GET'])
def api_auth_me():
    if 'user_id' in session:
        return jsonify({
            "authenticated": True,
            "user": {
                "id": session.get('user_id'),
                "full_name": session.get('user_name'),
                "username": session.get('username'),
                "role": session.get('user_role')
            }
        })
    return jsonify({"authenticated": False})

@app.route('/api/db-status', methods=['GET'])
def api_db_status():
    return jsonify({
        "db_type": db_manager.db_type,
        "status_message": db_manager.status_message,
        "mysql_config": {
            "host": Config.DB_HOST,
            "port": Config.DB_PORT,
            "user": Config.DB_USER,
            "database": Config.DB_NAME
        }
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting CKD Prediction Web Application on http://127.0.0.1:{port}...")
    print(f"Database: {db_manager.db_type.upper()} ({db_manager.status_message})")
    print(f"ML Model: XGBoost loaded successfully")
    app.run(host='0.0.0.0', port=port, debug=False)
