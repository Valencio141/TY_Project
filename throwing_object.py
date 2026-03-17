import cv2
import math
import os
import numpy as np
from ultralytics import YOLO
from collections import deque

# --- CONFIGURATION ---
MODEL_PATH = "throwing.pt"  # Make sure this file is in your folder
CONFIDENCE_THRESHOLD = 0.25
IOU_THRESHOLD = 0.4

# Initialize Model (Lazy Loading)
model = YOLO('models/throwing.pt') 

def load_model():
    global model
    if model is None:
        if os.path.exists(MODEL_PATH):
            model = YOLO(MODEL_PATH)
            print("✅ Littering Model Loaded Successfully!")
        else:
            print(f"❌ Error: Model file '{MODEL_PATH}' not found.")
            return None
    return model

# --- TRACKING STATE ---
# We use this to track objects over time to see if they are moving away from a car
garbage_history = {}  # {id: deque(centers)}
frame_count = 0

# --- MATH HELPER FUNCTIONS ---
def get_center(box):
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)

def calculate_distance(p1, p2):
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

def boxes_overlap(box1, box2):
    # Standard AABB collision detection
    return not (box1[2] < box2[0] or box1[0] > box2[2] or 
                box1[3] < box2[1] or box1[1] > box2[3])

# --- MAIN DETECTION FUNCTION ---
def detect_throwing(frame):
    """
    Detects if a 'Garbage' object is being thrown from a 'Vehicle'.
    Returns: (set_of_violator_ids, annotated_frame)
    """
    global frame_count
    frame_count += 1
    
    model = load_model()
    violator_ids = set()
    
    if model is None:
        return violator_ids, frame

    # 1. Run YOLO Tracking
    # persist=True keeps the ID same across frames
    results = model.track(frame, persist=True, conf=CONFIDENCE_THRESHOLD, iou=IOU_THRESHOLD, verbose=False)[0]
    
    vehicles = []
    garbages = []

    # 2. Parse Detections
    if results.boxes.id is not None:
        boxes = results.boxes.xyxy.cpu().numpy()
        ids = results.boxes.id.cpu().numpy().astype(int)
        clss = results.boxes.cls.cpu().numpy().astype(int)

        for box, obj_id, cls in zip(boxes, ids, clss):
            center = get_center(box)
            
            # NOTE: Check your model's class IDs! 
            # Assuming: 0 = Vehicle, 1 = Garbage
            if cls == 0: 
                vehicles.append((box, center))
            elif cls == 1: 
                garbages.append((obj_id, box, center))
                
                # Update history for garbage objects
                if obj_id not in garbage_history:
                    garbage_history[obj_id] = deque(maxlen=20)
                garbage_history[obj_id].append(center)

    # 3. Analyze Logic (The "Throwing" Check)
    for g_id, g_box, g_center in garbages:
        # Need at least 5 frames of history to judge movement
        if g_id not in garbage_history or len(garbage_history[g_id]) < 5:
            continue
            
        history = garbage_history[g_id]
        
        # Check total movement (Is it flying or just sitting there?)
        total_movement = calculate_distance(history[0], history[-1])
        if total_movement < 10: # Ignore static objects
            continue

        for v_box, v_center in vehicles:
            # If garbage overlaps with car, it's likely still inside or attached -> Ignore
            if boxes_overlap(g_box, v_box):
                continue
            
            # Check Proximity: Garbage must be near a car (e.g., within 400 pixels)
            dist_now = calculate_distance(g_center, v_center)
            
            if dist_now < 400:
                # Check Trajectory: Is it moving AWAY from the car?
                # Compare distance now vs distance 10 frames ago
                past_center = history[0]
                dist_start = calculate_distance(past_center, v_center)
                
                # If it's getting further away, it's a throw!
                if dist_now > (dist_start + 10): 
                    # We found a violation!
                    
                    # Use a generic ID or find the closest vehicle's ID if available
                    # For now, we return the Garbage ID to trigger the capture
                    violator_ids.add(g_id) 
                    
                    # Draw Red Box & Line
                    cv2.rectangle(frame, (int(g_box[0]), int(g_box[1])), (int(g_box[2]), int(g_box[3])), (0, 0, 255), 3)
                    cv2.line(frame, (int(v_center[0]), int(v_center[1])), (int(g_center[0]), int(g_center[1])), (0, 0, 255), 2)
                    cv2.putText(frame, "LITTERING!", (int(g_box[0]), int(g_box[1]-10)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

    return violator_ids, frame