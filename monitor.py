import cv2
import numpy as np
import requests
import json
import time

# ===============================
# ESP32-CAM URL
# ===============================
URL = "http://192.168.43.144/capture"
ZONES_FILE = "spots.json"

# ===============================
# SETTINGS
# ===============================
THRESHOLD = 30

# BIG WINDOW SIZE (CHANGE THIS)
WINDOW_WIDTH = 900
WINDOW_HEIGHT = 720

# ===============================
# LOAD ZONES
# ===============================
try:
    with open(ZONES_FILE, "r") as f:
        zones = json.load(f)
except:
    print("❌ spots.json not found!")
    zones = []

# ===============================
# GET FRAME (SAFE)
# ===============================
def get_frame():
    try:
        r = requests.get(URL, timeout=3)
        img = np.array(bytearray(r.content), dtype=np.uint8)
        frame = cv2.imdecode(img, cv2.IMREAD_COLOR)
        return frame
    except:
        return None

# ===============================
# CONNECT CAMERA
# ===============================
print("Connecting to ESP32-CAM...")

frame = None
while frame is None:
    frame = get_frame()
    time.sleep(0.5)

print("Camera Connected!")

gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
baseline = gray.copy()

# Create big window
cv2.namedWindow("Smart Monitor", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Smart Monitor", WINDOW_WIDTH, WINDOW_HEIGHT)

# ===============================
# MAIN LOOP
# ===============================
while True:

    frame = get_frame()
    if frame is None:
        print("⚠ Frame lost, retrying...")
        time.sleep(0.5)
        continue

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    output = frame.copy()

    # ===============================
    # PROCESS EACH ZONE
    # ===============================
    for zone in zones:
        x, y, w, h, name = zone

        roi_current = gray[y:y+h, x:x+w]
        roi_baseline = baseline[y:y+h, x:x+w]

        if roi_current.shape != roi_baseline.shape:
            continue

        diff = cv2.absdiff(roi_baseline, roi_current)
        score = np.mean(diff)

        # DETECTION
        if score > THRESHOLD:
            color = (0, 0, 255)
            label = f"{name} REMOVED"
        else:
            color = (0, 255, 0)
            label = f"{name} SAFE"

        cv2.rectangle(output, (x, y), (x+w, y+h), color, 2)
        cv2.putText(output, label, (x, y-5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    # ===============================
    # RESIZE FOR BIG DISPLAY
    # ===============================
    display = cv2.resize(output, (WINDOW_WIDTH, WINDOW_HEIGHT))

    cv2.imshow("Smart Monitor", display)

    key = cv2.waitKey(1) & 0xFF

    # EXIT
    if key == 27:
        break

    # RESET BASELINE
    if key == ord('r'):
        print("🔄 Resetting baseline...")
        baseline = gray.copy()

cv2.destroyAllWindows()
