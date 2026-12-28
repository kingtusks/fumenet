import numpy as np
import pymem
import pymem.memory

def regions(pm):
    address = 0
    while address < 0x7fffffff0000:
        try:
            info = pymem.memory.virtual_query(pm.process_handle, address)
        except Exception:
            break
        base = info.BaseAddress or 0
        size = info.RegionSize
        if info.State == 0x1000 and info.Protect == 0x04:
            yield base, size
        address = base + size


def read(pm, base, size):
    try:
        return np.frombuffer(pm.read_bytes(base, size), dtype=np.int32)
    except Exception:
        return None


def first_scan(pm):
    found = []
    for base, size in regions(pm):
        data = read(pm, base, size)
        if data is None:
            continue
        spots = np.flatnonzero((data > 0) & (data <= 20000))
        if spots.size:
            found.append((base, size, spots, data[spots]))
    return found


def next_scan(pm, found, command):
    result = []
    for base, size, spots, old in found:
        data = read(pm, base, size)
        if data is None:
            continue
        new = data[spots]
        if command == "d":
            keep = new < old
        elif command == "i":
            keep = new > old
        else:
            keep = new == old
        keep = keep & (new >= 0) & (new <= 20000)
        if keep.any():
            result.append((base, size, spots[keep], new[keep]))
    return result


def first_30(found):
    items = []
    for base, size, spots, values in found:
        for spot, value in zip(spots, values):
            items.append((base + int(spot) * 4, int(value)))
            if len(items) == 30:
                return items
    return items


pm = pymem.Pymem("DarkSoulsII.exe")
print("scanning!")
found = first_scan(pm)
print("d = down, i = up, u = same, l = list, w <number> <value>, q = quit")

while True:
    count = sum(len(entry[2]) for entry in found)
    parts = input(f"[{count} left] > ").split()
    if not parts:
        continue
    command = parts[0]
    if command in ("d", "i", "u"):
        found = next_scan(pm, found, command)
    elif command == "l":
        for number, (address, value) in enumerate(first_30(found)):
            print(number, hex(address), value)
    elif command == "w":
        try:
            address = first_30(found)[int(parts[1])][0]
            pm.write_int(address, int(parts[2]))
        except Exception as error:
            print("write failed:", error)
    elif command == "q":
        break
