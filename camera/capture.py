import cv2

def capture_frame():
    cam = cv2.VideoCapture(0)

    if not cam.isOpened():
        raise RuntimeError("Kamera se ne može otvoriti.")

    ret, frame = cam.read()
    cam.release()

    if not ret:
        raise RuntimeError("Ne mogu pročitati sliku s kamere.")

    return frame
