"""Szuka w harry1.exe pętli sumujących 32-bitowe słowa (add r32, [mem]; add reg,4; cmp/jcc wstecz).
Tylko odczyt. Wynik: out/sumloops.txt (adres pętli, rozmiar, liczba takich pętli w funkcji)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import capstone
from writepath import GAME, OUT, sections

def main():
    d = GAME.read_bytes()
    image_base, secs, opt, imp_rva = sections(d)
    text = next(s for s in secs if s[0] == ".text")
    _, tva, tsize, traw, trawsize = text
    code = d[traw:traw + trawsize]
    base = image_base + tva
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    insns = []
    pos = 0
    while pos < len(code):
        advanced = False
        for ins in md.disasm(code[pos:pos + 0x4000], base + pos):
            advanced = True
            pos = ins.address - base + ins.size
            insns.append(ins)
            if pos >= len(code):
                break
        if not advanced or (pos < len(code) and not list(md.disasm(code[pos:pos + 16], base + pos, 1))):
            pos += 1
    res = []
    for i, ins in enumerate(insns):
        if ins.mnemonic != "add" or len(ins.operands) != 2:
            continue
        a, b = ins.operands
        if not (a.type == capstone.x86.X86_OP_REG and b.type == capstone.x86.X86_OP_MEM and b.size == 4):
            continue
        win = insns[i:i + 14]
        has_step = any(w.mnemonic == "add" and len(w.operands) == 2 and w.operands[1].type == capstone.x86.X86_OP_IMM
                       and w.operands[1].imm in (4, 8) for w in win)
        has_back = any(w.mnemonic.startswith("j") and w.operands and w.operands[0].type == capstone.x86.X86_OP_IMM
                       and ins.address - 0x80 <= w.operands[0].imm <= w.address for w in win)
        if has_step and has_back:
            res.append(ins)
    lines = [f"pętli sumujących (add r32,[mem] z krokiem i skokiem wstecz): {len(res)}"]
    for r in res:
        lines.append(f"{r.address:#x}: {r.mnemonic} {r.op_str}")
    OUT.parent.mkdir(exist_ok=True)
    (OUT.parent / "sumloops.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[0])

if __name__ == "__main__":
    main()
