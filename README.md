# fumenet

A reinforcement learning bot that learns to fight Fume Knight in Dark Souls II: Scholar of the First Sin. It sees the game through screen capture and plays through a virtual Xbox 360 controller. The network and PPO are written in PyTorch.

Status: early. Screen reading, basic controls and lock-on work in game. Training, route replay and automatic retry have not been tested against the game yet.

## Files

All code lives in `net/`.

| File | What it does |
|---|---|
| `screen.py` | Captures the game and reads both health bars |
| `controls.py` | Maps actions to controller inputs |
| `route.py` | Records the walk from the bonfire to the boss and replays it |
| `env.py` | Gymnasium environment: observations, rewards, resets |
| `train.py` | CNN and PPO training loop |

## Requirements

- Windows, with Windows Python (not WSL)
- Dark Souls II: SotFS, windowed at 1280x720, in the top-left corner of the main monitor
- Default in-game controller bindings
- An XInput controller, to record the route
- An NVIDIA GPU is optional but shortens the learning pauses

## Setup

From the project root in Git Bash:

```bash
py -m venv .fumenet_venv
source .fumenet_venv/Scripts/activate
pip install mss opencv-python numpy vgamepad gymnasium torch
```

Installing `vgamepad` also installs the ViGEmBus driver.

## Before running

- Back up `%APPDATA%\DarkSoulsII`.
- Select Estus as the active item.
- Turn off Windows sleep and screen timeout.

## Checking each part

```bash
python net/screen.py     # prints your HP and boss HP; Ctrl+C to stop
python net/controls.py   # click into the game within 5 seconds
```

## Recording the route

1. Plug in the controller and respawn at the bonfire. Do not move the camera.
2. Run `python net/route.py`, click into the game and press F8.
3. Run to the fog, go through and approach the boss until his health bar appears.
4. Stop moving and press F9. This writes `net/route.json`.
5. Unplug the controller.

## Training

Stand at the respawn point, then:

```bash
python net/train.py
```

Click into the game within 5 seconds. Do not use the PC while it runs.

- Progress is saved to `fume_model.pt` every 512 steps, and the next run resumes from it.
- `Ctrl+C` stops training. Steps since the last save are lost.
- Training stops if the boss dies, or after 5 failed attempts to reach him.

## How it works

- **Observation:** the last 4 frames, grayscale, 84x84.
- **Actions (11):** wait, move in 4 directions, roll in 4 directions, light attack, heal.
- **Reward:** 50 times the fraction of boss HP removed, plus 5 times the change in your HP. Death is -5 and a win is +10.

## Known limitations

- No heavy attack. Adding an action changes the network's output size, so it needs a new model.
- The route is a blind replay and cannot react to enemies or drift.
- The game keeps running while the model updates.
- Health bar positions are hard-coded for 1280x720.
- Weapon durability is not monitored.