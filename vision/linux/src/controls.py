import time
from evdev import AbsInfo, UInput, ecodes as e

sticks = [e.ABS_X, e.ABS_Y, e.ABS_RX, e.ABS_RY]
triggers = [e.ABS_Z, e.ABS_RZ]
hats = [e.ABS_HAT0X, e.ABS_HAT0Y]
keys = [e.BTN_A, e.BTN_B, e.BTN_X, e.BTN_Y, e.BTN_TL, e.BTN_TR, e.BTN_SELECT,
        e.BTN_START, e.BTN_MODE, e.BTN_THUMBL, e.BTN_THUMBR]

buttons = {
    "roll": e.BTN_B,
    "light": e.BTN_TR,
    "heal": e.BTN_X,
    "lock": e.BTN_THUMBR,
    "use": e.BTN_A,
}

actions = [
    (0, 0, None),
    (0, 1, None),
    (0, -1, None),
    (-1, 0, None),
    (1, 0, None),
    (0, 1, "roll"),
    (0, -1, "roll"),
    (-1, 0, "roll"),
    (1, 0, "roll"),
    (0, 0, "light"),
    (0, 0, "heal"),
]

class virtual_pad:
    def __init__(self):
        axes = [(code, AbsInfo(0, -32768, 32767, 16, 128, 0)) for code in sticks]
        axes += [(code, AbsInfo(0, 0, 255, 0, 0, 0)) for code in triggers]
        axes += [(code, AbsInfo(0, -1, 1, 0, 0, 0)) for code in hats]
        self.ui = UInput({e.EV_KEY: keys, e.EV_ABS: axes}, name="Microsoft X-Box 360 pad",
                         vendor=0x045e, product=0x028e, version=0x110, bustype=e.BUS_USB)
        self.reset()

    def reset(self):
        self.state = {(e.EV_KEY, code): 0 for code in keys}
        self.state.update({(e.EV_ABS, code): 0 for code in sticks + triggers + hats})

    def set(self, kind, code, value):
        self.state[(kind, code)] = value

    def stick(self, x, y):
        self.set(e.EV_ABS, e.ABS_X, int(x * 32767))
        self.set(e.EV_ABS, e.ABS_Y, int(-y * 32767))

    def update(self):
        for (kind, code), value in self.state.items():
            self.ui.write(kind, code, value)
        self.ui.syn()

def act(pad, x, y, button):
    pad.reset()
    pad.stick(x, y)
    if button:
        pad.set(e.EV_KEY, buttons[button], 1)
    pad.update()
    time.sleep(0.1)
    if button:
        pad.set(e.EV_KEY, buttons[button], 0)
        pad.update()

if __name__ == "__main__":
    pad = virtual_pad()
    time.sleep(5)
    for x, y, button in actions:
        print(x, y, button)
        act(pad, x, y, button)
        time.sleep(1.5)
    pad.reset()
    pad.update()
