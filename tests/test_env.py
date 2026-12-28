import time
import cv2
import gymnasium as gym
import mss
import numpy as np
import vgamepad as vg
from controls import act, actions
from screen import boss_hp, grab, hp

class FumeEnv(gym.Env):
    def __init__(self):
        self.action_space = gym.spaces.Discrete(len(actions))
        self.observation_space = gym.spaces.Box(0, 255, (84, 84, 1), np.uint8)
        self.screen = mss.mss()
        self.pad = vg.VX360Gamepad()
        self.fought = False

    def look(self):
        frame = grab(self.screen)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        small = cv2.resize(gray, (84, 84), interpolation=cv2.INTER_AREA)
        return small[:, :, None], hp(frame), boss_hp(frame)

    def release(self):
        self.pad.reset()
        self.pad.update()

    def wait_until(self, check):
        while True:
            obs, mine, boss = self.look()
            if check(mine, boss):
                return obs, mine, boss
            time.sleep(0.5)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.release()
        if self.fought:
            print("waiting for the boss bar to go away")
            self.wait_until(lambda mine, boss: boss < 0.05)
        print("walk into the fight")
        self.wait_until(lambda mine, boss: mine > 0 and boss > 0.9)
        time.sleep(1)
        act(self.pad, 0, 0, "lock")
        obs, self.mine, self.boss = self.look()
        self.fought = True
        self.dead_count = 0
        self.win_count = 0
        return obs, {}

    def step(self, action):
        act(self.pad, *actions[int(action)])
        obs, mine, boss = self.look()
        self.dead_count = self.dead_count + 1 if mine == 0 else 0
        self.win_count = self.win_count + 1 if boss == 0 and mine > 0 else 0
        dead = self.dead_count >= 3
        won = self.win_count >= 3
        reward = 0.0
        if mine > 0 and boss > 0:
            reward = (self.boss - boss) * 10 + (mine - self.mine) * 5
            self.mine, self.boss = mine, boss
        if dead:
            reward -= 5
        if won:
            reward += 10
        if dead or won:
            self.release()
        return obs, float(reward), dead or won, False, {}

if __name__ == "__main__":
    env = FumeEnv()
    env.reset()
    done = False
    total = 0.0
    while not done:
        obs, reward, done, cut, info = env.step(env.action_space.sample())
        total += reward
        if reward:
            print(f"reward {reward:.2f} total {total:.2f}")
    env.close()