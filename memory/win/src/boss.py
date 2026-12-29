import sys
import numpy as np
import pymem.memory
import pymem.process
from memory import game_memory

hp_offset = 0x168
max_offset = 0x170
search_size = 0x3000

def regions(pm):
    address = 0
    while address < 0x7fffffff0000:
        try:
            info = pymem.memory.virtual_query(pm.process_handle, address)
        except Exception:
            break
        base = info.BaseAddress or 0
        if info.State == 0x1000 and info.Protect == 0x04:
            yield base, info.RegionSize
        address = base + info.RegionSize

def characters(pm, low, high):
    found = []
    for base, size in regions(pm):
        try:
            data = pm.read_bytes(base, size)
        except Exception:
            continue
        words = np.frombuffer(data[: len(data) // 8 * 8], dtype=np.int64)
        ints = words.view(np.int32)
        start = hp_offset // 8
        spots = np.arange(start, len(words) - 1)
        tables = words[spots - start]
        hp = ints[spots * 2]
        top = ints[spots * 2 + 2]
        keep = (tables >= low) & (tables < high) & (hp >= 0) & (hp <= top) & (top >= 100) & (top <= 1000000)
        for spot in spots[keep]:
            found.append((base + (int(spot) - start) * 8, int(ints[spot * 2]), int(ints[spot * 2 + 2]), int(words[spot - start])))
    return found

def words_at(pm, address, size):
    try:
        return np.frombuffer(pm.read_bytes(address, size), dtype=np.int64)
    except Exception:
        return None

def pointers_to(pm, player, target):
    paths = []
    first = words_at(pm, player, search_size)
    if first is None:
        return paths
    for spot in np.flatnonzero(first == target):
        paths.append([int(spot) * 8])
    for spot, value in enumerate(first):
        if value < 0x10000 or value == target:
            continue
        second = words_at(pm, int(value), 0x1000)
        if second is None:
            continue
        for inner in np.flatnonzero(second == target):
            paths.append([spot * 8, int(inner) * 8])
    return paths

def main():
    game = game_memory()
    pm = game.pm
    module = pymem.process.module_from_name(pm.process_handle, "DarkSoulsII.exe")
    low = module.lpBaseOfDll
    high = low + module.SizeOfImage
    player = game.player()
    print("player at", hex(player), "hp", *game.hp())
    print("scanning, this can take a minute...")
    found = [entry for entry in characters(pm, low, high) if entry[0] != player]
    found.sort(key=lambda entry: -entry[2])
    print(len(found), "characters found, largest max hp first:")
    for number, (base, hp, top, table) in enumerate(found[:20]):
        print(f"{number:2}  {hex(base)}  hp {hp} / {top}  ({hp / top:.3f})  type {hex(table - low)}")
    if not found:
        return
    choice = input("number of the boss (enter for 0): ").strip()
    base = found[int(choice) if choice else 0][0]
    paths = pointers_to(pm, player, base)
    if not paths:
        print("nothing in the player struct points to it")
    for path in paths:
        print("player + " + " -> + ".join(hex(step) for step in path))

if __name__ == "__main__":
    main()