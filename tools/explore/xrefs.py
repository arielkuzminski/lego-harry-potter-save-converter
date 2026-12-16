"""T1b: odwołania do napisów zapisu w harry1.exe (tylko odczyt).

Dezasembluje sekcję .text (capstone, x64) i szuka operandów RIP-relative wskazujących
na napisy: HP1Slot%d, HP1Slot, HP1BuilderSlot%d, LHP1MetaData.
Wynik: out/xrefs.txt (adres instrukcji, cel, sąsiednie instrukcje).
Wymaga: ext/venv (capstone). Uruchamiać: ext/venv/Scripts/python.exe tools/explore/xrefs.py
"""
import struct
from pathlib import Path

import capstone

GAME = Path("H:/SteamLibrary/steamapps/common/LHPCR/Years 1-4/harry1.exe")
OUT = Path(__file__).resolve().parents[2] / "out" / "xrefs.txt"
TARGETS = {
    "HP1Slot%d": b"HP1Slot%d\x00",
    "HP1Slot": b"HP1Slot\x00",
    "HP1BuilderSlot%d": b"HP1BuilderSlot%d\x00",
    "LHP1MetaData": b"LHP1MetaData\x00",
}


def sections(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, pe + 6)[0]
    opt_size = struct.unpack_from("<H", data, pe + 20)[0]
    opt = pe + 24
    image_base = struct.unpack_from("<Q", data, opt + 24)[0]
    secs = []
    for i in range(nsec):
        off = opt + opt_size + i * 40
        name = data[off:off + 8].rstrip(b"\x00").decode(errors="replace")
        vsize, va, rawsize, rawptr = struct.unpack_from("<IIII", data, off + 8)
        secs.append((name, va, max(vsize, rawsize), rawptr, rawsize))
    return image_base, secs


def rva_to_off(secs, rva):
    for name, va, size, rawptr, rawsize in secs:
        if va <= rva < va + size and rva - va < rawsize:
            return rawptr + (rva - va)
    return None


def main():
    data = GAME.read_bytes()
    image_base, secs = sections(data)
    lines = [f"imagebase={image_base:#x}"]
    # adresy napisów (VA)
    targets = {}
    for label, pat in TARGETS.items():
        off = data.find(pat)
        rva = None
        for name, va, size, rawptr, rawsize in secs:
            if rawptr <= off < rawptr + rawsize:
                rva = va + (off - rawptr)
        targets[image_base + rva] = label
        lines.append(f"napis {label!r}: plik {off:#x} VA {image_base + rva:#x}")

    text = next(s for s in secs if s[0] == ".text")
    _, tva, tsize, traw, trawsize = text
    code = data[traw:traw + trawsize]
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    hits = 0
    base = image_base + tva
    # liniowe skanowanie z ponowną synchronizacją po niepoprawnym bajcie
    pos = 0
    while pos < len(code):
        advanced = False
        for ins in md.disasm(code[pos:pos + 0x4000], base + pos):
            advanced = True
            pos = ins.address - base + ins.size
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP:
                    tgt = ins.address + ins.size + op.mem.disp
                    if tgt in targets:
                        hits += 1
                        lines.append(f"{ins.address:#x}: {ins.mnemonic} {ins.op_str}  -> {targets[tgt]} ({tgt:#x})")
            if pos >= len(code):
                break
        if not advanced or pos < len(code) and not list(md.disasm(code[pos:pos + 16], base + pos, 1)):
            pos += 1
    lines.append(f"razem odwołań: {hits}")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
