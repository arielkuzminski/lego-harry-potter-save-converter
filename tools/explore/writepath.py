"""T1c: ścieżka zapisu w harry1.exe (tylko odczyt).

1. Czyta tabelę importów (IAT) i znajduje wywołania WriteFile/CreateFileW/CloseHandle.
2. Dla każdego wywołania ustala początek funkcji (heurystyka: padding int3 przed funkcją).
3. Buduje graf wywołań (call rel32) i pyta: które funkcje z wywołaniem zapisu są osiągalne
   z funkcji odwołujących się do HP1Slot (do głębokości DEPTH, w obu kierunkach).
Wynik: out/writepath.txt.
"""
import struct
from collections import defaultdict, deque
from pathlib import Path

import capstone

GAME = Path("H:/SteamLibrary/steamapps/common/LHPCR/Years 1-4/harry1.exe")
OUT = Path(__file__).resolve().parents[2] / "out" / "writepath.txt"
WANT = {"WriteFile", "CreateFileW", "CreateFileA", "CloseHandle", "SetFilePointer", "SetFilePointerEx",
        "ReadFile", "GetFileSize", "DeleteFileW", "MoveFileExW", "CreateFile2"}
HP1_REF_FUNCS = [0x1404DAC8B, 0x1404DC890, 0x140537D3D, 0x1404E2B03]  # wejścia z xrefs.txt (początki)
DEPTH = 3


def sections(d):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    opt_size = struct.unpack_from("<H", d, pe + 20)[0]
    opt = pe + 24
    image_base = struct.unpack_from("<Q", d, opt + 24)[0]
    secs = []
    for i in range(nsec):
        off = opt + opt_size + i * 40
        name = d[off:off + 8].rstrip(b"\x00").decode(errors="replace")
        vsize, va, rawsize, rawptr = struct.unpack_from("<IIII", d, off + 8)
        secs.append((name, va, max(vsize, rawsize), rawptr, rawsize))
    imp_rva = struct.unpack_from("<I", d, opt + 112 + 8)[0]  # PE32+: katalogi danych od 112, wpis 1 = import
    return image_base, secs, opt, imp_rva


def rva_off(secs, rva):
    for name, va, size, rawptr, rawsize in secs:
        if va <= rva < va + size:
            return rawptr + (rva - va)
    return None


def read_cstr(d, off):
    end = d.index(b"\x00", off)
    return d[off:end].decode(errors="replace")


def import_map(d, secs, imp_rva, image_base):
    """Zwraca {VA komórki IAT: nazwa funkcji}."""
    res = {}
    off = rva_off(secs, imp_rva)
    while True:
        oft, _, _, name_rva, ft = struct.unpack_from("<IIIII", d, off)
        if oft == 0 and ft == 0:
            break
        dll = read_cstr(d, rva_off(secs, name_rva))
        thunk_rva = oft or ft
        toff = rva_off(secs, thunk_rva)
        i = 0
        while True:
            v = struct.unpack_from("<Q", d, toff + i * 8)[0]
            if v == 0:
                break
            if not (v >> 63):
                fname = read_cstr(d, rva_off(secs, v & 0x7FFFFFFF) + 2)
                res[image_base + ft + i * 8] = f"{dll}!{fname}"
            i += 1
        off += 20
    return res


def main():
    d = GAME.read_bytes()
    image_base, secs, opt, imp_rva = sections(d)
    text = next(s for s in secs if s[0] == ".text")
    _, tva, tsize, traw, trawsize = text
    code = d[traw:traw + trawsize]
    base = image_base + tva
    iat = import_map(d, secs, imp_rva, image_base)
    lines = [f"importów: {len(iat)}"]
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True

    calls_to = defaultdict(list)  # cel (VA funkcji) -> lista adresów wywołań
    api_calls = defaultdict(list)  # nazwa API -> adresy wywołań
    edges = defaultdict(set)  # funkcja -> wywoływane funkcje (e8)
    func_of = {}

    # skan liniowy z resynchronizacją
    pos = 0
    insns = []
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

    # wywołania przez IAT: call [rip+x] (ff 15) lub jmp [rip+x]
    for ins in insns:
        if ins.mnemonic in ("call", "jmp") and "rip" in ins.op_str:
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP:
                    tgt = ins.address + ins.size + op.mem.disp
                    if tgt in iat:
                        api_calls[iat[tgt]].append(ins.address)
        if ins.mnemonic == "call" and ins.operands and ins.operands[0].type == capstone.x86.X86_OP_IMM:
            edges_to = ins.operands[0].imm
            calls_to[edges_to].append(ins.address)

    for name in sorted(api_calls):
        short = name.split("!")[1]
        if short in WANT:
            lines.append(f"API {name}: {len(api_calls[name])} wywołań, adresy: " +
                         ", ".join(hex(a) for a in api_calls[name][:30]))

    # funkcje: heurystyka początku (po int3/ret ze znakiem końca)
    def func_start(addr):
        off = addr - base
        if off < 0 or off >= len(code):
            return addr
        i = off
        while i > 0:
            prev = code[i - 1]
            if prev in (0xCC,) and code[i] not in (0xCC, 0x90):
                return base + i
            if off - i > 0x8000:
                break
            i -= 1
        return base + i

    write_sites = []
    for name in ("KERNEL32.dll!WriteFile", "KERNEL32.dll!CreateFileW"):
        for a in api_calls.get(name, []):
            write_sites.append((name.split("!")[1], a, func_start(a)))
    lines.append("funkcje z wywołaniami I/O (start heurystyczny):")
    for n, a, f in write_sites:
        lines.append(f"  {n} @ {a:#x} w funkcji {f:#x}")

    # graf wywołań: funkcja -> cele e8 (rozwiązane do początków funkcji)
    for tgt, sites in calls_to.items():
        for s in sites:
            edges[func_start(s)].add(func_start(tgt))
    # najbliższe wywołania od funkcji HP1 (depth)
    reach = set()
    q = deque((f, 0) for f in HP1_REF_FUNCS)
    while q:
        f, dpt = q.popleft()
        if f in reach or dpt > DEPTH:
            continue
        reach.add(f)
        for g in edges.get(f, ()):
            q.append((g, dpt + 1))
    io_funcs = {f for _, _, f in write_sites}
    hit = sorted(reach & io_funcs)
    lines.append(f"osiągalne z funkcji HP1 (głębokość <= {DEPTH}) i wykonujące I/O: " +
                 (", ".join(hex(h) for h in hit) if hit else "brak"))
    lines.append(f"funkcji osiągalnych z HP1: {len(reach)}")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()


def reverse_reach():
    """Odwrotny graf: kto wywołuje funkcje I/O; czy trafia w funkcje z odwołaniami do napisów zapisu."""
    d = GAME.read_bytes()
    image_base, secs, opt, imp_rva = sections(d)
    text = next(s for s in secs if s[0] == ".text")
    _, tva, tsize, traw, trawsize = text
    code = d[traw:traw + trawsize]
    base = image_base + tva
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True

    def func_start(addr):
        off = addr - base
        if off < 0 or off >= len(code):
            return addr
        i = off
        while i > 0:
            if code[i - 1] == 0xCC and code[i] not in (0xCC, 0x90):
                return base + i
            if off - i > 0x8000:
                break
            i -= 1
        return base + i

    # bezpośrednie wywołania call rel32
    callers = defaultdict(set)
    pos = 0
    while pos < len(code):
        advanced = False
        for ins in md.disasm(code[pos:pos + 0x4000], base + pos):
            advanced = True
            pos = ins.address - base + ins.size
            if ins.mnemonic == "call" and ins.operands and ins.operands[0].type == capstone.x86.X86_OP_IMM:
                callee = func_start(ins.operands[0].imm)
                callers[callee].add(func_start(ins.address))
            if pos >= len(code):
                break
        if not advanced or (pos < len(code) and not list(md.disasm(code[pos:pos + 16], base + pos, 1))):
            pos += 1

    # funkcje zawierające odwołania do napisów zapisu (z out/xrefs.txt)
    xr = Path(OUT).parent / "xrefs.txt"
    hp1_funcs = {}
    for line in xr.read_text(encoding="utf-8", errors="replace").splitlines():
        if "->" in line and line.startswith("0x"):
            a = int(line.split(":")[0], 16)
            hp1_funcs[func_start(a)] = line.split("->")[1].strip()
    io_roots = {func_start(a) for a in (0x140350206, 0x1403506DD, 0x140350736, 0x14035063D)}
    io_roots |= {func_start(0x140350206), func_start(0x1403506DD)}
    out = ["== odwrotnie: kto wywołuje funkcje I/O (głębokość do 5)"]
    seen = {}
    q = deque((f, 0) for f in io_roots)
    while q:
        f, dpt = q.popleft()
        if f in seen or dpt > 5:
            continue
        seen[f] = dpt
        for c in callers.get(f, ()):
            q.append((c, dpt + 1))
    found = [(f, dpt) for f, dpt in seen.items() if f in hp1_funcs]
    out.append(f"funkcje w łańcuchu wywołań: {len(seen)}")
    out.append("trafienia z funkcjami HP1Slot: " + (", ".join(f"{f:#x} (głębokość {dp}, {hp1_funcs[f]})" for f, dp in found) if found else "brak"))
    out.append("pierwsze wywołujące funkcje I/O (depth 1): " + ", ".join(f"{c:#x}" for c in sorted(callers.get(next(iter(io_roots)), ()))[:20]))
    Path(OUT).write_text(Path(OUT).read_text(encoding="utf-8") + "\n" + "\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    reverse_reach()
