"""Sprawdza rodzinę sum z LSWSCU (TT Games): suma słów uint32 z solą, zapisana za zakresem.

Dla każdego startu i końca liczy wymaganą solę: salt = (cel - suma_słów) mod 2^32.
Szuka wartości "ludzkich" (małych albo znanych z LSWSCU: 0, 6031769).
Jednorazowy skrypt analizy, tylko odczyt. Wynik: out/saltscan.txt.
"""
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SAVE = ROOT / "saves" / "steam-HP1Slot0"
OUT = ROOT / "out" / "saltscan.txt"
M = 1 << 32
KNOWN = {0, 6031769}


def word_sum(buf, order):
    """Suma słów uint32 (mod 2^32); końcowy niepełny fragment pomijany."""
    n = len(buf) // 4
    if n == 0:
        return 0
    dt = "<u4" if order == "little" else ">u4"
    w = np.frombuffer(buf[: n * 4], dtype=dt).astype(np.uint64)
    return int(w.sum() % M)


def main():
    file = SAVE.read_bytes()
    n = len(file)
    lines = []
    hits = []
    for order, fmt in (("little", "<I"), ("big", ">I")):
        target = struct.unpack(fmt, file[-4:])[0]
        for end_name, end in (("len-4", n - 4), ("len-8", n - 8)):
            for start in range(0, 0x400):
                s = word_sum(file[start:end], order)
                salt = (target - s) % M
                tag = ""
                if salt in KNOWN:
                    tag = " <- ZNANA SOL"
                elif salt < 0x10000:
                    tag = " <- mała sól"
                if tag:
                    hits.append(f"{order} start={start:#x} end={end_name} salt={salt} ({salt:#x}){tag}")
                lines.append(f"{order} start={start:#x} end={end_name} salt={salt:#010x}{tag}")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n\nKANDYDACI:\n" + "\n".join(hits) + "\n", encoding="utf-8")
    print(f"kandydaci: {len(hits)} z {len(lines)}")
    for h in hits[:50]:
        print(h)


if __name__ == "__main__":
    main()
