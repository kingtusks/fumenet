import time
import vgamepad as vg

buttons = {
    "roll": vg.XUSB_BUTTON.XUSB_GAMEPAD_B,
    "light": vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER,
    "heal": vg.XUSB_BUTTON.XUSB_GAMEPAD_X,
    "lock": vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_THUMB,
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

def act(pad, x, y, button):
    pad.reset()
    pad.left_joystick_float(x_value_float=x, y_value_float=y)
    if button:
        pad.press_button(button=buttons[button])
    pad.update()
    time.sleep(0.2)
    if button:
        pad.release_button(button=buttons[button])
        pad.update()

if __name__ == "__main__":
    pad = vg.VX360Gamepad()
    time.sleep(5)
    for x, y, button in actions:
        print(x, y, button)
        act(pad, x, y, button)
        time.sleep(1.5)
    act(pad, 0, 0, "lock")
    pad.reset()
    pad.update()