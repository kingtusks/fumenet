import os
from collections import deque
import numpy as np
import torch
from torch import nn
from torch.distributions import Categorical
from env import FumeEnv

steps = 512
batch = 64
epochs = 4
gamma = 0.99
lam = 0.95
clip = 0.2
save_path = "fume_model.pt"
device = "cuda" if torch.cuda.is_available() else "cpu"

def layer(module, gain=2 ** 0.5):
    nn.init.orthogonal_(module.weight, gain)
    nn.init.zeros_(module.bias)
    return module

class fume_net(nn.Module):
    def __init__(self, action_count):
        super().__init__()
        self.body = nn.Sequential(
            layer(nn.Conv2d(4, 32, 8, stride=4)), nn.ReLU(),
            layer(nn.Conv2d(32, 64, 4, stride=2)), nn.ReLU(),
            layer(nn.Conv2d(64, 64, 3)), nn.ReLU(),
            nn.Flatten(),
            layer(nn.Linear(64 * 7 * 7, 512)), nn.ReLU(),
        )
        self.policy = layer(nn.Linear(512, action_count), 0.01)
        self.value = layer(nn.Linear(512, 1), 1)

    def forward(self, frames):
        x = self.body(frames.float() / 255)
        return self.policy(x), self.value(x).squeeze(-1)

def new_stack(obs):
    return deque([obs[:, :, 0]] * 4, maxlen=4)

def to_tensor(stack):
    return torch.from_numpy(np.stack(stack)).to(device)

def advantages_for(rewards, values, dones, last_value):
    result = torch.zeros_like(rewards)
    running = 0.0
    next_value = last_value
    for t in reversed(range(len(rewards))):
        alive = 1.0 - dones[t]
        delta = rewards[t] + gamma * next_value * alive - values[t]
        running = delta + gamma * lam * alive * running
        result[t] = running
        next_value = values[t]
    return result

def update(net, optimizer, frames, actions, old_logs, advantages, returns):
    for _ in range(epochs):
        for picks in torch.randperm(steps).split(batch):
            logits, values = net(frames[picks])
            dist = Categorical(logits=logits)
            ratio = torch.exp(dist.log_prob(actions[picks]) - old_logs[picks])
            adv = advantages[picks]
            adv = (adv - adv.mean()) / (adv.std() + 1e-8)
            policy_loss = -torch.min(ratio * adv, ratio.clamp(1 - clip, 1 + clip) * adv).mean()
            value_loss = (values - returns[picks]).pow(2).mean()
            loss = policy_loss + 0.5 * value_loss - 0.01 * dist.entropy().mean()
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 0.5)
            optimizer.step()

def main():
    env = FumeEnv()
    net = fume_net(env.action_space.n).to(device)
    optimizer = torch.optim.Adam(net.parameters(), lr=2.5e-4, eps=1e-5)
    total_steps = 0
    fights = 0
    if os.path.exists(save_path):
        saved = torch.load(save_path, map_location=device)
        net.load_state_dict(saved["net"])
        optimizer.load_state_dict(saved["optimizer"])
        total_steps = saved["total_steps"]
        fights = saved["fights"]
    print("using", device, "starting at step", total_steps)

    frames = torch.zeros((steps, 4, 84, 84), dtype=torch.uint8, device=device)
    actions = torch.zeros(steps, dtype=torch.long, device=device)
    old_logs = torch.zeros(steps, device=device)
    values = torch.zeros(steps, device=device)
    rewards = torch.zeros(steps, device=device)
    dones = torch.zeros(steps, device=device)

    obs, _ = env.reset()
    stack = new_stack(obs)
    fight_reward = 0.0

    while True:
        for t in range(steps):
            frames[t] = to_tensor(stack)
            with torch.no_grad():
                logits, value = net(frames[t:t + 1])
            dist = Categorical(logits=logits)
            action = dist.sample()
            actions[t] = action[0]
            old_logs[t] = dist.log_prob(action)[0]
            values[t] = value[0]

            obs, reward, done, _, _ = env.step(action.item())
            rewards[t] = reward
            dones[t] = float(done)
            fight_reward += reward
            stack.append(obs[:, :, 0])

            if done:
                fights += 1
                print(f"fight {fights}: reward {fight_reward:.2f}, boss hp left {env.boss:.3f}")
                fight_reward = 0.0
                obs, _ = env.reset()
                stack = new_stack(obs)

        env.release()
        with torch.no_grad():
            last_value = net(to_tensor(stack)[None])[1][0]
        advantages = advantages_for(rewards, values, dones, last_value)
        update(net, optimizer, frames, actions, old_logs, advantages, advantages + values)

        total_steps += steps
        torch.save({
            "net": net.state_dict(),
            "optimizer": optimizer.state_dict(),
            "total_steps": total_steps,
            "fights": fights,
        }, save_path)
        print("saved at step", total_steps)

        obs, mine, boss = env.look()
        if mine > 0 and boss > 0:
            env.mine, env.boss = mine, boss
        stack = new_stack(obs)

if __name__ == "__main__":
    main()
