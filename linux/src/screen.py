import sys
import time
import cv2
import mss
import numpy as np

region = {"left": 0, "top": 0, "width": 1280, "height": 720}

def grab(screen):
    return np.array(screen.grab(region))[:, :, :3]

def hp(frame):
    bar = cv2.cvtColor(frame[78:83, 192:660], cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(bar)
    red = ((h < 8) | (h > 170)) & (s > 50) & (v > 60)
    return (red.mean(axis=0) > 0.5).sum() / red.shape[1]

def boss_hp(frame):
    bar = cv2.cvtColor(frame[615:620, 371:1032], cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(bar)
    red = ((h < 10) | (h > 165)) & (s > 50) & (v > 35)
    return (red.mean(axis=0) > 0.5).sum() / red.shape[1]

if __name__ == "__main__":
    with mss.mss() as screen:
        if sys.argv[1:] == ["shot"]:
            cv2.imwrite("shot.png", np.array(screen.grab(screen.monitors[1]))[:, :, :3])
            cv2.imwrite("frame.png", grab(screen))
        else:
            while True:
                frame = grab(screen)
                print(f"{hp(frame):.3f} {boss_hp(frame):.3f}")
                time.sleep(0.5)
