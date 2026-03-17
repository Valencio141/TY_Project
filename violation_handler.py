import sqlite3
from fpdf import FPDF
import datetime
import os
import requests
import qrcode 

# --- CONFIGURATION ---
SNAPSHOT_FOLDER = "violation_records"
CHALLAN_FOLDER = "generated_challans"
DB_FILE = "rto_system.db"
LOGO_FILENAME = "logo.png"

# ⚠️ NETWORK SETTINGS FOR QR CODE
YOUR_LAPTOP_IP = "192.168.1.7" 
PORT = "8501"

# NOTIFICATION SETTINGS
# ⚠️ THIS MUST BE FALSE TO ACTUALLY SEND THE MESSAGE
SIMULATION_MODE = False
GREEN_API_ID = "7103525327"
GREEN_API_TOKEN = "68acb088617a40e7b86becdccc80064e2152bdec3def4b27a4"

# Ensure folders exist
for folder in [SNAPSHOT_FOLDER, CHALLAN_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)

# --- DATABASE INIT ---
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # 1. Existing Violations Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS violations_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_number TEXT, violation_type TEXT, timestamp TEXT,
            snapshot_path TEXT, challan_path TEXT, owner_name TEXT, status TEXT DEFAULT 'Unpaid'
        )
    ''')
    try: cursor.execute("ALTER TABLE violations_history ADD COLUMN status TEXT DEFAULT 'Unpaid'")
    except: pass
    
    # 2. NEW: Vehicle Owners Table (Based on ER Diagram)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS VEHICLE (
            plate_number TEXT PRIMARY KEY,
            owner_name TEXT,
            owner_mobile TEXT
        )
    ''')
    
    # Insert some dummy records for testing if the table is empty
    cursor.execute("SELECT COUNT(*) FROM VEHICLE")
    if cursor.fetchone()[0] == 0:
        test_data = [
            ("GA08A9375", "Rajesh Kumar", "919022612668"), 
            ("MH12DE1433", "Amit Sharma", "919876543210"),
            ("GA03AB1234", "Priya Desai", "918888888888")
        ]
        cursor.executemany("INSERT INTO VEHICLE (plate_number, owner_name, owner_mobile) VALUES (?, ?, ?)", test_data)
        
    conn.commit()
    conn.close()

init_db()

# --- DATABASE HELPERS ---
def get_owner_details(plate_number):
    """
    Fetches owner name and mobile number from the real SQLite database.
    """
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT owner_name, owner_mobile FROM VEHICLE WHERE plate_number = ?", (plate_number,))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return result[0], result[1] # Returns (owner_name, owner_mobile)
    else:
        return "Unknown Violator", None

def save_to_history(plate, violation, snapshot_path, challan_path, owner_name):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO violations_history 
        (plate_number, violation_type, snapshot_path, challan_path, timestamp, owner_name, status) 
        VALUES (?, ?, ?, ?, ?, ?, 'Unpaid')
    ''', (plate, violation, snapshot_path, challan_path, timestamp, owner_name))
    conn.commit()
    conn.close()

# --- QR CODE GENERATOR ---
def generate_payment_qr(plate_number):
    link = f"http://{YOUR_LAPTOP_IP}:{PORT}/payment?plate={plate_number}"
    qr = qrcode.QRCode(box_size=10, border=4)
    qr.add_data(link)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    qr_path = "temp_qr.png"
    img.save(qr_path)
    return qr_path

# --- PDF CLASS ---
class OfficialChallanPDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=15)
        self.set_margins(10, 10, 10)
        
    def draw_header(self, challan_no, qr_path):
        if os.path.exists(LOGO_FILENAME):
            self.image(LOGO_FILENAME, x=10, y=8, w=20)

        if os.path.exists(qr_path):
            self.image(qr_path, x=170, y=8, w=25)
            self.set_xy(165, 34)
            self.set_font('Arial', '', 8)
            self.cell(35, 4, "Scan to Pay", align='C')

        self.set_y(10)
        self.set_font('Arial', 'B', 16)
        self.cell(0, 8, 'GOA TRAFFIC POLICE', ln=True, align='C')
        self.set_font('Arial', 'B', 10)
        self.cell(0, 6, '(Traffic Enforcement Branch)', ln=True, align='C')
        self.set_font('Arial', 'B', 12)
        self.cell(0, 8, 'E-CHALLAN / VIOLATION NOTICE', ln=True, align='C')
        
        self.line(10, 40, 200, 40)
        self.ln(15)

    def add_field(self, label, value, bold=False):
        self.set_font('Arial', 'B' if bold else '', 10)
        self.cell(50, 6, f"{label} :", 0)
        self.multi_cell(0, 6, str(value))

# --- PDF GENERATOR ---
def generate_separate_challan(vehicle_info, violation_data, snapshot_path):
    pdf = OfficialChallanPDF()
    pdf.add_page()
    
    challan_no = f"GA{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    qr_path = generate_payment_qr(vehicle_info['plate'])
    pdf.draw_header(challan_no, qr_path)
    
    pdf.add_field("Challan No", challan_no, bold=True)
    pdf.add_field("Date & Time", datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
    pdf.add_field("Vehicle No", vehicle_info['plate'], bold=True)
    pdf.add_field("Owner Name", vehicle_info['owner'])
    pdf.ln(5)
    
    pdf.set_fill_color(220, 220, 220)
    pdf.cell(10, 8, "#", 1, 0, 'C', 1)
    pdf.cell(130, 8, "Offense / Section", 1, 0, 'L', 1)
    pdf.cell(40, 8, "Fine (INR)", 1, 1, 'R', 1)
    
    pdf.ln()
    pdf.cell(10, 8, "1", 1, 0, 'C')
    pdf.cell(130, 8, f"{violation_data['type']} ({violation_data['act']})", 1, 0, 'L')
    pdf.cell(40, 8, str(violation_data['fine']), 1, 1, 'R')
    
    pdf.ln(10)
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(140, 8, "TOTAL AMOUNT DUE:", 0, 0, 'R')
    pdf.cell(40, 8, f"Rs. {violation_data['fine']}", 1, 1, 'R')

    if os.path.exists(snapshot_path):
        pdf.ln(10)
        pdf.set_font('Arial', 'B', 10)
        pdf.cell(0, 6, "EVIDENCE:", ln=True)
        pdf.image(snapshot_path, x=15, w=160)

    filename = f"Challan_{vehicle_info['plate']}_{datetime.datetime.now().strftime('%H%M%S')}.pdf"
    full_path = os.path.join(CHALLAN_FOLDER, filename)
    pdf.output(full_path)
    
    if os.path.exists(qr_path): os.remove(qr_path)
    
    return full_path

# --- WHATSAPP SENDER ---
def send_whatsapp_alert(plate, violation, fine_amount, pdf_path, target_mobile):
    """
    Sends the WhatsApp message to the dynamically fetched mobile number.
    """
    print(f"\n--- WHATSAPP DEBUG ---")
    print(f"📱 Target Mobile: {target_mobile}")
    
    if SIMULATION_MODE:
        print("⚠️ SIMULATION_MODE is True. Skipping real WhatsApp message.")
        return True
        
    if not target_mobile:
        print(f"❌ Cannot send WhatsApp: No mobile number found for {plate}")
        return False
    
    url = f"https://api.green-api.com/waInstance{GREEN_API_ID}/sendFileByUpload/{GREEN_API_TOKEN}"
    payload = { 
        # Attach the country code and WhatsApp domain
        "chatId": f"{target_mobile}@c.us", 
        "caption": f"🚨 *Traffic Violation Alert*\nVehicle: {plate}\nFine: Rs.{fine_amount}\n\n*Scan the QR code in the PDF to pay.*", 
        "fileName": "challan.pdf" 
    }
    try:
        print(f"📄 Attaching PDF: {pdf_path}")
        with open(pdf_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(url, data=payload, files=files)
            
        if response.status_code == 200:
            print(f"✅ WhatsApp sent successfully to {target_mobile}!")
            return True
        else:
            print(f"❌ Green API Error (Code: {response.status_code})")
            print(f"❌ Error Message: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Python crash while sending WhatsApp: {e}")
        return False
    finally:
        print("----------------------\n")

# --- MAIN PROCESSOR ---
def process_violation_event(detected_plate, violation_type, snapshot_filename):
    # Fetch real data from the DB
    owner_name, owner_mobile = get_owner_details(detected_plate)
    vehicle_info = {"plate": detected_plate, "owner": owner_name}

    if "Helmet" in violation_type: v_data = {"type": "No Helmet", "fine": 500, "act": "S.129"}
    elif "Triple" in violation_type: v_data = {"type": "Triple Riding", "fine": 1000, "act": "S.128"}
    elif "Littering" in violation_type: v_data = {"type": "Littering", "fine": 5000, "act": "S.122"}
    else: v_data = {"type": violation_type, "fine": 500, "act": "MV Act"}

    snapshot_path = os.path.join(SNAPSHOT_FOLDER, snapshot_filename)
    pdf_path = generate_separate_challan(vehicle_info, v_data, snapshot_path)
    
    if pdf_path:
        save_to_history(detected_plate, violation_type, snapshot_path, pdf_path, owner_name)
        # Pass the dynamic mobile number to the sender function
        send_whatsapp_alert(detected_plate, violation_type, v_data['fine'], pdf_path, owner_mobile)
    
    return owner_name, pdf_path