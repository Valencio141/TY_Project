import streamlit as st
import base64
import os

def app():
    # --- 1. HELPER FUNCTIONS ---
    def get_img_as_base64(file_path):
        # Determine paths (Check current dir then parent dir)
        current_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.dirname(current_dir)
        
        target_path = os.path.join(current_dir, file_path)
        if not os.path.exists(target_path):
            target_path = os.path.join(base_dir, file_path)

        if os.path.exists(target_path):
            try:
                with open(target_path, "rb") as f:
                    data = f.read()
                return f"data:image/png;base64,{base64.b64encode(data).decode()}"
            except: pass
        return "https://via.placeholder.com/150"

    # Load Images (Assumes images are in the same folder as admin.py)
    img_logo = get_img_as_base64("logo.png")

    # --- 2. CSS STYLING ---
    st.markdown("""
    <style>
        /* Header */
        .page-header {
            display: flex; align-items: center; justify-content: space-between;
            padding-bottom: 15px; border-bottom: 3px solid #d49e2a; margin-bottom: 20px;
        }
        .header-logo { height: 60px; }
        .header-title { font-size: 24px; font-weight: 800; font-family: serif; text-transform: uppercase; color: #000; }
        .header-sub { font-size: 11px; font-weight: bold; color: #555; letter-spacing: 1px; }

        /* Cards */
        .info-card {
            background-color: #f9f9f9;
            border: 1px solid #e0e0e0;
            border-top: 4px solid #d49e2a;
            border-radius: 6px;
            padding: 20px;
            height: 100%;
            box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        }
        .card-head { color: #d49e2a; font-weight: 800; margin-bottom: 10px; font-size: 18px; text-transform: uppercase; }
        .card-text { font-size: 14px; line-height: 1.6; color: #333; text-align: justify; }

        /* List Items */
        .func-item {
            padding: 10px; border-bottom: 1px solid #eee; font-size: 14px; color: #444;
            display: flex; align-items: center; gap: 10px;
        }
        .func-icon { font-size: 18px; }
    </style>
    """, unsafe_allow_html=True)

    # --- 3. HEADER ---
    st.markdown(f"""
    <div class="page-header">
        <div style="display:flex; align-items:center;">
            <img src="{img_logo}" class="header-logo">
            <div style="margin-left:15px;">
                <div class="header-sub">GOVERNMENT OF GOA</div>
                <div class="header-title">DEPARTMENT OF TRANSPORT</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- 4. CONTENT ---

    # Introduction
    st.markdown("""
    <div style="text-align:justify; font-size:16px; line-height:1.8; color:#333; margin-bottom:30px;">
        The <b>Directorate of Transport</b> functions under the provisions of the Motor Vehicles Act, 1988 and the Rules framed thereunder. 
        The Department is responsible for the enforcement of the provisions of the Motor Vehicles Act and Rules, collection of taxes 
        on Motor Vehicles, and promotion of road safety. We are committed to providing citizen-centric services through modernization 
        and computerization of RTOs.
    </div>
    """, unsafe_allow_html=True)

    # Mission & Vision
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("""
        <div class="info-card">
            <div class="card-head">🎯 Our Mission</div>
            <div class="card-text">
                To ensure a safe, efficient, and pollution-free road transport system in the State of Goa. 
                We aim to achieve this through transparency, strict enforcement of traffic rules, and the 
                implementation of advanced technology for traffic management.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="info-card">
            <div class="card-head">👁️ Our Vision</div>
            <div class="card-text">
                To become a model Transport Department in the country by leveraging AI and digital platforms 
                to minimize road accidents, streamline vehicle registration processes, and ensure 100% compliance 
                with road safety standards.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.write("")
    st.write("")

    # Key Functions Section
    st.subheader("📍 Key Functions & Responsibilities")
    st.markdown("---")

    col_a, col_b = st.columns(2)

    with col_a:
        functions_left = [
            ("🚗", "Registration of Motor Vehicles & Issuance of RC"),
            ("🆔", "Issuance of Learner's, Permanent & International Driving Licenses"),
            ("💰", "Collection of Road Tax, Passenger Tax & Border Entry Tax"),
            ("🔍", "Inspection of Vehicles for Fitness Certification"),
        ]
        for icon, text in functions_left:
            st.markdown(f'<div class="func-item"><span class="func-icon">{icon}</span>{text}</div>', unsafe_allow_html=True)

    with col_b:
        functions_right = [
            ("👮", "Enforcement of MV Act: Checking Helmet, Seatbelt, Speeding"),
            ("🚍", "Issuance of Permits for Goods & Passenger Vehicles"),
            ("🚦", "Promotion of Road Safety Awareness Campaigns"),
            ("💻", "Digitization of Records via Vahan & Sarathi Portals"),
        ]
        for icon, text in functions_right:
            st.markdown(f'<div class="func-item"><span class="func-icon">{icon}</span>{text}</div>', unsafe_allow_html=True)

    # --- FOOTER ---
    st.markdown("<br><br><hr>", unsafe_allow_html=True)
    st.markdown("""
    <div style="text-align:center; color:#888; font-size:12px;">
        Content Owned, Maintained and Updated by Directorate of Transport, Govt. of Goa.<br>
        Designed, Developed and Hosted by National Informatics Centre (NIC).
    </div>
    """, unsafe_allow_html=True)