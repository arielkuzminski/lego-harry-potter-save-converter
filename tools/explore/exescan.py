"""T1: analiza statyczna harry1.exe (tylko odczyt).

Raportuje sekcje PE (rozmiar, entropię) i szuka:
- stałej soli 0x005C0B59 (6031769, LE i BE),
- napisów HP1Slot0, LHP1MetaData, SaveGameData,
- tablicy CRC32 (00000000 77073096 2C61DCD5... LE),
- słów 0x22791D90 (wartość sumy z zapisu).
Wynik: out/exescan.txt. Plik gry jest tylko czytany.
"""
import math
import struct
from pathlib import Path

GAME = Path("H:/SteamLibrary/steamapps/common/LHPCR/Years 1-4/harry1.exe")
OUT = Path(__file__).resolve().parents[2] / "out" / "exescan.txt"


def entropy(b):
    if not b:
        return 0.0
    counts = [0] * 256
    for x in b:
        counts[x] += 1
    n = len(b)
    return -sum(c / n * math.log2(c / n) for c in counts if c)


def find_all(data, pat):
    out, i = [], data.find(pat)
    while i != -1 and len(out) < 50:
        out.append(i)
        i = data.find(pat, i + 1)
    return out


def main():
    data = GAME.read_bytes()
    lines = [f"plik {GAME} {len(data)} B"]
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    magic = data[pe:pe + 4]
    machine, nsec, _, _, _, opt_size, _ = struct.unpack_from("<HHIIIHH", data, pe + 4)
    lines.append(f"PE magic={magic!r} machine={machine:#x} sekcje={nsec}")
    opt = pe + 24
    lines.append(f"optional magic={struct.unpack_from('<H', data, opt)[0]:#x} "
                 f"entry={struct.unpack_from('<I', data, opt + 16)[0]:#x}")
    sec = opt + opt_size
    for i in range(nsec):
        name, vsize, va, rawsize, rawptr = struct.unpack_from("<8sIIII", data, sec + i * 40)
        chars = struct.unpack_from("<I", data, sec + i * 40 + 36)[0]
        raw = data[rawptr:rawptr + rawsize]
        sname = name.rstrip(b"\x00").decode(errors="replace")
        lines.append(f"sekcja {sname:8s} vsize={vsize:#010x} "
                     f"raw={rawsize:#010x} entropia={entropy(raw):.3f} flags={chars:#x}")

    patterns = {
        "sol LE 0x005C0B59": struct.pack("<I", 0x005C0B59),
        "sol BE 0x005C0B59": struct.pack(">I", 0x005C0B59),
        "suma LE 0x22791D90": struct.pack("<I", 0x22791D90),
        "napis HP1Slot0": b"HP1Slot0",
        "napis LHP1MetaData": b"LHP1MetaData",
        "napis SaveGameData": b"SaveGameData",
        "tablica CRC32 (poczatek)": struct.pack("<II", 0x00000000, 0x77073096),
        "wielomian 0xEDB88320": struct.pack("<I", 0xEDB88320),
    }
    for name, pat in patterns.items():
        hits = find_all(data, pat)
        hx = ", ".join(f"{h:#x}" for h in hits[:20])
        lines.append(f"{name}: {len(hits)} trafień, offsety (pierwsze 20): {hx or 'brak'}")

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
