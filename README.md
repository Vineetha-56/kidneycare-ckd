# Chronic Kidney Disease (CKD) Prediction Using Machine Learning
### An Interpretable Machine Learning Framework for Accurate Early Diagnosis of Chronic Kidney Disease

**Academic Research by:**
- **B. Jhansi Lakshmi**, **Kothuri Vineetha**, **Medarametla Narendra**, **M. Mounika Naga Bhavani**, **B. Jyothi** (Dept. of CSE, Narasaraopeta Engineering College, Andhra Pradesh, India)
- **V. Shashivanth** (Dept. of CSD, Vardhaman College of Engineering, Hyderabad, Telangana, India)
- **G. Prasanthi** (Dept. of CSE, GRIET, Hyderabad, Telangana, India)

---

## 🌟 Overview & Key Research Metrics
This is the complete, modern, responsive, and fully functional web application implementation of the research paper:
**"An Interpretable Machine Learning Framework for Accurate Early Diagnosis of Chronic Kidney Disease"**.

- **Testing Accuracy:** **98.33%** (XGBoost)
- **Diagnostic Recall:** **100.0%** (zero false negatives for CKD patients)
- **Precision:** **97.40%**
- **Specificity:** **100.0%**
- **F1-Score:** **98.68%**
- **AUC-ROC:** **0.9994**
- **Average Precision:** **0.9993**
- **Top Selected Clinical Biomarkers:**
  1. **Hemoglobin (`hemo`)** – 42.33% relative importance
  2. **Specific Gravity (`sg`)** – 30.58% relative importance
  3. **Hypertension (`htn`)** – 27.09% relative importance

---

## 🚀 Technologies Used
- **Frontend:** Vanilla HTML5, Modern CSS3 (Healthcare AI theme with Navy Blue `#0a192f`, Royal Blue `#2563eb`, Clinical White `#ffffff`, Vibrant Teal `#0d9488`, Glassmorphism, Responsive Flex & Grid), Vanilla JavaScript (ES6+).
- **Backend:** Python 3.11+, Flask REST API.
- **Database:** MySQL (with automatic graceful SQLite fallback and configuration).
- **Machine Learning:** Scikit-learn, XGBoost (`ckd_final_model.pkl`), Pickle, TreeSHAP explainability.
- **Charts:** Chart.js 4.4.
- **PDF Report Generation:** ReportLab.

---

## 📁 Project Directory Structure
```
ckd-ai-platform/
├── app.py                      # Main Flask application & REST API endpoints
├── config.py                   # System configuration & MySQL settings
├── db.py                       # Database manager (MySQL with SQLite fallback)
├── schema.sql                  # MySQL database initialization script
├── test_app.py                 # Full integration test suite (100% passing)
├── models/
│   ├── ckd_final_model.pkl     # Original trained XGBoost model
│   └── predictor.py            # Preprocessing pipeline, XGBoost inference, TreeSHAP
├── reports/
│   └── generator.py            # ReportLab PDF clinical diagnostic report generator
├── static/
│   ├── css/
│   │   ├── style.css           # Global design system & typography
│   │   ├── dashboard.css       # Dashboard metrics & chart cards
│   │   └── predictor.css       # Predictor interface & result gauge
│   └── js/
│       ├── main.js             # Global navigation, auth check, toasts
│       ├── dashboard.js        # Dashboard statistics, Chart.js graphs, history table
│       ├── predictor.js        # Clinical presets, form submission, TreeSHAP chart
│       ├── auth.js             # Login/Register authentication
│       └── contact.js          # Clinical inquiry submission
└── templates/
    ├── base.html               # Master layout with navigation and footer
    ├── index.html              # Landing page with research highlights
    ├── dashboard.html          # Clinical analytics & prediction history
    ├── predict.html            # Real-time CKD diagnostic input interface
    ├── about.html              # Complete research methodology & citation
    ├── contact.html            # Research & clinical contact form
    ├── login.html              # Secure user authentication with demo quick-fill
    └── register.html           # Clinician/researcher registration
```

---

## 🛠️ How to Run the Application

### 1. Set Active Workspace
Recommended project path:
```
C:\Users\vinee\.gemini\antigravity\scratch\ckd-ai-platform
```

### 2. Configure MySQL (Optional)
The system automatically connects to your MySQL server if running, or gracefully runs with SQLite if MySQL password is not configured yet.

To use MySQL:
1. Open `config.py` (or set environment variables `DB_PASSWORD`):
   ```python
   DB_HOST = 'localhost'
   DB_PORT = 3306
   DB_USER = 'root'
   DB_PASSWORD = 'your_mysql_password'
   DB_NAME = 'ckd_prediction_db'
   ```
2. You can also import `schema.sql` directly into MySQL Workbench or phpMyAdmin:
   ```bash
   mysql -u root -p < schema.sql
   ```

### 3. Launch Flask Server
Open terminal in the project directory and run:
```bash
python app.py
```
Then open your web browser at:
```
http://127.0.0.1:5000
```

---

## 🩺 Demonstration Accounts & Quick Presets

### Demo Login Credentials
- **Email / Username:** `dr.vineetha@hospital.org`
- **Password:** `Password@123`
*(Or click the **"Fill Demo Lead Physician Credentials"** button on the Login page to auto-fill with one click).*

### Quick Presets on the CKD Predictor Page
- **Healthy Sample:** Hemoglobin: 15.6 g/dL, Specific Gravity: 1.025, Hypertension: No $\rightarrow$ **0.47% CKD Risk (Normal / Low Risk)**.
- **CKD Positive Sample:** Hemoglobin: 7.2 g/dL, Specific Gravity: 1.010, Hypertension: Yes $\rightarrow$ **99.83% CKD Risk (CKD Detected / High Risk)**.
- **Borderline / Early-Stage Sample:** Hemoglobin: 11.4 g/dL, Specific Gravity: 1.015, Hypertension: No $\rightarrow$ **Moderate Risk**.

---

## 📄 Downloadable PDF Diagnostic Reports
For every prediction run, the system enables one-click generation of an official **Clinical Diagnostic PDF Report** featuring:
- Hospital & Research Header with unique Report ID
- Patient Demographics & Attending Clinician
- Stratified Risk Tier & Confidence Percentage
- Primary Biomarkers Table with Clinical Status
- TreeSHAP Mechanistic Factor Attributions
- Recommended Clinical Follow-up Actions & Signature Block
