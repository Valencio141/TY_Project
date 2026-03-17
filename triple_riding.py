from ultralytics import YOLO
import cv2

# Load standard COCO model (Pre-trained on Person & Motorcycle)
# We do NOT use your custom model here because standard YOLO is already best at this.
model = YOLO('models/triple_riding.pt') 

def detect_triple_riding(frame):
    """
    Detects if more than 2 people are riding a single motorcycle.
    Returns: (bool_violation_detected, annotated_frame)
    """
    # Detect ONLY Person (0) and Motorcycle (3)
    results = model(frame, classes=[0, 3], conf=0.5, verbose=False)
    
    persons = []
    bikes = []
    violation = False

    # 1. Separate detections into People and Bikes
    for r in results:
        boxes = r.boxes
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0]
            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
            cls = int(box.cls[0])
            
            if cls == 0: # Person
                persons.append([x1, y1, x2, y2])
            elif cls == 3: # Motorcycle
                bikes.append([x1, y1, x2, y2])

    # 2. Match People to Bikes
    for bx1, by1, bx2, by2 in bikes:
        rider_count = 0
        
        # Expand bike box slightly to catch riders sitting on the edge
        bike_area = (bx2 - bx1) * (by2 - by1)
        
        for px1, py1, px2, py2 in persons:
            # Calculate Intersection (Overlap)
            ox1 = max(bx1, px1)
            oy1 = max(by1, py1)
            ox2 = min(bx2, px2)
            oy2 = min(by2, py2)
            
            w = max(0, ox2 - ox1)
            h = max(0, oy2 - oy1)
            intersection = w * h
            
            person_area = (px2 - px1) * (py2 - py1)
            
            # LOGIC: If 15% of the person overlaps the bike, count them as a rider
            if intersection > (0.15 * person_area):
                rider_count += 1

        # 3. Check for Violation (More than 2 people)
        if rider_count > 2:
            violation = True
            # Draw RED box around the bike
            cv2.rectangle(frame, (bx1, by1), (bx2, by2), (0, 0, 255), 4)
            cv2.putText(frame, f'TRIPLE RIDING: {rider_count} Ppl', (bx1, by1 - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        else:
            # Draw GREEN box (Normal)
            cv2.rectangle(frame, (bx1, by1), (bx2, by2), (0, 255, 0), 2)

    return violation, frame