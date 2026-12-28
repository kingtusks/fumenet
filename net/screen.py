import time
import cv2
import mss
import numpy as np

region = {"left": 1, "top": 40, "width": 1280, "height": 720}

def grab(screen):
    return np.array(screen.grab(region))[:, :, :3]

def hp(frame):
    bar = cv2.cvtColor(frame[78:83, 192:660], cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(bar)
    red = ((h < 8) | (h > 170)) & (s > 50) & (v > 60)
    return (red.mean(axis=0) > 0.5).sum() / red.shape[1]

with mss.MSS() as screen:
    while True:
        print(f"{hp(grab(screen)):.3f}")
        time.sleep(0.5)