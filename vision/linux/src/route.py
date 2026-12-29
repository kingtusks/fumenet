import json
import os
import select
import time
from evdev import InputDevice, ecodes as e, list_devices
from controls import hats, keys, sticks, triggers

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "route.json")

def find_devices():
    pads = []
    keyboards = []
    for name in list_devices():
        device = InputDevice(name)
        if device.phys == "py-evdev-uinput":
            continue
        caps = device.capabilities()
        if e.BTN_A in caps.get(e.EV_KEY, []) and e.EV_ABS in caps:
            pads.append(device)
        elif e.KEY_F8 in caps.get(e.EV_KEY, []):
            keyboards.append(device)
    return pads, keyboards

def scale(device, code, value):
    if code in hats:
        return value
    info = device.absinfo(code)
    fraction = (value - info.min) / (info.max - info.min)
    if code in triggers:
        return round(fraction * 255)
    return round(fraction * 65535 - 32768)

def convert(device, event):
    if event.type == e.EV_KEY and event.code in keys:
        return [e.EV_KEY, event.code, 1 if event.value else 0]
    if event.type == e.EV_ABS and event.code in sticks + triggers + hats:
        return [e.EV_ABS, event.code, scale(device, event.code, event.value)]
    return None

def snapshot(device):
    rows = []
    held = device.active_keys()
    for code in keys:
        rows.append([0.0, e.EV_KEY, code, 1 if code in held else 0])
    present = [code for code, info in device.capabilities()[e.EV_ABS]]
    for code in sticks + triggers + hats:
        if code in present:
            rows.append([0.0, e.EV_ABS, code, scale(device, code, device.absinfo(code).value)])
    return rows

def record():
    pads, keyboards = find_devices()
    if not pads:
        print("no controller found")
        return
    if not keyboards:
        print("no keyboard found, check that you are in the input group")
        return
    pad = pads[0]
    print("using", pad.name)
    print("press f8 to start, f9 to stop")
    devices = {device.fd: device for device in keyboards + [pad]}
    recording = False
    rows = []
    start = 0.0
    while True:
        ready, _, _ = select.select(list(devices), [], [])
        for fd in ready:
            device = devices[fd]
            for event in device.read():
                if device is not pad:
                    if event.type != e.EV_KEY or event.value != 1:
                        continue
                    if event.code == e.KEY_F8 and not recording:
                        recording = True
                        start = time.perf_counter()
                        rows = snapshot(pad)
                        print("recording")
                    elif event.code == e.KEY_F9 and recording:
                        with open(path, "w") as file:
                            json.dump(rows, file)
                        print("saved", round(rows[-1][0], 1), "seconds")
                        return
                elif recording:
                    row = convert(pad, event)
                    if row:
                        rows.append([time.perf_counter() - start] + row)

def replay(pad):
    with open(path) as file:
        rows = json.load(file)
    start = time.perf_counter()
    for when, kind, code, value in rows:
        time.sleep(max(0, start + when - time.perf_counter()))
        pad.set(kind, code, value)
        pad.update()
    pad.reset()
    pad.update()

if __name__ == "__main__":
    record()
