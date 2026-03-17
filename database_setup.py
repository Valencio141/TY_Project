import sqlite3

def init_db():
    conn = sqlite3.connect('rto_system.db')
    cursor = conn.cursor()

    # 1. Create Vehicles Table (The "RTO Registry")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vehicles (
            plate_number TEXT PRIMARY KEY,
            owner_name TEXT,
            mobile_number TEXT,
            vehicle_model TEXT
        ) 
    ''')

    # 2. Create Violation History Table
    # WE ADDED 'challan_path TEXT' HERE TO FIX YOUR ERROR
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS violations_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_number TEXT,
            violation_type TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            snapshot_path TEXT,
            challan_path TEXT,
            FOREIGN KEY (plate_number) REFERENCES vehicles (plate_number)
        )
    ''')

    # 3. Add Demo Data (Includes your Target Plate GA08A9375)
    test_data = [
        ('GA08A9375', 'Rahul Naik', '+91 98220 12345', 'Honda Dio (Black)'),
        ('MH12AB1234', 'Aditya Sharma', '+91 98765 43210', 'Honda Activa'),
        ('DL3CAN5678', 'Priya Verma', '+91 99887 76655', 'Royal Enfield')
    ]
    
    cursor.executemany('INSERT OR IGNORE INTO vehicles VALUES (?,?,?,?)', test_data)

    conn.commit()
    conn.close()
    print("✅ Database initialized! 'challan_path' column is now present.")

if __name__ == '__main__':
    init_db()