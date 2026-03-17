import cv2
import os

harcascade = "models/haarcascade_russian_plate_number.xml"

def detect_plate_yolo(frame, vehicle_box=None):
    if not os.path.exists(harcascade):
        print(f"⚠️ Error: Haar Cascade file not found at {harcascade}")
        return None, None

    plate_cascade = cv2.CascadeClassifier(harcascade)
    
    # 1. Focus the search area (Improves Haar Cascade accuracy)
    if vehicle_box:
        vx1, vy1, vx2, vy2 = map(int, vehicle_box)
        h, w = frame.shape[:2]
        
        # Ensure coordinates are within frame bounds
        vx1, vy1 = max(0, vx1), max(0, vy1)
        vx2, vy2 = min(w, vx2), min(h, vy2)
        
        # --- SAFETY CHECK 1: Ensure the crop is valid and not 0 pixels ---
        if vx2 <= vx1 or vy2 <= vy1:
            return None, None
            
        search_area = frame[vy1:vy2, vx1:vx2]
        offset_x, offset_y = vx1, vy1
    else:
        search_area = frame
        offset_x, offset_y = 0, 0

    # --- SAFETY CHECK 2: Ensure the search area is large enough for Haar Cascade ---
    if search_area is None or search_area.size == 0 or search_area.shape[0] < 20 or search_area.shape[1] < 20:
        return None, None

    # 2. Convert to Grayscale
    img_gray = cv2.cvtColor(search_area, cv2.COLOR_BGR2GRAY)

    # 3. Detect Plates
    plates = plate_cascade.detectMultiScale(img_gray, scaleFactor=1.1, minNeighbors=4)
    
    min_area = 500
    best_plate = None
    coords = None
    max_area = 0

    # 4. Find the largest valid plate
    for (x, y, w, h) in plates:
        area = w * h
        if area > min_area and area > max_area:
            max_area = area
            
            # Convert local crop coordinates back to global frame coordinates
            gx1 = x + offset_x
            gy1 = y + offset_y
            gx2 = gx1 + w
            gy2 = gy1 + h
            
            best_plate = frame[gy1:gy2, gx1:gx2]
            coords = (gx1, gy1, gx2, gy2)

    return best_plate, coords