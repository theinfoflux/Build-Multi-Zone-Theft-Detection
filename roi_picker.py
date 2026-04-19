import cv2
import requests
import numpy as np
import json

# ===============================
# ESP32-CAM URL
# ===============================
URL = "http://192.168.43.144/capture"
FILE = "spots.json"

# ===============================
# WINDOW SIZE
# ===============================
WINDOW_W = 1100
WINDOW_H = 700

# ===============================
# VARIABLES
# ===============================
spots = []
frame = None
temp_frame = None
ix = iy = 0
drawing = False

# ===============================
# LOAD OLD ZONES
# ===============================
try:
    with open(FILE, "r") as f:
        spots = json.load(f)
except:
    spots = []

# ===============================
# GET FRAME
# ===============================
def get_frame():
    try:
        r = requests.get(URL, timeout=3)
        img = np.array(bytearray(r.content), dtype=np.uint8)
        return cv2.imdecode(img, cv2.IMREAD_COLOR)
    except:
        return None

# ===============================
# DRAW SAVED ZONES
# ===============================
def draw(img):
    for s in spots:
        x, y, w, h, name = s
        cv2.rectangle(img, (x, y), (x+w, y+h), (0,255,0), 2)
        cv2.putText(img, name, (x, y-5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)

# ===============================
# AUTO SAVE
# ===============================
def save():
    with open(FILE, "w") as f:
        json.dump(spots, f, indent=2)
    print(f"✔ Saved {len(spots)} zones")

# ===============================
# MOUSE EVENT
# ===============================
def mouse(event, x, y, flags, param):
    global ix, iy, drawing, frame, temp_frame

    if frame is None:
        return

    scale_x = frame.shape[1] / WINDOW_W
    scale_y = frame.shape[0] / WINDOW_H

    rx = int(x * scale_x)
    ry = int(y * scale_y)

    # START
    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True
        ix, iy = rx, ry

    # LIVE DRAW
    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        temp_frame = frame.copy()

        draw(temp_frame)

        cv2.rectangle(temp_frame, (ix, iy), (rx, ry), (0,255,255), 2)

    # FINALIZE
    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False

        x1 = min(ix, rx)
        y1 = min(iy, ry)
        w = abs(rx - ix)
        h = abs(ry - iy)

        if w > 20 and h > 20:
            name = input("Enter object name: ")
            spots.append([x1, y1, w, h, name])
            save()

# ===============================
# WINDOW SETUP
# ===============================
cv2.namedWindow("ROI Picker", cv2.WINDOW_NORMAL)
cv2.resizeWindow("ROI Picker", WINDOW_W, WINDOW_H)
cv2.setMouseCallback("ROI Picker", mouse)

print("📡 Connecting camera...")

# ===============================
# MAIN LOOP
# ===============================
while True:

    frame = get_frame()
    if frame is None:
        continue

    # choose display frame
    if temp_frame is not None:
        display = temp_frame.copy()
    else:
        display = frame.copy()

    draw(display)

    cv2.putText(display, "Drag = Draw | Z = Undo | ESC = Exit",
                (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

    show = cv2.resize(display, (WINDOW_W, WINDOW_H))
    cv2.imshow("ROI Picker", show)

    key = cv2.waitKey(1) & 0xFF

    # UNDO
    if key == ord('z'):
        if spots:
            spots.pop()
            save()

    # EXIT
    elif key == 27:
        save()
        break

cv2.destroyAllWindows()
