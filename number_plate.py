import cv2
import easyocr
import re
import numpy as np

# Initialize OCR Reader
# We remove 'gpu=False' if you have a GPU, otherwise keep it.
print("Loading Robust OCR Engine...")
reader = easyocr.Reader(['en'], gpu=True) 

def extract_plate_number(plate_crop):
    """
    Tries multiple methods to extract text from a plate image.
    """
    if plate_crop is None or plate_crop.size == 0:
        return "UNKNOWN"

    # --- 1. IMAGE UPSCALING (Crucial for small plates) ---
    # Make the image 3x bigger so the text is clearer for the AI
    height, width = plate_crop.shape[:2]
    if height < 50:
        factor = 3
    else:
        factor = 2
        
    scaled = cv2.resize(plate_crop, None, fx=factor, fy=factor, interpolation=cv2.INTER_CUBIC)

    # --- 2. ATTEMPT 1: GRAYSCALE + SHARPEN ---
    gray = cv2.cvtColor(scaled, cv2.COLOR_BGR2GRAY)
    
    # Sharpening kernel
    kernel = np.array([[0, -1, 0], [-1, 5,-1], [0, -1, 0]])
    sharpened = cv2.filter2D(gray, -1, kernel)
    
    text = run_ocr(sharpened)
    if text: return text

    # --- 3. ATTEMPT 2: BRIGHTNESS THRESHOLD (Binary Black/White) ---
    # Otsu's thresholding automatically finds the best separation
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    text = run_ocr(thresh)
    if text: return text

    # --- 4. ATTEMPT 3: RAW COLOR (Last resort) ---
    text = run_ocr(scaled)
    if text: return text

    return "UNKNOWN"

def run_ocr(image):
    """
    Helper to run EasyOCR with specific allowlist.
    """
    try:
        # allowlist='...' tells it to IGNORE symbols like @, #, -, etc.
        result = reader.readtext(image, detail=0, allowlist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
        
        if not result: return None
        
        # Combine all found chunks (e.g. "GA" + "08")
        full_text = "".join(result).upper()
        
        # Clean up regex just in case
        clean_text = re.sub(r'[^A-Z0-9]', '', full_text)
        
        # Validation: Is it long enough to be a partial plate?
        if len(clean_text) >= 4:
            return clean_text
            
    except Exception as e:
        print(f"OCR Error: {e}")
        pass
        
    return None