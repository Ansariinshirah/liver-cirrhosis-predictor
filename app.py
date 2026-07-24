import streamlit as st
import pandas as pd
import joblib
import warnings
import sqlite3
import hashlib
import threading
from datetime import datetime

warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="LiverSync Pro - AI Cirrhosis Management",
    page_icon="🏥",
    layout="wide",
)

_thread_local = threading.local()


def get_db_connection():
    if not hasattr(_thread_local, "conn"):
        _thread_local.conn = sqlite3.connect("liversync.db", check_same_thread=False)
    return _thread_local.conn


def init_db():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT,
            role TEXT,
            name TEXT,
            hospital_id TEXT
        )
        """
    )

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT UNIQUE,
            name TEXT,
            age INTEGER,
            gender TEXT,
            total_bilirubin REAL,
            direct_bilirubin REAL,
            alkaline_phosphatase REAL,
            alamine_aminotransferase REAL,
            aspartate_aminotransferase REAL,
            total_protiens REAL,
            albumin REAL,
            albumin_globulin_ratio REAL,
            prediction INTEGER,
            risk_prob REAL,
            date TEXT,
            lab_tech TEXT,
            doctor_notes TEXT DEFAULT ''
        )
        """
    )

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT,
            medicine TEXT,
            dosage TEXT,
            frequency TEXT,
            duration TEXT,
            notes TEXT,
            prescribed_date TEXT,
            doctor TEXT
        )
        """
    )

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS treatment_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT,
            stage TEXT,
            plan TEXT,
            follow_up_date TEXT,
            status TEXT,
            created_date TEXT,
            doctor TEXT
        )
        """
    )

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS patient_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT,
            visit_date TEXT,
            vitals TEXT,
            symptoms TEXT,
            diagnosis TEXT,
            doctor_notes TEXT,
            doctor TEXT
        )
        """
    )

    conn.commit()


def get_custom_css():
    return """
    <style>
    .stApp {
        background-color: #f8fafc !important;
    }

    div[data-baseweb="input"],
    div[data-baseweb="base-input"],
    div[data-baseweb="select"] > div,
    .stNumberInput div,
    .stTextInput div {
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        color: #1e293b !important;
    }

    input, span, label, p, .stMarkdown {
        color: #1e293b !important;
        -webkit-text-fill-color: #1e293b !important;
    }

    .dashboard-card, .card {
        background: white !important;
        padding: 24px !important;
        border-radius: 12px !important;
        border: 1px solid #e2e8f0 !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.08) !important;
        margin-bottom: 20px !important;
    }

    .section-header {
        color: #2563eb !important;
        font-size: 1.2rem !important;
        font-weight: 700 !important;
        border-left: 5px solid #2563eb !important;
        padding-left: 15px !important;
        margin-bottom: 20px !important;
    }

    .stButton button {
        background: #2563eb !important;
        color: white !important;
        border-radius: 8px !important;
        border: none !important;
        font-weight: 600 !important;
    }

    [data-testid="stSidebar"] {
        background-color: #E6E6FA !important;
    }

    [data-testid="stSidebar"] > div:first-child {
        background: transparent !important;
    }

    [data-testid="stSidebar"] * {
        color: black !important;
    }

    [data-testid="stSidebar"] .stButton > button {
        background-color: #6c63ff !important;
        color: white !important;
        border-radius: 8px;
        width: 100%;
    }
    </style>
    """


def load_model():
    try:
        model = joblib.load("model/liver_cirrhosis_model.pkl")
        scaler = joblib.load("model/scaler.pkl")
        le = joblib.load("model/label_encoder.pkl")
        return model, scaler, le
    except Exception:
        return None, None, None


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def predict_cirrhosis(features):
    model, scaler, le = load_model()
    if model is None or scaler is None:
        return 0, 0.5

    try:
        features_scaled = scaler.transform([features])
        prediction = model.predict(features_scaled)[0]
        probability = model.predict_proba(features_scaled)[0]
        return int(prediction), float(probability[1])
    except Exception:
        return 0, 0.5


def check_password_exists(cursor, password_hash):
    cursor.execute("SELECT COUNT(*) FROM users WHERE password=?", (password_hash,))
    return cursor.fetchone()[0] > 0


if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None
if "role" not in st.session_state:
    st.session_state.role = None
if "user_name" not in st.session_state:
    st.session_state.user_name = None

init_db()
conn = get_db_connection()
c = conn.cursor()

st.markdown(get_custom_css(), unsafe_allow_html=True)

demo_users = [
    ("admin", hash_password("admin123"), "admin", "Hospital Admin", "H001"),
    ("labtech1", hash_password("lab123"), "lab", "Lab Tech Sarah", "H001"),
    ("doctor1", hash_password("doc123"), "doctor", "Dr. Raj Hepatologist", "H001"),
]

for user in demo_users:
    if not check_password_exists(c, user[1]):
        c.execute("INSERT OR IGNORE INTO users VALUES (?,?,?,?,?)", user)
conn.commit()

if not st.session_state.logged_in:
    st.markdown(
        "<h1 style='color:#000;'>🏥 LiverSync Pro - AI Cirrhosis Management System</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<h3 style='color:#666;'>Advanced Detection | Smart Prescriptions | Treatment Planning</h3>",
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("🔐 Secure Login")
        username = st.text_input("👤 Username", placeholder="Enter username")
        password = st.text_input("🔒 Password", type="password", placeholder="Enter password")

        if st.button("🚪 Login", type="primary", use_container_width=True):
            c.execute(
                "SELECT role, name FROM users WHERE username=? AND password=?",
                (username, hash_password(password)),
            )
            user = c.fetchone()

            if user:
                st.session_state.logged_in = True
                st.session_state.username = username
                st.session_state.role = user[0]
                st.session_state.user_name = user[1]
                st.success(f"✅ Welcome {user[1]}!")
                st.rerun()
            else:
                st.error("❌ Invalid credentials!")

        st.markdown("**💡 Demo Accounts:**")
        st.info("👨‍💼 `admin/admin123`\n🔬 `labtech1/lab123`\n🏥 `doctor1/doc123`")
        st.markdown("</div>", unsafe_allow_html=True)

else:
    st.sidebar.markdown(
        f"""
### 👤 **{st.session_state.user_name}**
**ID:** `{st.session_state.username}`  
**Role:** {(st.session_state.role or "guest").upper()}
"""
    )

    if st.sidebar.button("🚪 Logout", use_container_width=True):
        st.session_state.clear()
        st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 Quick Stats")

    try:
        patients_count = pd.read_sql_query(
            "SELECT COUNT(*) AS cnt FROM patients", conn
        ).iloc[0, 0]
        staff_count = pd.read_sql_query(
            "SELECT COUNT(*) AS cnt FROM users", conn
        ).iloc[0, 0]

        st.sidebar.metric("🏥 Patients", int(patients_count))
        st.sidebar.metric("👥 Staff", int(staff_count))
    except Exception:
        st.sidebar.metric("🏥 Patients", 0)
        st.sidebar.metric("👥 Staff", 3)

    if st.session_state.role == "admin":
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.header("👨‍💼 Admin Control Panel")

        col1, col2, col3, col4 = st.columns(4)
        try:
            p_cnt = pd.read_sql_query("SELECT COUNT(*) AS cnt FROM patients", conn).iloc[0, 0]
            s_cnt = pd.read_sql_query("SELECT COUNT(*) AS cnt FROM users", conn).iloc[0, 0]
            h_cnt = pd.read_sql_query(
                "SELECT COUNT(*) AS cnt FROM patients WHERE risk_prob > 0.7", conn
            ).iloc[0, 0]
            a_risk = pd.read_sql_query(
                "SELECT COALESCE(AVG(risk_prob * 100), 0) AS avg_risk FROM patients", conn
            ).iloc[0, 0]

            col1.metric("🏥 Total Patients", int(p_cnt))
            col2.metric("👥 Staff Members", int(s_cnt))
            col3.metric("🚨 High Risk", int(h_cnt))
            col4.metric("📈 Avg Risk", f"{float(a_risk):.1f}%")
        except Exception:
            col1.metric("🏥 Total Patients", 0)
            col2.metric("👥 Staff Members", 3)
            col3.metric("🚨 High Risk", 0)
            col4.metric("📈 Avg Risk", "0.0%")

        try:
            df = pd.read_sql_query("SELECT * FROM patients ORDER BY date DESC LIMIT 50", conn)
            if not df.empty:
                st.dataframe(df, use_container_width=True)
            else:
                st.info("📋 No patient data yet.")
        except Exception:
            st.info("📋 No patient data yet.")

        st.markdown("</div>", unsafe_allow_html=True)

    elif st.session_state.role == "lab":
        st.markdown(
            '<h2 style="color:#1e293b;">🔬 Lab Technician Workstation</h2>',
            unsafe_allow_html=True,
        )

        st.markdown('<div class="dashboard-card">', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-header">➕ Patient Registration & AI Analysis</p>',
            unsafe_allow_html=True,
        )

        with st.form("new_patient_form"):
            col1, col2, col3 = st.columns([2, 1, 1])
            name = col1.text_input("👤 Full Name", placeholder="Enter patient name")
            age = col2.number_input("🎂 Age", min_value=1, max_value=100, value=45)
            gender = col3.selectbox("🚻 Gender", ["Male", "Female"])

            st.markdown("---")
            st.markdown("##### 🧪 Serum & Liver Function Tests")
            l1, l2, l3, l4 = st.columns(4)

            with l1:
                tb = st.number_input("Total Bilirubin", min_value=0.1, max_value=50.0, value=1.0)
                tp = st.number_input("Total Proteins", min_value=1.0, max_value=10.0, value=7.0)
            with l2:
                db = st.number_input("Direct Bilirubin", min_value=0.1, max_value=30.0, value=0.5)
                alb = st.number_input("Albumin", min_value=0.5, max_value=6.0, value=3.5)
            with l3:
                ap = st.number_input("Alk. Phosphatase", min_value=10, max_value=1000, value=150)
                agr = st.number_input("A/G Ratio", min_value=0.1, max_value=3.0, value=1.0)
            with l4:
                alt = st.number_input("ALT (SGPT)", min_value=1, max_value=1000, value=40)
                ast = st.number_input("AST (SGOT)", min_value=1, max_value=1000, value=45)

            _, btn_space, _ = st.columns([1, 1, 1])
            submit = btn_space.form_submit_button("🚀 Run AI Diagnosis", use_container_width=True)

            if submit:
                if not name.strip():
                    st.error("Please enter patient name.")
                else:
                    pid = f"P{datetime.now().strftime('%y%m%d%H%M%S')}"
                    pred, risk = predict_cirrhosis(
                        [tb, db, ap, alt, ast, tp, alb, agr, age, 1 if gender == "Male" else 0]
                    )

                    c.execute(
                        """
                        INSERT INTO patients (
                            patient_id, name, age, gender, total_bilirubin, direct_bilirubin,
                            alkaline_phosphatase, alamine_aminotransferase, aspartate_aminotransferase,
                            total_protiens, albumin, albumin_globulin_ratio, prediction, risk_prob,
                            date, lab_tech
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            pid,
                            name,
                            age,
                            gender,
                            tb,
                            db,
                            ap,
                            alt,
                            ast,
                            tp,
                            alb,
                            agr,
                            int(pred),
                            risk,
                            datetime.now().strftime("%Y-%m-%d %H:%M"),
                            st.session_state.username,
                        ),
                    )
                    conn.commit()
                    st.success(f"✅ AI Analysis Complete for {name}!")
                    st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="dashboard-card">', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-header">📋 Your Recent Records</p>',
            unsafe_allow_html=True,
        )
        history_df = pd.read_sql_query(
            """
            SELECT patient_id, name, risk_prob, date
            FROM patients
            WHERE lab_tech=?
            ORDER BY date DESC
            LIMIT 5
            """,
            conn,
            params=(st.session_state.username,),
        )
        if not history_df.empty:
            history_df["risk_prob"] = (history_df["risk_prob"] * 100).round(2).astype(str) + "%"
            st.dataframe(history_df, use_container_width=True)
        else:
            st.info("No records found for your account.")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="dashboard-card">', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-header">📋 All Recent Records</p>',
            unsafe_allow_html=True,
        )
        all_history_df = pd.read_sql_query(
            """
            SELECT patient_id, name, risk_prob, date
            FROM patients
            ORDER BY date DESC
            LIMIT 5
            """,
            conn,
        )
        if not all_history_df.empty:
            all_history_df["risk_prob"] = (all_history_df["risk_prob"] * 100).round(2).astype(str) + "%"
            st.dataframe(all_history_df, use_container_width=True)
        else:
            st.info("No records available yet.")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="dashboard-card">', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-header">🧾 Recent Patients Entered By You</p>',
            unsafe_allow_html=True,
        )
        df = pd.read_sql_query(
            """
            SELECT patient_id, name, risk_prob, date
            FROM patients
            WHERE lab_tech=?
            ORDER BY date DESC
            LIMIT 10
            """,
            conn,
            params=(st.session_state.username,),
        )
        if not df.empty:
            df["risk_prob"] = (df["risk_prob"] * 100).round(2).astype(str) + "%"
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No recent patients found.")
        st.markdown("</div>", unsafe_allow_html=True)

    else:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.header("🏥 Doctor Dashboard")

        col1, col2, col3 = st.columns([1, 1, 1])
        p_id = col1.text_input("🔍 Patient ID Search")
        p_name = col2.text_input("🔍 Name Search")
        risk_filter = col3.selectbox(
            "Risk Level",
            ["All", "Low (<30%)", "Medium (30-70%)", "High (>70%)"],
        )

        query = "SELECT * FROM patients WHERE 1=1"
        params = []

        if p_id:
            query += " AND patient_id LIKE ?"
            params.append(f"%{p_id}%")

        if p_name:
            query += " AND name LIKE ?"
            params.append(f"%{p_name}%")

        if risk_filter == "Low (<30%)":
            query += " AND risk_prob < 0.3"
        elif risk_filter == "Medium (30-70%)":
            query += " AND risk_prob >= 0.3 AND risk_prob <= 0.7"
        elif risk_filter == "High (>70%)":
            query += " AND risk_prob > 0.7"

        query += " ORDER BY date DESC"

        patients_df = pd.read_sql_query(query, conn, params=params)

        if patients_df.empty:
            st.info("No patient records found.")
        else:
            for idx, row in patients_df.iterrows():
                patient = row.to_dict()
                risk = float(patient["risk_prob"] or 0)
                risk_color = "🟢" if risk < 0.3 else "🟡" if risk < 0.7 else "🔴"

                with st.expander(
                    f"👤 {patient['name']} | {risk_color} {risk * 100:.1f}% risk"
                ):
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("🎂 Age", patient["age"])
                    c2.metric("⚕️ Lab Tech", patient["lab_tech"])
                    c3.metric("🔬 Result", "Cirrhosis" if patient["prediction"] else "Normal")
                    c4.metric("📊 Albumin", f"{float(patient['albumin']):.1f}")

                    col_notes, col_meds = st.columns(2)

                    with col_notes:
                        current_notes = patient.get("doctor_notes", "") or ""
                        notes = st.text_area(
                            "Clinical Notes",
                            value=current_notes,
                            key=f"notes_{patient['id']}_{idx}",
                        )
                        if st.button("💾 Save Notes", key=f"btn_notes_{patient['id']}_{idx}"):
                            c.execute(
                                "UPDATE patients SET doctor_notes=? WHERE id=?",
                                (notes, patient["id"]),
                            )
                            conn.commit()
                            st.success("Notes saved.")

                    with col_meds:
                        st.markdown("### 💊 Prescriptions")
                        med = st.text_input("Medicine", key=f"med_{patient['id']}_{idx}")
                        dos = st.text_input("Dosage", key=f"dos_{patient['id']}_{idx}")
                        freq = st.selectbox(
                            "Frequency",
                            ["OD", "BD", "TDS", "QID"],
                            key=f"freq_{patient['id']}_{idx}",
                        )
                        duration = st.text_input(
                            "Duration",
                            key=f"duration_{patient['id']}_{idx}",
                            placeholder="e.g. 7 days",
                        )
                        med_notes = st.text_input(
                            "Notes",
                            key=f"med_notes_{patient['id']}_{idx}",
                        )

                        if st.button("➕ Add Prescription", key=f"btn_med_{patient['id']}_{idx}"):
                            if med.strip() and dos.strip() and duration.strip():
                                c.execute(
                                    """
                                    INSERT INTO prescriptions (
                                        patient_id, medicine, dosage, frequency, duration,
                                        notes, prescribed_date, doctor
                                    )
                                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                    """,
                                    (
                                        patient["patient_id"],
                                        med,
                                        dos,
                                        freq,
                                        duration,
                                        med_notes,
                                        datetime.now().strftime("%Y-%m-%d %H:%M"),
                                        st.session_state.username,
                                    ),
                                )
                                conn.commit()
                                st.success("Prescription added.")
                            else:
                                st.error("Please fill Medicine, Dosage, and Duration.")

                    prescriptions_df = pd.read_sql_query(
                        """
                        SELECT medicine, dosage, frequency, duration, prescribed_date, doctor
                        FROM prescriptions
                        WHERE patient_id=?
                        ORDER BY prescribed_date DESC
                        """,
                        conn,
                        params=(patient["patient_id"],),
                    )

                    if not prescriptions_df.empty:
                        st.markdown("### 📄 Prescription History")
                        st.dataframe(prescriptions_df, use_container_width=True)

        st.markdown("</div>", unsafe_allow_html=True)
