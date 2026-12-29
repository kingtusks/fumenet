# fumenet

A reinforcement learning bot that learns to fight bosses in Dark Souls II: Scholar of the First Sin. It sees the game through screen capture and plays through a virtual Xbox 360 controller. The network and PPO are written in PyTorch.

It was built for Fume Knight, but nothing in the code is specific to him. Any DS2 boss with a single health bar at the bottom of the screen should work. You need a recorded route to the boss and a separate model for each boss. See [Training on other bosses](#training-on-other-bosses) for what does and doesn't work yet.

Status: early. On Windows, screen reading, basic controls and lock-on work in game. Training, route replay and automatic retry have not been tested against the game yet. The Linux version has only been tested with fake devices.

## Files

```
fumenet/
├── vision/
│   ├── win/
│   │   ├── requirements.txt
│   │   └── src/
│   └── linux/
│       ├── requirements.txt
│       └── src/
└── memory/
    ├── win/
    └── linux/
```

`vision/` is the screen-capture version described in this README. `vision/win/src/` and `vision/linux/src/` each have the same five files.

`memory/` is a work-in-progress version that reads HP and other values straight from the game's memory instead of the screen. It isn't usable yet.

| File | What it does |
|---|---|
| `screen.py` | Captures the game and reads your health bar and the boss's |
| `controls.py` | Maps actions to virtual controller inputs |
| `route.py` | Records the run from the bonfire to the boss and replays it |
| `env.py` | Gymnasium environment: observations, rewards, resets |
| `train.py` | CNN and PPO training loop |

`train.py` is the same on both platforms. `env.py` differs only in how it creates the controller.

## Requirements

- Dark Souls II: SotFS, windowed at 1280x720
- Default in-game controller bindings
- An XInput (Xbox-style) controller, to record routes
- An NVIDIA GPU is optional but shortens the learning pauses

### Windows

- Windows Python, not WSL
- The game window in the top-left corner of the main monitor

```bash
py -m venv .fumenet_venv
source .fumenet_venv/Scripts/activate
pip install -r vision/win/requirements.txt
```

Installing `vgamepad` also installs the ViGEmBus driver. On Windows, `torch` from plain pip is the CPU-only build: for GPU training, install it first with the CUDA command from pytorch.org, then run the line above.

### Linux

- The game running through Proton
- An X11 session (`echo $XDG_SESSION_TYPE`). Screen capture generally fails on Wayland.
- Access to `/dev/uinput` and `/dev/input`

```bash
python -m venv .fumenet_venv
source .fumenet_venv/bin/activate
pip install -r vision/linux/requirements.txt
sudo usermod -aG input $USER
echo 'KERNEL=="uinput", GROUP="input", MODE="0660", OPTIONS+="static_node=uinput"' | sudo tee /etc/udev/rules.d/99-uinput.rules
sudo modprobe uinput
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Log out and back in afterwards. Being in the `input` group lets any of your programs read the keyboard, which is what makes the F8/F9 hotkeys work.

Set the capture position before the first run: put the game window where it will stay, run `python vision/linux/src/screen.py shot`, and set `region` in `vision/linux/src/screen.py` to where the game image starts in `shot.png`. If the game ignores the virtual controller, toggle Steam Input for DS2.

## Before running

- Back up your save (`%APPDATA%\DarkSoulsII` on Windows, or the game's Proton prefix on Linux).
- Select Estus as the active item.
- Use a Human Effigy or wear the Ring of Binding. Each death lowers your max HP until you do.
- Turn off sleep and screen timeout.

## Checking each part

All commands below are run from the repository root and use `vision/win/src/`. On Linux, use `vision/linux/src/` instead.

```bash
python vision/win/src/screen.py     # prints your HP and the boss's HP; Ctrl+C to stop
python vision/win/src/controls.py   # click into the game within 5 seconds
```

During a boss fight, `screen.py` should print a boss HP near 1.000 that drops when you hit him.

## Recording a route

1. Plug in the controller and respawn at the bonfire. Do not move the camera.
2. Run `python vision/win/src/route.py`, click into the game and press F8.
3. Run to the fog, go through, and approach the boss until his health bar appears.
4. Stop moving and press F9. This writes `route.json` in the same folder as `route.py`.
5. Unplug the controller.

The replay can't react to anything, so keep the route simple: wide turns, away from ledges and walls. Clear enemies on the way until they stop respawning.

Without a `route.json`, training still runs. It asks you to walk into each fight yourself.

## Training

Stand at the bonfire, then:

```bash
python vision/win/src/train.py
```

Click into the game within 5 seconds. Do not use the PC while it runs.

- Progress is saved to `fume_model.pt` in the folder you run it from, every 512 steps, and the next run resumes from it. Always start it from the same folder.
- `Ctrl+C` stops training. Steps since the last save are lost.
- After each death it waits for you to respawn, replays the route and fights again.
- Training stops if the boss dies, or after 5 failed attempts to reach him.

## Training on other bosses

For each boss:

1. **Record a new route.** Rename the old `route.json` first if you want to keep it. Routes and models are ignored by `.gitignore`, so they stay local.
2. **Use a separate model.** Change `save_path` in `train.py` (for example to `alonne_model.pt`). Otherwise it loads and keeps training the previous boss's model.
3. **Check the health bars** with `screen.py` in that arena, since the background behind the bar varies.
4. **Remove anything that heals the boss**, such as Fume Knight's Ashen Idols.

What it can't handle yet:

- **More than one boss bar**, such as the Ruin Sentinels or the Twin Dragonriders. Only one bar is read.
- **Large bosses with several lock-on points.** The camera may settle on an unhelpful part.
- **Arenas or intros that break the route**: ladders, drops, long cutscenes, or a boss that wanders off-screen.
- **Bosses that leave nothing to bring back.** After a win, you need a Bonfire Ascetic or a restored save to fight again.

A model trained on one boss won't transfer well to another, since the attacks differ. Expect to train each boss mostly from scratch.

## How it works

- **Observation:** the last 4 frames, grayscale, 84x84.
- **Actions (11):** wait, move in 4 directions, roll in 4 directions, light attack, heal.
- **Reward:** 50 times the fraction of boss HP removed, plus 5 times the change in your HP. Death is -5 and a win is +10.
- **Win:** the boss bar disappears while you are alive and his last reading was under 15%.
- **Death:** your bar reads empty three times in a row.

## Known limitations

- No heavy attack. Adding an action changes the network's output size, so it needs a new model.
- Lock-on happens once at the start of a fight and isn't restored if it drops.
- The route is a blind replay and cannot react to enemies or drift.
- The game keeps running while the model updates.
- Health bar positions are hard-coded for 1280x720.
- Weapon durability is not monitored. Check it every few dozen fights.
- High NG+ cycles are much harder: your hits do little and his do a lot. Training on an earlier cycle first may help.

## Credits

- [DS2S META](https://github.com/Nordgaren/DS2S-META) by Nordgaren (MIT License). The `memory/` version uses its byte signature for the game's base pointer and its player struct offsets, including HP at `+0x168` and max HP at `+0x170`.
