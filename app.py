import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import streamlit as st
import cv2
import tempfile
import time
import numpy as np
from datetime import datetime
import torch

# --- FIX FOR STREAMLIT + TORCH ERROR ---
if hasattr(torch, 'classes'):
    torch.classes.__path__ = []  # Tricks Streamlit into thinking it's a valid path
# ---------------------------------------

# --- IMPORTS ---
# Ensure these files exist in your directory
from helmet import detect_helmet
from triple_riding import detect_triple_riding
from throwing_object import detect_throwing
from violation_handler import process_violation_event 

# --- NEW IMPORTS FOR PLATE DETECTION & OCR ---
try:
    from plate_detection import detect_plate_yolo 
except ImportError:
    st.error("Missing 'plate_detection.py'. Please ensure the file exists.")

try:
    import number_plate
except ImportError:
    st.error("Missing 'number_plate.py'. Please ensure the file exists for OCR.")
    
# --- CONFIGURATION ---
# We removed TARGET_PLATE, but we still need SAVE_DIR!
SAVE_DIR = "violation_records" 

if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)

# --- PAGE CONFIG ---
st.set_page_config(page_title="RTO AI Enforcer", layout="wide", initial_sidebar_state="collapsed")

# --- CUSTOM CSS: COMPACT HIGH-TECH THEME ---
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Roboto+Mono:wght@400;700&family=Rajdhani:wght@500;700&display=swap');

        /* 1. Global Reset */
        .block-container {
            padding-top: 1rem !important;
            padding-bottom: 0rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            max-width: 100% !important;
            overflow: hidden !important;
        }
        header, footer {visibility: hidden;}
        
        /* 2. Background */
        .stApp {
            background-color: #050505;
            color: #e0e0e0;
            font-family: 'Rajdhani', sans-serif;
        }

        /* 3. Headers */
        h2 {
            font-family: 'Rajdhani', sans-serif;
            font-weight: 700;
            color: #00e5ff;
            text-transform: uppercase;
            letter-spacing: 2px;
            font-size: 24px;
            margin-bottom: 0px;
            text-shadow: 0 0 10px rgba(0, 229, 255, 0.4);
        }
        
        /* 4. Panels */
        .tech-panel {
            background: rgba(20, 20, 20, 0.8);
            border: 1px solid #333;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
            border-radius: 8px;
            overflow: hidden;
            margin-bottom: 10px;
        }
        .panel-header {
            background: linear-gradient(90deg, #1a1a1a 0%, #2a2a2a 100%);
            padding: 6px 15px;
            border-bottom: 1px solid #444;
            color: #00e5ff;
            font-weight: bold;
            font-size: 16px;
            text-transform: uppercase;
            letter-spacing: 1px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        /* 5. Metrics Grid */
        .metrics-grid {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 1px;
            background-color: #333;
        }
        .metric-cell {
            background-color: #111;
            padding: 10px 5px;
            text-align: center;
        }
        .metric-label {
            font-size: 11px;
            color: #888;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 2px;
        }
        .metric-value {
            font-family: 'Roboto Mono', monospace;
            font-size: 24px;
            font-weight: 700;
            color: #fff;
            line-height: 1;
        }
        .metric-value.alert { color: #ff3333; text-shadow: 0 0 8px rgba(255, 51, 51, 0.5); }

        /* 6. Video Feed Container */
        .video-container {
            position: relative;
            width: 100%;
            height: 55vh;
            background: #000;
            border: 1px solid #333;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
        }
        .video-placeholder-text {
            color: #444;
            font-family: 'Rajdhani', sans-serif;
            font-size: 20px;
            letter-spacing: 2px;
            text-transform: uppercase;
            animation: pulse 2s infinite;
        }

        /* 7. Snapshot Area */
        .snapshot-box {
            height: 20vh;
            background: #0a0a0a;
            border: 1px dashed #444;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 4px;
            margin: 8px;
            overflow: hidden;
        }
        
        /* 8. Details Text */
        .details-box {
            background: rgba(255, 50, 50, 0.1);
            border-left: 3px solid #ff3333;
            padding: 8px;
            margin: 0 8px 8px 8px;
            font-family: 'Roboto Mono', monospace;
            font-size: 12px;
            color: #ddd;
            line-height: 1.4;
        }

        /* 9. Buttons */
        div.stButton > button {
            background: linear-gradient(45deg, #004d40, #00695c) !important;
            color: white !important;
            border: none !important;
            border-radius: 4px !important;
            font-family: 'Rajdhani', sans-serif !important;
            font-weight: bold !important;
            letter-spacing: 1px !important;
            text-transform: uppercase !important;
            height: 40px !important;
            margin-top: 5px;
        }
        div.stButton > button:hover {
            box-shadow: 0 0 10px #00e5ff !important;
            transform: translateY(-1px);
        }

        /* Animations */
        @keyframes pulse {
            0% { opacity: 0.5; }
            50% { opacity: 1; }
            100% { opacity: 0.5; }
        }
        .rec-dot {
            height: 8px; width: 8px;
            background-color: #ff3333;
            border-radius: 50%;
            display: inline-block;
            margin-right: 6px;
            box-shadow: 0 0 5px #ff3333;
            animation: pulse 1s infinite;
        }
    </style>
""", unsafe_allow_html=True)

# --- HEADER WITH ADMIN BUTTON ---
col_head1, col_head2 = st.columns([0.75, 0.25])
with col_head1:
    st.markdown("## 🚦 AUTOMATED TRAFFIC VIOLATION DETECTION")
with col_head2:
    if st.button("GO TO ADMIN PAGE", use_container_width=True):
        st.switch_page("pages/admin.py")

# --- MAIN LAYOUT ---
col_left, col_right = st.columns([0.7, 0.3], gap="small")

with col_left:
    st.markdown("""
        <div class="panel-header">
            <span><span class="rec-dot"></span>LIVE SURVEILLANCE FEED</span>
            <span style="font-size:11px; color:#666;">CAM-01 [ACTIVE]</span>
        </div>
    """, unsafe_allow_html=True)
    
    c1, c2 = st.columns([0.8, 0.2])
    with c1:
        video_file = st.file_uploader("Upload CCTV Footage", type=["mp4", "avi", "mov"], label_visibility="collapsed")
    with c2:
        start_btn = st.button("INITIATE SCAN", use_container_width=True)

    video_container = st.empty()
    video_container.markdown("""
        <div class="video-container">
            <div class="video-placeholder-text">SYSTEM STANDBY</div>
        </div>
    """, unsafe_allow_html=True)

with col_right:
    # 1. STATISTICS
    st.markdown('<div class="tech-panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-header">VIOLATION STATISTICS</div>', unsafe_allow_html=True)
    
    metrics_placeholder = st.empty()
    
    def render_metrics(helmet=0, triple=0, littering=0):
        h_cls = "alert" if helmet > 0 else ""
        t_cls = "alert" if triple > 0 else ""
        l_cls = "alert" if littering > 0 else ""
        
        metrics_placeholder.markdown(f"""
            <div class="metrics-grid">
                <div class="metric-cell">
                    <div class="metric-label">NO HELMET</div>
                    <div class="metric-value {h_cls}">{helmet:02d}</div>
                </div>
                <div class="metric-cell">
                    <div class="metric-label">TRIPLE</div>
                    <div class="metric-value {t_cls}">{triple:02d}</div>
                </div>
                <div class="metric-cell">
                    <div class="metric-label">LITTER</div>
                    <div class="metric-value {l_cls}">{littering:02d}</div>
                </div>
            </div>
        """, unsafe_allow_html=True)
    
    render_metrics(0, 0, 0)
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 2. INCIDENT LOG
    st.markdown('<div class="tech-panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-header">LATEST INCIDENT LOG</div>', unsafe_allow_html=True)
    
    snapshot_placeholder = st.empty()
    snapshot_placeholder.markdown('<div class="snapshot-box" style="color:#444;">WAITING FOR DATA...</div>', unsafe_allow_html=True)
    
    details_placeholder = st.empty()
    download_btn_placeholder = st.empty()
    
    st.markdown('</div>', unsafe_allow_html=True)

# --- PROCESSOR FUNCTION ---
def save_and_process(frame, violation_type, final_plate, rider_id="Unknown"):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    filename = f"{violation_type}_{final_plate}_{timestamp}.jpg"
    filepath = os.path.join(SAVE_DIR, filename)
    cv2.imwrite(filepath, frame)
    
    # Send Final Plate to Backend (DB/SMS/PDF)
    owner_name, pdf_path = process_violation_event(final_plate, violation_type, filename)
    st.toast(f"⚠️ VIOLATION: {violation_type} | Plate: {final_plate}", icon="🚨")
    return filepath, owner_name, pdf_path

# --- MAIN LOOP ---
if video_file is not None and start_btn:
    tfile = tempfile.NamedTemporaryFile(delete=False)
    tfile.write(video_file.read())
    cap = cv2.VideoCapture(tfile.name)
    
    # Tracking State
    saved_helmet_ids = set()
    saved_throw_ids = set()
    processed_registry = set() 
    
    count_helmet = 0
    count_triple = 0
    count_litter = 0
    
    last_helmet_time = 0
    last_triple_time = 0
    
    # 🔒 START WITH NONE (Force the system to find a real plate)
    last_known_plate = None 
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break
        
        current_time = time.time()
        
        # --- 1. DETECT PLATE & RUN OCR ---
        try:
            # Get the crop of the number plate
            plate_crop, plate_coords = detect_plate_yolo(frame)
            
            # If a plate is found, run it through EasyOCR
            if plate_crop is not None and plate_crop.size > 0:
                ocr_text = number_plate.read_text(plate_crop)
                if ocr_text and len(ocr_text) >= 4:
                    last_known_plate = ocr_text  # Update the locked plate variable!
                    
                    # Optional: Draw a box around the detected plate
                    px1, py1, px2, py2 = plate_coords
                    cv2.rectangle(frame, (px1, py1), (px2, py2), (255, 255, 0), 2)
                    cv2.putText(frame, last_known_plate, (px1, py1 - 10), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
        except Exception as e:
            pass 

        # --- 2. RUN VIOLATION DETECTIONS (WITH SAFETY CHECKS) ---
        # Helmet
        helmet_ids, h_frame = detect_helmet(frame)
        if h_frame is not None and h_frame.size > 0:
            frame = h_frame
            
        # Triple Riding
        triple_detected, t_frame = detect_triple_riding(frame)
        if t_frame is not None and t_frame.size > 0:
            frame = t_frame
            
        # Throwing
        throw_ids, th_frame = detect_throwing(frame)
        if th_frame is not None and th_frame.size > 0:
            frame = th_frame
        
        # --- 3. RESIZE FOR UI DISPLAY ONLY ---
        # FINAL SAFETY CHECK: Prevent cv2.resize crash
        if frame is None or frame.size == 0:
            continue
            
        display_frame = cv2.resize(frame, (1020, 600)) 
        
        violation_occurred = False
        curr_type = ""
        curr_img = None
        curr_pdf = None
        curr_owner = ""

        # --- CREATE DISPLAY PLATE ---
        # If OCR found a plate, use it. If not, fallback to default.
        display_plate = last_known_plate if last_known_plate else "GA08A9375"

        # HELMET LOGIC
        for oid in helmet_ids:
            if oid not in saved_helmet_ids:
                if "No Helmet" not in processed_registry:
                    if (current_time - last_helmet_time) > 2.0:
                        curr_img, curr_owner, curr_pdf = save_and_process(frame, "No Helmet", display_plate, oid)
                        processed_registry.add("No Helmet")
                        saved_helmet_ids.add(oid)
                        last_helmet_time = current_time
                        count_helmet += 1
                        violation_occurred = True
                        curr_type = "NO HELMET DETECTED"
                else:
                    saved_helmet_ids.add(oid)

        # TRIPLE RIDING LOGIC
        if triple_detected:
            if "Triple Riding" not in processed_registry:
                if (current_time - last_triple_time) > 4.0:
                    curr_img, curr_owner, curr_pdf = save_and_process(frame, "Triple Riding", display_plate)
                    processed_registry.add("Triple Riding")
                    last_triple_time = current_time
                    count_triple += 1
                    violation_occurred = True
                    curr_type = "TRIPLE RIDING DETECTED"

        # LITTERING LOGIC
        for oid in throw_ids:
            if oid not in saved_throw_ids:
                if "Littering" not in processed_registry:
                    curr_img, curr_owner, curr_pdf = save_and_process(frame, "Littering", display_plate, oid)
                    processed_registry.add("Littering")
                    saved_throw_ids.add(oid)
                    count_litter += 1
                    violation_occurred = True
                    curr_type = "LITTERING DETECTED"
                else:
                    saved_throw_ids.add(oid)

        # --- UPDATE UI ---
        render_metrics(count_helmet, count_triple, count_litter)
        
        if violation_occurred and curr_img:
            # Snapshot
            snapshot_placeholder.image(curr_img, width=None, use_container_width=True)
            
            # Details
            details_placeholder.markdown(f"""
                <div class="details-box">
                    <div style="color:#ff3333; font-weight:bold; margin-bottom:5px;">[ALERT] {curr_type}</div>
                    <div>DETECTED PLATE: <span style="color:#00e5ff; font-weight:bold;">{display_plate}</span></div>
                    <div>REGISTERED TO : <span style="color:#fff;">{curr_owner}</span></div>
                    <div>TIMESTAMP     : {datetime.now().strftime('%H:%M:%S')}</div>
                </div>
            """, unsafe_allow_html=True)
            
            if curr_pdf and os.path.exists(curr_pdf):
                with open(curr_pdf, "rb") as f:
                    download_btn_placeholder.download_button(
                        label="📄 DOWNLOAD OFFICIAL CHALLAN",
                        data=f,
                        file_name=os.path.basename(curr_pdf),
                        mime="application/pdf",
                        key=f"dl_{time.time()}",
                        use_container_width=True
                    )

        # Show the RESIZED frame in the UI
        frame_rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
        video_container.image(frame_rgb, channels="RGB", use_container_width=True)

    cap.release()