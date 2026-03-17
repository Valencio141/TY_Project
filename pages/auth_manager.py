import streamlit as st
import sqlite3
import pandas as pd
import time

# --- CONFIGURATION ---
DB_FILE = "rto_system.db"
SUPER_ADMIN_USER = "root"
SUPER_ADMIN_PASS = "root123"  # Master password

def app():
    # --- INTERNAL SESSION STATE ---
    if 'super_auth' not in st.session_state:
        st.session_state.super_auth = False

    # --- CSS STYLING (Scoped to fix visibility) ---
    st.markdown("""
        <style>
        /* Force Buttons to be Green with White Text (Fixes "Create Account" visibility) */
        div.stButton > button {
            background-color: #00695c !important;
            color: #ffffff !important;
            border: none;
            font-weight: bold;
            border-radius: 4px;
        }
        div.stButton > button:hover {
            background-color: #000000 !important;
            color: #ffffff !important;
        }
        
        /* Secondary "Logout" or "Remove" buttons can be red/grey if needed, 
           but we keep green for consistency or use specific overrides */
        
        /* User Row Styling - Force White/Grey Background to avoid Yellow bleed */
        .user-row {
            display: flex; 
            justify-content: space-between;
            align-items: center;
            background-color: #f9f9f9 !important; /* Force Light Grey */
            padding: 12px 15px;
            border-radius: 6px;
            border: 1px solid #e0e0e0;
            margin-bottom: 8px;
        }
        .user-name { font-weight: bold; color: #000; font-size: 15px; }
        .user-role { font-size: 12px; color: #666; background: #eee; padding: 2px 6px; border-radius: 4px; }
        
        /* Lock Icon Visibility */
        .lock-icon {
            text-align: center;
            color: #333333 !important; /* Dark Grey (Visible) */
            font-size: 16px;
            padding-top: 10px;
        }

        /* Input Fields */
        .stTextInput input { background-color: #fff !important; color: #000 !important; border: 1px solid #ccc; }
        .stTextInput label p { font-weight: bold; color: #333; }
        
        /* Headers */
        .section-header {
            font-size: 16px;
            font-weight: 800;
            color: #333;
            margin-bottom: 15px;
            border-bottom: 2px solid #d49e2a; 
            padding-bottom: 5px;
            text-transform: uppercase;
        }
        
        /* Container Card */
        .auth-card {
            background-color: #ffffff;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            margin-bottom: 20px;
        }

        /* --- NEW: Force Alert/Info Text to be Black --- */
        .stAlert div, .stAlert p {
            color: #000000 !important;
        }
        </style>
    """, unsafe_allow_html=True)

    # --- HEADER ---
    c1, c2 = st.columns([0.8, 0.2])
    with c1: 
        st.markdown("<h2 style='margin:0; padding:0; color:black;'>SYSTEM ADMINISTRATOR</h2>", unsafe_allow_html=True)
        st.caption("Manage Authorized RTO Officers")
    with c2: 
        if st.button("⬅ BACK TO SETTINGS"):
            st.session_state.current_view = "Settings"
            st.rerun()
    st.markdown("---")

    # ==========================================
    # 1. SUPER ADMIN LOGIN GATEKEEPER
    # ==========================================
    if not st.session_state.super_auth:
        st.markdown("<br>", unsafe_allow_html=True)
        c_spacer, c_login, c_spacer2 = st.columns([1, 1.5, 1])
        
        with c_login:
            st.info("🔒 Restricted Access: Database Administrator Only")
            u = st.text_input("System Administrator ID")
            p = st.text_input("Password", type="password")
            
            if st.button("VERIFY ACCESS", type="primary", use_container_width=True):
                if u == SUPER_ADMIN_USER and p == SUPER_ADMIN_PASS:
                    st.session_state.super_auth = True
                    st.success("Access Granted.")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error("Invalid Credentials.")
        return 

    # ==========================================
    # 2. MANAGEMENT DASHBOARD
    # ==========================================
    
    col_left, col_right = st.columns([1, 1.5], gap="large")

    # --- LEFT COLUMN: ADD NEW OFFICER ---
    with col_left:
        st.markdown("<div class='auth-card'>", unsafe_allow_html=True)
        st.markdown("<div class='section-header'>➕ Add New Officer</div>", unsafe_allow_html=True)
        
        with st.form("add_user_form", clear_on_submit=True):
            new_user = st.text_input("Officer Username")
            new_pass = st.text_input("Set Password", type="password")
            
            # This button will now be Green with White text due to the CSS above
            submitted = st.form_submit_button("CREATE ACCOUNT", use_container_width=True)
            
            if submitted:
                if new_user and new_pass:
                    if " " in new_user:
                        st.error("Username cannot contain spaces.")
                    else:
                        try:
                            conn = sqlite3.connect(DB_FILE)
                            cursor = conn.cursor()
                            cursor.execute("INSERT INTO admin_users (username, password) VALUES (?, ?)", (new_user, new_pass))
                            conn.commit()
                            conn.close()
                            st.success(f"Officer '{new_user}' added successfully!")
                            time.sleep(1)
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("Error: Username already exists.")
                        except Exception as e:
                            st.error(f"Error: {e}")
                else:
                    st.warning("Please enter both Username and Password.")
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🔓 LOCK CONSOLE (LOGOUT)", type="secondary", use_container_width=True):
            st.session_state.super_auth = False
            st.rerun()

    # --- RIGHT COLUMN: USER LIST ---
    with col_right:
        st.markdown("<div class='auth-card'>", unsafe_allow_html=True)
        st.markdown("<div class='section-header'>👥 Active RTO Authorities</div>", unsafe_allow_html=True)
        
        conn = sqlite3.connect(DB_FILE)
        try:
            df = pd.read_sql_query("SELECT username FROM admin_users", conn)
        except:
            df = pd.DataFrame()
        conn.close()

        if not df.empty:
            for index, row in df.iterrows():
                username = row['username']
                
                with st.container():
                    c1, c2 = st.columns([3, 1])
                    
                    with c1:
                        if username == 'admin':
                            # Admin Row: Light background, Gold border
                            st.markdown(f"""
                            <div class="user-row" style="border-left: 5px solid #d49e2a;">
                                <span class="user-name">{username}</span>
                                <span class="user-role" style="background:#d49e2a; color:white;">MAIN ADMIN</span>
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            # Standard Row: White background
                            st.markdown(f"""
                            <div class="user-row">
                                <span class="user-name">{username}</span>
                                <span class="user-role">OFFICER</span>
                            </div>
                            """, unsafe_allow_html=True)
                    
                    with c2:
                        if username != 'admin':
                            if st.button("🗑️ Remove", key=f"del_{username}"):
                                conn = sqlite3.connect(DB_FILE)
                                conn.execute("DELETE FROM admin_users WHERE username = ?", (username,))
                                conn.commit()
                                conn.close()
                                st.rerun()
                        else:
                            # Fixed visibility for the lock icon
                            st.markdown("<div class='lock-icon'>🔒</div>", unsafe_allow_html=True)
        else:
            st.info("No active users found.")
            
        st.markdown("</div>", unsafe_allow_html=True)