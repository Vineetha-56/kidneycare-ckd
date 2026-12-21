import os
import json
import sqlite3
import pymysql
from werkzeug.security import generate_password_hash
from config import Config

class DatabaseManager:
    def __init__(self):
        self.db_type = 'sqlite'  # will attempt 'mysql' during init
        self.status_message = "Initializing..."
        self.init_db()

    def get_mysql_conn(self, create_db_if_missing=True):
        """Attempts to connect to MySQL server using pymysql."""
        # 1. First connect to server (without db) to ensure db exists
        if create_db_if_missing:
            server_conn = pymysql.connect(
                host=Config.DB_HOST,
                port=Config.DB_PORT,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                connect_timeout=2
            )
            with server_conn.cursor() as cur:
                cur.execute(f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
            server_conn.close()

        # 2. Connect to the actual database
        conn = pymysql.connect(
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=2
        )
        return conn

    def get_sqlite_conn(self):
        """Returns SQLite connection with dict-like row factory."""
        conn = sqlite3.connect(Config.SQLITE_DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def get_connection(self):
        """Returns active database connection according to detected db_type."""
        if self.db_type == 'mysql':
            try:
                return self.get_mysql_conn(create_db_if_missing=False)
            except Exception as e:
                # Fallback to sqlite if MySQL drops
                return self.get_sqlite_conn()
        return self.get_sqlite_conn()

    def init_db(self):
        """Tests MySQL connection; if available, initializes MySQL tables; otherwise initializes SQLite."""
        try:
            conn = self.get_mysql_conn(create_db_if_missing=True)
            self.db_type = 'mysql'
            self.status_message = f"Connected to MySQL ({Config.DB_USER}@{Config.DB_HOST}:{Config.DB_PORT}/{Config.DB_NAME})"
            self._create_mysql_tables(conn)
            conn.close()
            print(f"[DB] {self.status_message}")
        except Exception as e:
            self.db_type = 'sqlite'
            self.status_message = f"SQLite Active ({os.path.basename(Config.SQLITE_DB_PATH)}). MySQL fallback active (Reason: {str(e)[:100]})."
            conn = self.get_sqlite_conn()
            self._create_sqlite_tables(conn)
            conn.close()
            print(f"[DB] {self.status_message}")

        self._seed_default_data()

    def _create_mysql_tables(self, conn):
        with conn.cursor() as cur:
            cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) NOT NULL UNIQUE,
                email VARCHAR(150) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(150) NOT NULL,
                role VARCHAR(50) DEFAULT 'Physician',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NULL,
                patient_id VARCHAR(50) NOT NULL,
                patient_name VARCHAR(150) NOT NULL,
                patient_age INT NOT NULL,
                patient_gender VARCHAR(20) NOT NULL,
                hemo DECIMAL(5,2) NOT NULL,
                sg DECIMAL(6,3) NOT NULL,
                htn VARCHAR(10) NOT NULL,
                additional_features JSON NULL,
                ckd_probability DECIMAL(6,4) NOT NULL,
                ckd_prediction INT NOT NULL,
                risk_level VARCHAR(50) NOT NULL,
                shap_contributions JSON NULL,
                notes TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(150) NOT NULL,
                email VARCHAR(150) NOT NULL,
                organization VARCHAR(150) NULL,
                subject VARCHAR(200) NOT NULL,
                message TEXT NOT NULL,
                status VARCHAR(50) DEFAULT 'New',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
            conn.commit()

    def _create_sqlite_tables(self, conn):
        cur = conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT DEFAULT 'Physician',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NULL,
            patient_id TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            patient_age INTEGER NOT NULL,
            patient_gender TEXT NOT NULL,
            hemo REAL NOT NULL,
            sg REAL NOT NULL,
            htn TEXT NOT NULL,
            additional_features TEXT NULL,
            ckd_probability REAL NOT NULL,
            ckd_prediction INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            shap_contributions TEXT NULL,
            notes TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            organization TEXT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'New',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        conn.commit()

    def _seed_default_data(self):
        """Seeds initial baseline screening records only if predictions table is empty."""
        conn = self.get_connection()
        try:
            count = self.get_predictions_count()
            if count == 0:
                from models.predictor import ckd_predictor
                user_id = None
                sample_patients = [
                    {
                        "patient_id": "CKD-2026-001",
                        "patient_name": "Ramesh Chandra",
                        "patient_age": 58,
                        "patient_gender": "Male",
                        "hemo": 7.4,
                        "sg": 1.010,
                        "htn": "yes",
                        "addl": {"age": 58, "bp": 90, "bgr": 160, "bu": 65, "sc": 3.8, "al": 3, "su": 1, "pe": "yes", "dm": "yes", "ane": "yes"}
                    },
                    {
                        "patient_id": "CKD-2026-002",
                        "patient_name": "Sunita Sharma",
                        "patient_age": 42,
                        "patient_gender": "Female",
                        "hemo": 15.6,
                        "sg": 1.025,
                        "htn": "no",
                        "addl": {"age": 42, "bp": 75, "bgr": 95, "bu": 24, "sc": 0.8, "al": 0, "su": 0, "pe": "no", "dm": "no", "ane": "no"}
                    },
                    {
                        "patient_id": "CKD-2026-003",
                        "patient_name": "Anand Mohan Rao",
                        "patient_age": 63,
                        "patient_gender": "Male",
                        "hemo": 10.2,
                        "sg": 1.015,
                        "htn": "yes",
                        "addl": {"age": 63, "bp": 85, "bgr": 140, "bu": 48, "sc": 2.1, "al": 2, "su": 0, "pe": "no", "dm": "yes", "ane": "no"}
                    },
                    {
                        "patient_id": "CKD-2026-004",
                        "patient_name": "Priya Nair",
                        "patient_age": 31,
                        "patient_gender": "Female",
                        "hemo": 14.8,
                        "sg": 1.020,
                        "htn": "no",
                        "addl": {"age": 31, "bp": 70, "bgr": 92, "bu": 22, "sc": 0.7, "al": 0, "su": 0, "pe": "no", "dm": "no", "ane": "no"}
                    },
                    {
                        "patient_id": "CKD-2026-005",
                        "patient_name": "Vikramaditya V.",
                        "patient_age": 51,
                        "patient_gender": "Male",
                        "hemo": 12.2,
                        "sg": 1.020,
                        "htn": "no",
                        "addl": {"age": 51, "bp": 80, "bgr": 115, "bu": 34, "sc": 1.1, "al": 0, "su": 0, "pe": "no", "dm": "no", "ane": "no"}
                    }
                ]
                for p in sample_patients:
                    payload = {"hemo": p["hemo"], "sg": p["sg"], "htn": p["htn"], **p["addl"]}
                    res = ckd_predictor.predict(payload)
                    self.save_prediction(
                        user_id=user_id,
                        patient_id=p['patient_id'],
                        patient_name=p['patient_name'],
                        patient_age=p['patient_age'],
                        patient_gender=p['patient_gender'],
                        hemo=p['hemo'],
                        sg=p['sg'],
                        htn=p['htn'],
                        additional_features=p['addl'],
                        ckd_probability=res['probability_ckd'],
                        ckd_prediction=res['prediction'],
                        risk_level=res['risk_level'],
                        shap_contributions=res['explainability']['shap_values'],
                        notes="Baseline patient screening record."
                    )
        finally:
            if hasattr(conn, 'close'):
                conn.close()

    # ==========================
    # Database Operations
    # ==========================
    def create_user(self, username, email, password_hash, full_name, role='Physician'):
        conn = self.get_connection()
        try:
            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("""
                    INSERT INTO users (username, email, password_hash, full_name, role)
                    VALUES (%s, %s, %s, %s, %s)
                    """, (username, email, password_hash, full_name, role))
                    conn.commit()
                    return cur.lastrowid
            else:
                cur = conn.cursor()
                cur.execute("""
                INSERT INTO users (username, email, password_hash, full_name, role)
                VALUES (?, ?, ?, ?, ?)
                """, (username, email, password_hash, full_name, role))
                conn.commit()
                return cur.lastrowid
        finally:
            conn.close()

    def get_user_by_email(self, email):
        conn = self.get_connection()
        try:
            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM users WHERE email = %s OR username = %s", (email, email))
                    return cur.fetchone()
            else:
                cur = conn.cursor()
                cur.execute("SELECT * FROM users WHERE email = ? OR username = ?", (email, email))
                row = cur.fetchone()
                return dict(row) if row else None
        finally:
            conn.close()

    def get_user_by_id(self, user_id):
        conn = self.get_connection()
        try:
            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("SELECT id, username, email, full_name, role, created_at FROM users WHERE id = %s", (user_id,))
                    return cur.fetchone()
            else:
                cur = conn.cursor()
                cur.execute("SELECT id, username, email, full_name, role, created_at FROM users WHERE id = ?", (user_id,))
                row = cur.fetchone()
                return dict(row) if row else None
        finally:
            conn.close()

    def save_prediction(self, user_id, patient_id, patient_name, patient_age, patient_gender,
                        hemo, sg, htn, additional_features, ckd_probability, ckd_prediction,
                        risk_level, shap_contributions, notes=""):
        conn = self.get_connection()
        addl_json = json.dumps(additional_features) if isinstance(additional_features, dict) else additional_features
        shap_json = json.dumps(shap_contributions) if isinstance(shap_contributions, dict) else shap_contributions
        try:
            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("""
                    INSERT INTO predictions (
                        user_id, patient_id, patient_name, patient_age, patient_gender,
                        hemo, sg, htn, additional_features, ckd_probability, ckd_prediction,
                        risk_level, shap_contributions, notes
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        user_id, patient_id, patient_name, patient_age, patient_gender,
                        hemo, sg, htn, addl_json, ckd_probability, ckd_prediction,
                        risk_level, shap_json, notes
                    ))
                    conn.commit()
                    return cur.lastrowid
            else:
                cur = conn.cursor()
                cur.execute("""
                INSERT INTO predictions (
                    user_id, patient_id, patient_name, patient_age, patient_gender,
                    hemo, sg, htn, additional_features, ckd_probability, ckd_prediction,
                    risk_level, shap_contributions, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    user_id, patient_id, patient_name, patient_age, patient_gender,
                    hemo, sg, htn, addl_json, ckd_probability, ckd_prediction,
                    risk_level, shap_json, notes
                ))
                conn.commit()
                return cur.lastrowid
        finally:
            conn.close()

    def get_predictions(self, limit=50, user_id=None):
        conn = self.get_connection()
        try:
            query = "SELECT * FROM predictions"
            params = []
            if user_id:
                query += " WHERE user_id = %s" if self.db_type == 'mysql' else " WHERE user_id = ?"
                params.append(user_id)
            query += " ORDER BY created_at DESC"
            if limit:
                query += f" LIMIT {int(limit)}"

            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute(query, tuple(params))
                    rows = cur.fetchall()
            else:
                cur = conn.cursor()
                cur.execute(query, tuple(params))
                rows = [dict(r) for r in cur.fetchall()]

            # Decode JSON fields safely
            for r in rows:
                if isinstance(r.get('additional_features'), str):
                    try:
                        r['additional_features'] = json.loads(r['additional_features'])
                    except Exception:
                        pass
                if isinstance(r.get('shap_contributions'), str):
                    try:
                        r['shap_contributions'] = json.loads(r['shap_contributions'])
                    except Exception:
                        pass
            return rows
        finally:
            conn.close()

    def get_prediction_by_id(self, pred_id):
        conn = self.get_connection()
        try:
            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM predictions WHERE id = %s", (pred_id,))
                    r = cur.fetchone()
            else:
                cur = conn.cursor()
                cur.execute("SELECT * FROM predictions WHERE id = ?", (pred_id,))
                row = cur.fetchone()
                r = dict(row) if row else None

            if r:
                if isinstance(r.get('additional_features'), str):
                    try:
                        r['additional_features'] = json.loads(r['additional_features'])
                    except Exception:
                        pass
                if isinstance(r.get('shap_contributions'), str):
                    try:
                        r['shap_contributions'] = json.loads(r['shap_contributions'])
                    except Exception:
                        pass
            return r
        finally:
            conn.close()

    def delete_prediction(self, pred_id):
        conn = self.get_connection()
        try:
            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM predictions WHERE id = %s", (pred_id,))
                    conn.commit()
            else:
                cur = conn.cursor()
                cur.execute("DELETE FROM predictions WHERE id = ?", (pred_id,))
                conn.commit()
            return True
        finally:
            conn.close()

    def get_predictions_count(self):
        conn = self.get_connection()
        try:
            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) AS count FROM predictions")
                    res = cur.fetchone()
                    return res['count'] if res else 0
            else:
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) AS count FROM predictions")
                res = cur.fetchone()
                return res['count'] if res else 0
        finally:
            conn.close()

    def get_dashboard_stats(self):
        conn = self.get_connection()
        try:
            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) as total FROM predictions")
                    total = cur.fetchone()['total'] or 0

                    cur.execute("SELECT COUNT(*) as ckd_count FROM predictions WHERE ckd_prediction = 1")
                    ckd_count = cur.fetchone()['ckd_count'] or 0

                    cur.execute("SELECT COUNT(*) as normal_count FROM predictions WHERE ckd_prediction = 0")
                    normal_count = cur.fetchone()['normal_count'] or 0

                    cur.execute("SELECT AVG(ckd_probability) as avg_prob FROM predictions")
                    avg_prob = cur.fetchone()['avg_prob'] or 0.0

                    cur.execute("SELECT AVG(hemo) as avg_h FROM predictions WHERE ckd_prediction = 1")
                    avg_hemo_ckd = cur.fetchone()['avg_h'] or 0.0

                    cur.execute("SELECT AVG(hemo) as avg_h FROM predictions WHERE ckd_prediction = 0")
                    avg_hemo_normal = cur.fetchone()['avg_h'] or 0.0

                    cur.execute("""
                    SELECT risk_level, COUNT(*) as count 
                    FROM predictions 
                    GROUP BY risk_level
                    """)
                    risk_counts = {r['risk_level']: r['count'] for r in cur.fetchall()}
            else:
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) as total FROM predictions")
                total = cur.fetchone()['total'] or 0

                cur.execute("SELECT COUNT(*) as ckd_count FROM predictions WHERE ckd_prediction = 1")
                ckd_count = cur.fetchone()['ckd_count'] or 0

                cur.execute("SELECT COUNT(*) as normal_count FROM predictions WHERE ckd_prediction = 0")
                normal_count = cur.fetchone()['normal_count'] or 0

                cur.execute("SELECT AVG(ckd_probability) as avg_prob FROM predictions")
                res_avg = cur.fetchone()['avg_prob']
                avg_prob = res_avg if res_avg is not None else 0.0

                cur.execute("SELECT AVG(hemo) as avg_h FROM predictions WHERE ckd_prediction = 1")
                res_hc = cur.fetchone()['avg_h']
                avg_hemo_ckd = res_hc if res_hc is not None else 0.0

                cur.execute("SELECT AVG(hemo) as avg_h FROM predictions WHERE ckd_prediction = 0")
                res_hn = cur.fetchone()['avg_h']
                avg_hemo_normal = res_hn if res_hn is not None else 0.0

                cur.execute("""
                SELECT risk_level, COUNT(*) as count 
                FROM predictions 
                GROUP BY risk_level
                """)
                risk_counts = {r['risk_level']: r['count'] for r in cur.fetchall()}

            mod_count = risk_counts.get("Moderate Risk", 0) + risk_counts.get("Low-Moderate Risk", 0)
            return {
                "total_predictions": total,
                "ckd_positive": ckd_count,
                "ckd_negative": normal_count,
                "average_risk_probability": round(float(avg_prob) * 100, 1),
                "avg_hemo_ckd": round(float(avg_hemo_ckd), 2),
                "avg_hemo_normal": round(float(avg_hemo_normal), 2),
                "risk_distribution": {
                    "High Risk": risk_counts.get("High Risk", 0),
                    "Moderate Risk": mod_count,
                    "Low Risk": risk_counts.get("Low Risk", 0)
                }
            }
        finally:
            conn.close()

    def save_contact(self, name, email, organization, subject, message):
        conn = self.get_connection()
        try:
            if self.db_type == 'mysql':
                with conn.cursor() as cur:
                    cur.execute("""
                    INSERT INTO contacts (name, email, organization, subject, message)
                    VALUES (%s, %s, %s, %s, %s)
                    """, (name, email, organization, subject, message))
                    conn.commit()
                    return cur.lastrowid
            else:
                cur = conn.cursor()
                cur.execute("""
                INSERT INTO contacts (name, email, organization, subject, message)
                VALUES (?, ?, ?, ?, ?)
                """, (name, email, organization, subject, message))
                conn.commit()
                return cur.lastrowid
        finally:
            conn.close()

# Global database manager instance
db_manager = DatabaseManager()
