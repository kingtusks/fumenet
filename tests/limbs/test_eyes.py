import cv2
import mss
import numpy as np

region = {"left": 1, "top": 40, "width": 1280, "height": 720}

with mss.mss() as screen:
    frame = np.array(screen.grab(region))

cv2.imwrite("frame.png", frame)