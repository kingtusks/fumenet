import ctypes
import json
import os
import time

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "route.json")

class pad_state(ctypes.Structure):
    _fields_ = [
        ("packet", ctypes.c_uint32),
        ("buttons", ctypes.c_uint16),
        ("lt", ctypes.c_uint8),
        ("rt", ctypes.c_uint8),
        ("lx", ctypes.c_int16),
        ("ly", ctypes.c_int16),
        ("rx", ctypes.c_int16),
        ("ry", ctypes.c_int16),
    ]

def pressed(key):
    return ctypes.windll.user32.GetAsyncKeyState(key) & 0x8000

def record():
    xinput = ctypes.windll.xinput1_4
    state = pad_state()
    if xinput.XInputGetState(0, ctypes.byref(state)) != 0:
        print("no controller found")
        return
    print("press f8 to start, f9 to stop")
    while not pressed(0x77):
        time.sleep(0.01)
    print("recording")
    rows = []
    start = time.perf_counter()
    while not pressed(0x78):
        xinput.XInputGetState(0, ctypes.byref(state))
        rows.append([time.perf_counter() - start, state.buttons, state.lt, state.rt,
                     state.lx, state.ly, state.rx, state.ry])
        time.sleep(0.01)
    with open(path, "w") as file:
        json.dump(rows, file)
    print("saved", round(rows[-1][0], 1), "seconds")

def replay(pad):
    with open(path) as file:
        rows = json.load(file)
    start = time.perf_counter()
    for when, buttons, lt, rt, lx, ly, rx, ry in rows:
        time.sleep(max(0, start + when - time.perf_counter()))
        pad.report.wButtons = buttons
        pad.report.bLeftTrigger = lt
        pad.report.bRightTrigger = rt
        pad.report.sThumbLX = lx
        pad.report.sThumbLY = ly
        pad.report.sThumbRX = rx
        pad.report.sThumbRY = ry
        pad.update()
    pad.reset()
    pad.update()

if __name__ == "__main__":
    record()