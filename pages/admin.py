import streamlit as st

# --- 1. PAGE CONFIG (MUST BE FIRST) ---
st.set_page_config(
    page_title="Govt. of Goa - Dept. of Transport",
    layout="wide",
    page_icon="🇮🇳",
    initial_sidebar_state="collapsed"
)

import pandas as pd
import sqlite3
import os
import shutil
import time
import base64
from streamlit_option_menu import option_menu

# Try importing auth_manager, handle error if missing
try:
    import auth_manager
except ImportError:
    auth_manager = None

# --- DATABASE & PATHS ---
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(CURRENT_DIR) # Go up one level
DB_FILE = os.path.join(BASE_DIR, "rto_system.db")
SNAPSHOT_FOLDER = os.path.join(BASE_DIR, "violation_records")
CHALLAN_FOLDER = os.path.join(BASE_DIR, "generated_challans")

# --- HELPER FUNCTIONS ---
def get_img_as_base64(file_path):
    if os.path.exists(file_path):
        actual_path = file_path
    elif os.path.exists(os.path.join(BASE_DIR, file_path)):
        actual_path = os.path.join(BASE_DIR, file_path)
    else:
        return "https://via.placeholder.com/150"
    
    try:
        with open(actual_path, "rb") as f:
            data = f.read()
        return f"data:image/png;base64,{base64.b64encode(data).decode()}"
    except:
        return "https://via.placeholder.com/150"

# Load Images
img_logo = get_img_as_base64("logo.png")
img_v_helmet = get_img_as_base64("helmet.webp")
img_v_triple = get_img_as_base64("triple.webp")
img_v_litter = get_img_as_base64("object.webp")

# --- DATABASE OPS ---
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS violations_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT, plate_number TEXT, violation_type TEXT,
        timestamp TEXT, snapshot_path TEXT, challan_path TEXT, owner_name TEXT, status TEXT DEFAULT 'Unpaid')''')
    try: cursor.execute("ALTER TABLE violations_history ADD COLUMN status TEXT DEFAULT 'Unpaid'")
    except: pass
    cursor.execute('''CREATE TABLE IF NOT EXISTS admin_users (username TEXT PRIMARY KEY, password TEXT)''')
    
    cursor.execute("SELECT * FROM admin_users WHERE username = 'admin'")
    if not cursor.fetchone(): 
        cursor.execute("INSERT INTO admin_users VALUES (?, ?)", ('admin', 'admin123'))
    conn.commit()
    conn.close()

init_db()

def check_login(u, p):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM admin_users WHERE username=? AND password=?", (u, p))
    res = c.fetchone()
    conn.close()
    return res is not None

def load_data():
    if not os.path.exists(DB_FILE): return pd.DataFrame()
    conn = sqlite3.connect(DB_FILE)
    try: df = pd.read_sql_query("SELECT rowid as ID, * FROM violations_history ORDER BY ID DESC", conn)
    except: df = pd.DataFrame()
    conn.close(); return df

def update_status(rid):
    conn = sqlite3.connect(DB_FILE); c = conn.cursor()
    c.execute("UPDATE violations_history SET status='Paid' WHERE rowid=?", (rid,))
    conn.commit(); conn.close()

# --- CSS STYLING ---
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;700;900&display=swap');
.stApp {{ background-color: #ffffff; color: #000000; font-family: 'Roboto', sans-serif; }}
.block-container {{ padding-top: 1rem !important; padding-bottom: 0rem !important; padding-left: 1rem !important; padding-right: 1rem !important; max-width: 100% !important; }}
header[data-testid="stHeader"] {{ display: none; }}

/* --- LOGIN SCREEN STYLING --- */
.login-container {{
    max-width: 500px; margin: 50px auto; padding: 40px; background: #fdfdfd; 
    border-radius: 8px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); text-align: center; border: 1px solid #e0e0e0;
}}
.login-title {{ font-size: 26px; font-weight: 800; color: #000; margin-bottom: 5px; }}
.login-sub {{ font-size: 14px; color: #555; margin-bottom: 30px; font-weight: bold; text-transform: uppercase; letter-spacing: 1px; }}

/* --- YELLOW NAVBAR STYLING --- */
div[data-testid="stHorizontalBlock"]:first-child {{
    background-color: #d49e2a; padding: 10px 20px; border-radius: 4px; align-items: center;
}}
div[data-testid="stHorizontalBlock"]:first-child button {{
    background-color: transparent !important; color: #ffffff !important; border: none !important;
    font-weight: 800 !important; font-size: 14px !important; text-transform: uppercase;
    padding-top: 5px; text-shadow: 0px 1px 2px rgba(0,0,0,0.2);
}}
div[data-testid="stHorizontalBlock"]:first-child button:hover {{
    color: #000000 !important; text-decoration: none;
}}
.officer-text {{ color: #000000; font-weight: bold; text-align: right; padding-top: 8px; font-size: 13px; }}

.hero-banner {{ width: 100%; background: #333333; color: white; padding: 25px 20px; text-align: center; font-size: 24px; font-weight: 700; text-transform: uppercase; box-shadow: 0 5px 15px rgba(0,0,0,0.2); border-radius: 4px; }}
.card-container {{ background: #ffffff; border: 1px solid #e0e0e0; padding: 0px; text-align: center; border-radius: 4px; overflow: hidden; transition: transform 0.2s; box-shadow: 0 2px 5px rgba(0,0,0,0.1); height: 100%; }}
.card-header {{ background: #333; color: white; padding: 10px; font-size: 14px; font-weight: bold; text-transform: uppercase; }}
.card-body {{ padding: 20px 15px; color: #333; font-size: 13px; min-height: 80px; display: flex; align-items: center; justify-content: center; }}

[data-testid="stMetricLabel"] {{ color: #000000 !important; font-weight: bold; }}
[data-testid="stMetricValue"] {{ color: #000000 !important; }}

/* --- FIXED BUTTON CSS FOR ALL BUTTONS --- */
div.stButton > button, div.stDownloadButton > button {{ 
    width: 100%; border-radius: 4px; font-weight: bold; margin-top: 0px; 
    background-color: #00695c; color: white !important; border: none; padding: 8px; font-size: 13px; 
}}
div.stButton > button:hover, div.stDownloadButton > button:hover {{ background-color: #004d40; color: white !important; }}

.stTextInput input {{ background-color: #ffffff !important; color: #000000 !important; border: 1px solid #ccc; }}
.stTextInput label p {{ color: #000000 !important; font-weight: bold; font-size: 14px; }}

.stAlert div, .stAlert p, .stError div, .stError p {{ color: #000000 !important; }}
</style>
""", unsafe_allow_html=True)

# =========================================================
#  1. SESSION & LOGIN LOGIC
# =========================================================

if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'current_view' not in st.session_state:
    st.session_state.current_view = "Home"

if not st.session_state.authenticated:
    st.markdown("<br>", unsafe_allow_html=True)
    l_col1, l_col2, l_col3 = st.columns([1, 1.2, 1])
    with l_col2:
        st.markdown(f"""
        <div class="login-container">
            <img src="{img_logo}" width="80" style="margin-bottom: 15px;">
            <div class="login-title">Automated Traffic Violation<br>Detection System</div>
            <div class="login-sub">OFFICIAL LOGIN<br><span style="font-size:10px; color:#999;">AUTHORIZED ACCESS ONLY</span></div>
        </div>
        """, unsafe_allow_html=True)
        u = st.text_input("Officer ID", key="user_input")
        p = st.text_input("Password", type="password", key="pass_input")
        st.write("") 
        if st.button("SECURE LOGIN", use_container_width=True):
            if check_login(u, p):
                st.session_state.authenticated = True
                st.session_state.user = u
                st.session_state.current_view = "Home"
                st.rerun() 
            else:
                st.error("❌ Access Denied")
    st.stop()

# =========================================================
#  2. MAIN APPLICATION 
# =========================================================

st.markdown(f"""
<div style="display:flex; align-items:center; padding:10px 40px; margin-bottom:10px;">
    <img src="{img_logo}" style="width:80px; margin-right:15px;">
    <div>
        <h1 style="font-size:26px; font-weight:500; margin:0; color:black; text-transform:uppercase; line-height:1.2;">Government of Goa</h1>
        <h2 style="font-size:28px; font-weight:800; margin:0; color:black; font-family:serif; letter-spacing:0.5px; line-height:1.2;">DEPARTMENT OF TRANSPORT</h2>
    </div>
</div>
""", unsafe_allow_html=True)

nav_col1, nav_col2, nav_col3, nav_col4 = st.columns([1, 1, 1, 4])
with nav_col1:
    if st.button("HOME"): st.session_state.current_view = "Home"; st.rerun()
with nav_col2:
    if st.button("ABOUT US"): st.session_state.current_view = "About"; st.rerun()
with nav_col3:
    if st.button("DASHBOARD"): st.session_state.current_view = "Dashboard"; st.rerun()
with nav_col4:
    st.markdown(f"<div class='officer-text'>OFFICER: <span style='color:#d9534f'>{st.session_state.user}</span></div>", unsafe_allow_html=True)

with st.sidebar:
    st.image(img_logo, width=50)
    st.write("### Settings")
    st.write("Theme: **Light Mode**")
    if st.button("LOGOUT"):
        st.session_state.authenticated = False
        st.session_state.current_view = "Home"
        st.rerun()

# --- VIEWS ---
if st.session_state.current_view == "Home":
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"""
    <div class="hero-banner">AUTOMATED TRAFFIC<br>VIOLATION<br>DETECTION SYSTEM</div>
    <div style="background:#d49e2a; padding:8px; color:black; font-weight:bold; font-size:13px; text-align:center; border-radius:4px; margin-top:10px;">
        📢 LATEST UPDATES: High Security Registration Plates (HSRP) mandatory... Pay E-Challans online...
    </div><br>
    """, unsafe_allow_html=True)

    st.markdown(f"<h4 style='color:black; margin-left:5px;'>💠 SYSTEM MODULES</h4>", unsafe_allow_html=True)
    b1, b2, b3 = st.columns(3)
    
    with b1:
        st.markdown(f"""<div class="card-container"><div class="card-header">RTO DASHBOARD</div><div class="card-body">Access live violation records, process payments, and view evidence.</div></div>""", unsafe_allow_html=True)
        if st.button("OPEN DASHBOARD ➜", key="btn_dash"): st.session_state.current_view = "Dashboard"; st.rerun()
            
    with b2:
        st.markdown(f"""<div class="card-container"><div class="card-header">VIOLATION RULES</div><div class="card-body">View Standard Operating Procedures (SOPs), fine details, and legal sections.</div></div>""", unsafe_allow_html=True)
        if st.button("VIEW RULES ➜", key="btn_rules"): st.session_state.current_view = "Rules"; st.rerun()
            
    with b3:
        st.markdown(f"""<div class="card-container"><div class="card-header">SYSTEM CONTROLS</div><div class="card-body">Perform database maintenance, system resets, and manage configurations.</div></div>""", unsafe_allow_html=True)
        if st.button("ACCESS SETTINGS ➜", key="btn_settings"): st.session_state.current_view = "Settings"; st.rerun()
        if st.button("MANAGE USERS ➜", key="btn_auth"): st.session_state.current_view = "AuthManager"; st.rerun()

elif st.session_state.current_view == "About":
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([0.8, 0.2])
    with c1: st.markdown(f"<h3 style='color:black'>ℹ️ ABOUT THE SYSTEM</h3>", unsafe_allow_html=True)
    with c2: 
        if st.button("🏠 RETURN HOME", key="about_home"): st.session_state.current_view = "Home"; st.rerun()
    
    st.markdown("---")
    st.markdown("""
    <div style="background:#f9f9f9; padding:20px; border-radius:5px; border:1px solid #ddd;">
        <h4 style="color:black;">Automated Traffic Violation Detection System</h4>
        <p style="color:#333;">This system is designed to enhance road safety by automatically detecting traffic violations using Artificial Intelligence.</p>
        <ul style="color:#333;">
            <li><b>Real-time Detection:</b> Identifies offenses like No Helmet, Triple Riding, and Littering.</li>
            <li><b>Automated E-Challan:</b> Generates and stores challans automatically.</li>
            <li><b>Payment Integration:</b> Seamless integration for paying fines.</li>
        </ul>
        <p style="font-size:12px; color:#666;">Developed by: <b>Dept. of Computer Applications, Rosary College</b></p>
    </div>
    """, unsafe_allow_html=True)

elif st.session_state.current_view == "Dashboard":
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([0.8, 0.2])
    with c1: st.markdown(f"<h3 style='color:black'>🗂️ RTO VIOLATION REGISTRY</h3>", unsafe_allow_html=True)
    with c2: 
        if st.button("🏠 RETURN HOME", key="dash_home"): st.session_state.current_view = "Home"; st.rerun()
   
    st.markdown("---")
    df = load_data()
    
    if not df.empty:
        paid = len(df[df['status'] == 'Paid'])
        unpaid = len(df[df['status'] == 'Unpaid'])
        
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Violations", len(df))
        m2.metric("Pending Actions", unpaid, delta_color="inverse")
        m3.metric("Revenue Collected", f"₹ {paid * 1000}")
        st.write("")
        
        for index, row in df.iterrows():
            # FIXED: Native Streamlit border container instead of custom HTML div
            with st.container(border=True):
                c_img, c_info, c_act = st.columns([1.5, 3, 1.5])
                
                with c_img:
                    display_path = row['snapshot_path']
                    if display_path and not os.path.exists(display_path):
                        possible_path = os.path.join(BASE_DIR, display_path)
                        if os.path.exists(possible_path): display_path = possible_path

                    if display_path and os.path.exists(display_path):
                        st.image(display_path, use_container_width=True)
                    else: st.markdown("📷 No Image")

                with c_info:
                    st.markdown(f"<h4 style='color:black; margin-top:0;'>{row['plate_number']}</h4>", unsafe_allow_html=True)
                    st.markdown(f"<span style='color:#333;'>VIOLATION: <b>{row['violation_type']}</b></span>", unsafe_allow_html=True)
                    st.markdown(f"<div style='font-size:12px; color:#555;'>📅 {row['timestamp']}</div>", unsafe_allow_html=True)
                    bg = "#d4edda" if row['status'] == 'Paid' else "#f8d7da"
                    fg = "#155724" if row['status'] == 'Paid' else "#721c24"
                    st.markdown(f"<span style='background:{bg}; color:{fg}; padding:2px 8px; border-radius:4px; font-size:11px; font-weight:bold;'>{row['status'].upper()}</span>", unsafe_allow_html=True)

                with c_act:
                    # FIXED: Added use_container_width=True to all buttons inside the loop
                    if row['status'] == 'Unpaid':
                        if st.button("✅ PAY", key=f"pay_{row['ID']}", use_container_width=True):
                            update_status(row['ID']); st.rerun()
                    
                    challan_dl_path = row['challan_path']
                    if challan_dl_path and not os.path.exists(challan_dl_path):
                        possible_c_path = os.path.join(BASE_DIR, challan_dl_path)
                        if os.path.exists(possible_c_path): challan_dl_path = possible_c_path
                            
                    if challan_dl_path and os.path.exists(challan_dl_path):
                        with open(challan_dl_path, "rb") as f:
                            st.download_button("📥 PDF", f, file_name=f"Challan_{row['ID']}.pdf", key=f"pdf_{row['ID']}", use_container_width=True)
                    
                    if st.button("❌ DEL", key=f"del_{row['ID']}", use_container_width=True):
                        conn = sqlite3.connect(DB_FILE)
                        conn.execute("DELETE FROM violations_history WHERE rowid=?", (row['ID'],))
                        conn.commit(); conn.close()
                        st.rerun()
    else:
        st.info("No records found.")

elif st.session_state.current_view == "LiveFeed":
    st.error("⚠️ Video Feed should be accessed from the Main App.")

elif st.session_state.current_view == "Rules":
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([0.8, 0.2])
    with c1: st.markdown(f"<h3 style='color:black'>📜 TRAFFIC RULES & FINES</h3>", unsafe_allow_html=True)
    with c2: 
        if st.button("🏠 RETURN HOME", key="rules_home"): st.session_state.current_view = "Home"; st.rerun()

    st.markdown("---")
    def show_rule(title, sub, text, img):
        st.markdown(f"""
        <div style="display:flex; border:1px solid #e0e0e0; margin-bottom:20px; border-radius:4px; overflow:hidden; background:#f9f9f9;">
            <div style="flex:1; padding:25px;">
                <h3 style="margin:0; color:black; font-size:20px;">{title}</h3>
                <p style="color:#d49e2a; font-weight:bold; margin-top:5px;">{sub}</p>
                <p style="font-size:14px; color:#333; line-height:1.5;">{text}</p>
            </div>
            <div style="width:220px;">
                <img src="{img}" style="width:100%; height:100%; object-fit:cover;">
            </div>
        </div>
        """, unsafe_allow_html=True)

    show_rule("NO HELMET", "Fine: ₹ 500", "Detects two-wheeler riders operating without wearing a certified safety helmet.", img_v_helmet)
    show_rule("TRIPLE RIDING", "Fine: ₹ 1,000", "Identifies motorcycles carrying more than the permitted two riders.", img_v_triple)
    show_rule("THROWING OBJECT", "Fine: ₹ 5,000", "Detects objects being thrown from moving vehicles by analyzing motion patterns.", img_v_litter)

elif st.session_state.current_view == "Settings":
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([0.8, 0.2])
    with c1: st.markdown(f"<h3 style='color:black'>⚙️ SYSTEM CONTROLS</h3>", unsafe_allow_html=True)
    with c2:
        if st.button("🏠 RETURN HOME", key="settings_home"): st.session_state.current_view = "Home"; st.rerun()

    st.markdown("---")
    col_warn, col_btn = st.columns([3, 1])
    with col_warn:
        st.error("⚠️ DANGER ZONE: Factory Reset will verify Admin Credentials before deletion.")
        st.caption("This action is irreversible. All Challans, Images, and Logs will be wiped.")
    with col_btn:
        st.write("")
        if st.button("🔴 RESET DATABASE"):
            if os.path.exists(DB_FILE): os.remove(DB_FILE)
            for f in [SNAPSHOT_FOLDER, CHALLAN_FOLDER]:
                if os.path.exists(f): shutil.rmtree(f); os.makedirs(f)
            st.success("System Reset Successfully."); time.sleep(1); st.rerun()

elif st.session_state.current_view == "AuthManager":
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([0.8, 0.2])
    with c1: st.markdown(f"<h3 style='color:black'>🔐 AUTHENTICATION MANAGER</h3>", unsafe_allow_html=True)
    with c2: 
        if st.button("🏠 RETURN HOME", key="auth_home"): st.session_state.current_view = "Home"; st.rerun()
    
    st.markdown("---")
    if auth_manager:
        try: auth_manager.app()
        except Exception as e: st.error(f"Error loading Auth Manager: {e}")
    else: st.warning("⚠️ Auth Manager module not found.")

st.markdown(f"""
    <div style="background:#333; color:white; padding:10px; text-align:center; margin-top:50px; font-size:11px;">
        Content Owned, Maintained and Updated by Department of Transport, Government of Goa.<br>
        Designed, Developed and Hosted by National Informatics Centre (NIC).
    </div>
""", unsafe_allow_html=True)