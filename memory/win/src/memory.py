import re
import time
import pymem
import pymem.pattern
import pymem.process

signature = "48 8B 05 ? ? ? ? 48 8B 58 38 48 85 DB 74 ? F6"

def to_pattern(text):
    parts = []
    for part in text.split():
        parts.append(b"[\x00-\xff]" if part == "?" else re.escape(bytes([int(part, 16)])))
    return b"".join(parts)

class game_memory:
    def __init__(self):
        self.pm = pymem.Pymem("DarkSoulsII.exe")
        module = pymem.process.module_from_name(self.pm.process_handle, "DarkSoulsII.exe")
        match = pymem.pattern.pattern_scan_module(self.pm.process_handle, module, to_pattern(signature))
        if not match:
            raise RuntimeError("signature not found, the game version may differ")
        self.static = match + 7 + self.pm.read_int(match + 3)

    def player(self):
        base = self.pm.read_longlong(self.static)
        return self.pm.read_longlong(base + 0xD0)

    def hp(self):
        player = self.player()
        return self.pm.read_int(player + 0x168), self.pm.read_int(player + 0x170)

if __name__ == "__main__":
    game = game_memory()
    print("static pointer at", hex(game.static))
    while True:
        try:
            print("player at", hex(game.player()), "hp", *game.hp())
        except Exception as error:
            print("not readable right now:", error)
        time.sleep(0.5)
