import streamlit as st
import sqlite3
import os
import time
import random
import base64

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="E-Challan Payment Gateway",
    page_icon="💳",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# --- PATH CONFIG (UPDATED FOR LOGO LOCATION) ---
# Get the directory where THIS file (payment.py) is located
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(CURRENT_DIR) # Parent directory

# Define DB Path (in main folder)
DB_FILE = os.path.join(BASE_DIR, "rto_system.db")

# Define Logo Path (Check inside 'pages' folder first, then main folder)
logo_path_pages = os.path.join(CURRENT_DIR, "logo.png")
logo_path_main = os.path.join(BASE_DIR, "logo.png")

# pick whichever actually exists; if neither is found the variable will remain empty
if os.path.exists(logo_path_pages):
    final_logo_path = logo_path_pages
elif os.path.exists(logo_path_main):
    final_logo_path = logo_path_main
else:
    final_logo_path = ""

# Helper to get logo as base64
def get_img_as_base64(file_path):
    if file_path and os.path.exists(file_path):
        try:
            with open(file_path, "rb") as f:
                data = f.read()
            return f"data:image/png;base64,{base64.b64encode(data).decode()}"
        except: pass
    return ""

img_logo = get_img_as_base64(final_logo_path) if final_logo_path else ""

# if for some reason the image could not be loaded, show a tiny placeholder or warn
if not img_logo:
    missing = []
    if final_logo_path:
        missing.append(final_logo_path)
    else:
        missing.extend([logo_path_pages, logo_path_main])
    st.warning(f"Logo not found. Checked: {missing}")
    img_logo = "https://via.placeholder.com/70"

# --- CSS STYLING (FIXED VISIBILITY) ---
st.markdown("""
<style>
    /* Hide Streamlit Header/Footer */
    header, footer { visibility: hidden; }
    .block-container { padding-top: 2rem; max-width: 800px; }
    
    /* FORCE GLOBAL WHITE THEME */
    .stApp { background-color: #ffffff; color: #000000; font-family: 'Roboto', sans-serif; }
    
    /* --- FIX ALL LABELS, RADIO BUTTONS, AND TEXT (Forces Black Color) --- */
    /* This targets the text next to radio buttons */
    .stRadio label, .stRadio div[data-testid="stMarkdownContainer"] p {
        color: #000000 !important;
        font-weight: bold;
    }
    
    /* This targets the labels above text inputs */
    .stTextInput label p, .stSelectbox label p { 
        color: #000000 !important; 
        font-weight: bold; 
        font-size: 14px; 
    }

    /* --- FIX INPUT BOX VISIBILITY (Force White Background/Black Text) --- */
    div[data-baseweb="input"], div[data-baseweb="select"] {
        background-color: #ffffff !important;
        border: 1px solid #ccc !important;
        color: #000000 !important;
    }
    input.stTextInput {
        background-color: #ffffff !important;
        color: #000000 !important;
    }
    /* Fix the placeholder text color */
    ::placeholder {
        color: #666 !important;
        opacity: 1;
    }

    /* --- HEADER STYLING --- */
    .main-header {
        display: flex;
        align-items: center;
        justify-content: center;
        padding-bottom: 15px;
        border-bottom: 3px solid #d49e2a;
        margin-bottom: 30px;
        gap: 15px;
    }
    .header-text {
        text-align: left;
    }
    .header-text h2 {
        color: black !important;
        margin: 0;
        font-family: serif;
        font-weight: 800;
        text-transform: uppercase;
        font-size: 24px;
        line-height: 1.2;
    }
    .header-text p {
        color: #555 !important;
        font-size: 12px;
        font-weight: bold;
        margin: 0;
        letter-spacing: 1px;
    }

    /* --- BILL BOX STYLING --- */
    .bill-box {
        background-color: #f9f9f9;
        border: 1px solid #e0e0e0;
        border-top: 4px solid #d49e2a;
        border-radius: 6px;
        padding: 25px;
        margin-bottom: 25px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
    }
    .bill-box h3, .bill-box p, .bill-box td, .bill-box h2 {
        color: #000000 !important;
    }
    
    /* --- BUTTON STYLING --- */
    div.stButton > button { 
        border-radius: 4px; 
        font-weight: bold; 
        text-transform: uppercase; 
        padding: 10px 0; 
        color: #000000; 
        border: 1px solid #ccc;
    }
    /* Primary Action Button (Green) */
    button[kind="primary"] { 
        background-color: #006400 !important; 
        color: white !important; 
        border: none !important; 
    }
    button[kind="primary"]:hover { 
        background-color: #004d00 !important; 
        color: white !important;
    }
    /* Search Button */
    div[data-testid="stHorizontalBlock"] button {
        background-color: #1e3c72;
        color: white;
    }

    /* --- SUCCESS BOX --- */
    .success-box {
        padding: 30px;
        background-color: #f8f9fa;
        border: 1px solid #e0e0e0;
        border-left: 5px solid #006400;
        border-radius: 6px;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    .success-box h1, .success-box p { color: #000 !important; }

    /* --- ALERT/ERROR TEXT FIX --- */
    .stAlert div, .stAlert p, .stError div, .stError p {
        color: #000000 !important;
    }

</style>
""", unsafe_allow_html=True)

# --- FUNCTIONS ---
def get_violation_details(search_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        clean_id = str(search_id).strip()
        query = "SELECT rowid, * FROM violations_history WHERE rowid=? OR plate_number=?"
        c.execute(query, (clean_id, clean_id))
        data = c.fetchone()
    except:
        data = None
    conn.close()
    return data

def process_payment(row_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE violations_history SET status='Paid' WHERE rowid=?", (row_id,))
    conn.commit()
    conn.close()

# --- HEADER SECTION ---
st.markdown(f"""
<div class="main-header">
    <img src="{img_logo}" style="height:70px; display:{'block' if img_logo else 'none'};">
    <div class="header-text">
        <h2>DEPARTMENT OF TRANSPORT, GOA</h2>
        <p>OFFICIAL E-CHALLAN PAYMENT PORTAL</p>
    </div>
</div>
""", unsafe_allow_html=True)

# --- LOGIC TO HANDLE QR CODE SCANS ---
query_params = st.query_params
default_search = query_params.get("plate", "")

if 'payment_success' not in st.session_state:
    st.session_state.payment_success = False

# --- DISPLAY LOGIC ---
if not st.session_state.payment_success:
    
    c1, c2 = st.columns([3, 1])
    with c1:
        search_query = st.text_input("Enter Challan ID / Vehicle Number", value=default_search, placeholder="e.g., 5 or GA08A9375", label_visibility="collapsed")
    with c2:
        search_btn = st.button("🔍 SEARCH", use_container_width=True)

    if search_query or search_btn:
        record = get_violation_details(search_query)
        
        if record:
            v_id, plate, v_type, v_time, _, _, owner, status = record[0], record[1], record[2], record[3], record[4], record[5], record[6], record[7]
            
            if status == "Paid":
                st.success(f"✅ No Pending Dues! Challan for {plate} is already PAID.")
                st.balloons()
            else:
                # --- SHOW BILL ---
                st.markdown(f"""
                <div class="bill-box">
                    <h3 style="margin-top:0; font-family:serif;">VIOLATION DETAILS</h3>
                    <hr style="border-top:1px solid #ccc;">
                    <table style="width:100%; border:none; font-size:15px; color:black;">
                        <tr><td style="padding:5px 0;"><b>Challan ID:</b></td><td style="text-align:right;">#{v_id}</td></tr>
                        <tr><td style="padding:5px 0;"><b>Vehicle No:</b></td><td style="text-align:right;"><b>{plate}</b></td></tr>
                        <tr><td style="padding:5px 0;"><b>Owner Name:</b></td><td style="text-align:right;">{owner}</td></tr>
                        <tr><td style="padding:5px 0;"><b>Violation:</b></td><td style="text-align:right; color:#d9534f !important; font-weight:bold;">{v_type}</td></tr>
                        <tr><td style="padding:5px 0;"><b>Date/Time:</b></td><td style="text-align:right;">{v_time}</td></tr>
                    </table>
                    <hr style="border-top:1px solid #ccc;">
                    <h2 style="color:#000; text-align:center; font-family:serif; margin-bottom:0;">AMOUNT DUE: ₹ 1,000</h2>
                </div>
                """, unsafe_allow_html=True)
                
                # --- FAKE PAYMENT FORM ---
                st.markdown("<h4 style='color:black;'>Select Payment Method</h4>", unsafe_allow_html=True)
                method = st.radio("Method", ["UPI / QR Code", "Credit/Debit Card", "Net Banking"], label_visibility="collapsed", horizontal=True)
                
                with st.container(border=True):
                    if "Card" in method:
                        col1, col2 = st.columns(2)
                        col1.text_input("Card Number", placeholder="XXXX XXXX XXXX XXXX")
                        col2.text_input("CVV", type="password", max_chars=3)
                        st.text_input("Cardholder Name")
                    elif "UPI" in method:
                        st.text_input("Enter UPI ID", placeholder="mobile@upi")
                        st.caption("Or verify via biometric on your device")
                    else:
                        st.selectbox("Select Bank", ["State Bank of India", "HDFC Bank", "ICICI Bank"])
                
                st.write("")
                # --- PAY BUTTON ---
                if st.button(f"🔒 SECURE PAY ₹ 1,000", type="primary", use_container_width=True):
                    with st.spinner("Processing Payment via Razorpay Gateway..."):
                        time.sleep(2) 
                    
                    # UPDATE DATABASE
                    process_payment(v_id)
                    st.session_state.payment_success = True
                    st.rerun()

        else:
            if search_query: 
                st.error("❌ Challan Not Found! Please check the ID or Vehicle Number.")

# --- SUCCESS SCREEN ---
else:
    st.markdown(f"""
    <div class="success-box">
        <h1 style="color:#006400; margin:0;">✅ PAYMENT SUCCESSFUL</h1>
        <p style="color:#555; margin-top:5px;">Transaction ID: TXN_GOA_{random.randint(100000, 999999)}</p>
        <hr style="border-top:1px solid #ddd; margin: 20px 0;">
        <p style="font-size:18px; color:black;">The fine has been cleared in the RTO Database.</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.write("")
    if st.button("Return to Home", type="primary", use_container_width=True):
        st.session_state.payment_success = False
        st.query_params.clear() 
        st.rerun()