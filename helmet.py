from ultralytics import YOLO
import cv2

# Load your custom HELMET model
model = YOLO('models/helmet.pt') 

classNames = ["Helmet", "No_Helmet"]

def detect_helmet(frame):
    # We use tracking to maintain consistency
    results = model.track(frame, persist=True, conf=0.25, verbose=False)

    violated_ids = set()
    rider_candidates = []

    for r in results:
        boxes = r.boxes
        for box in boxes:
            if box.id is not None:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                cls = int(box.cls[0])
                oid = int(box.id.cpu().numpy()[0])
                conf = float(box.conf[0])
                
                # Store all people detected by the helmet model
                rider_candidates.append({
                    "id": oid, "coords": (x1, y1, x2, y2), 
                    "class": classNames[cls], "y2": y2, "conf": conf
                })

    # --- FRONT RIDER LOGIC ---
    # In your video, the motorcycle is moving toward the camera/down the road.
    # The front rider usually has a specific vertical position.
    # We sort candidates by their vertical position to find the one 'in front'.
    if rider_candidates:
        # Sort by y2 (bottom of the box). 
        # The driver is usually positioned differently than the passenger.
        rider_candidates.sort(key=lambda x: x['y2'], reverse=True)
        
        # Select the lead candidate (The Driver)
        front_rider = rider_candidates[0] 
        
        oid = front_rider["id"]
        x1, y1, x2, y2 = front_rider["coords"]
        currentClass = front_rider["class"]

        if currentClass == "No_Helmet":
            color = (0, 0, 255)
            violated_ids.add(oid)
        else:
            color = (0, 255, 0)

        # Only draw the box for the front rider
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        cv2.putText(frame, f"DRIVER ID:{oid} {currentClass}", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    return violated_ids, frame