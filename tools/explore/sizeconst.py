"""Szuka w kodzie harry1.exe stałych związanych z rozmiarem zapisu (tylko odczyt).
Stałe: 0x5F028 (payload end-4), 0x5F048 (plik end-4), 0x5F04C (plik), 0x5F024, 0x5F02C, 0x5F044.
Wynik: out/sizeconst.txt (adres instrukcji, mnemonik, operandy)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import capstone
from writepath import GAME, sections

CONSTS = {0x5F028, 0x5F048, 0x5F04C, 0x5F024, 0x5F02C, 0x5F044, 0x5F020, 0x5F040}
OUT = Path(__file__).resolve().parents[2] / "out" / "sizeconst.txt"

def main():
    d = GAME.read_bytes()
    image_base, secs, opt, imp_rva = sections(d)
    text = next(s for s in secs if s[0] == ".text")
    _, tva, _, traw, trawsize = text
    code = d[traw:traw + trawsize]
    base = image_base + tva
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    lines = []
    pos = 0
    while pos < len(code):
        advanced = False
        for ins in md.disasm(code[pos:pos + 0x4000], base + pos):
            advanced = True
            pos = ins.address - base + ins.size
            hit = False
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_IMM and (op.imm & 0xFFFFFFFF) in CONSTS:
                    hit = True
                if op.type == capstone.x86.X86_OP_MEM and (op.mem.disp & 0xFFFFFFFF) in CONSTS:
                    hit = True
            if hit:
                lines.append(f"{ins.address:#x}: {ins.mnemonic} {ins.op_str}")
            if pos >= len(code):
                break
        if not advanced or (pos < len(code) and not list(md.disasm(code[pos:pos + 16], base + pos, 1))):
            pos += 1
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(f"trafień: {len(lines)}\n" + "\n".join(lines) + "\n", encoding="utf-8")
    print(f"trafień: {len(lines)}")
    print("\n".join(lines[:60]))

if __name__ == "__main__":
    main()
