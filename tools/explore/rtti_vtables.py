"""Odtwarza tabele wirtualne klas C++ z RTTI w harry1.exe (x64, tylko odczyt).

Dla każdej klasy o podanej nazwie:
1. znajduje TypeDescriptor (ciąg '.?AV<nazwa>@@' poprzedzony 16 B nagłówka),
2. szuka Complete Object Locator (COL), który ma RVA tego TypeDescriptor pod offsetem 12,
3. szuka wskaźnika 64-bit do COL tuż przed tabelą wirtualną (vtable[-1]),
4. wypisuje sloty vtable (adresy metod), aż do pierwszego wskaźnika spoza .text.
Wynik: out/rtti_vtables.txt.
"""
import struct
from pathlib import Path

GAME = Path("H:/SteamLibrary/steamapps/common/LHPCR/Years 1-4/harry1.exe")
OUT = Path(__file__).resolve().parents[2] / "out" / "rtti_vtables.txt"
CLASSES = [b".?AVSaveDataManager_c@d11@@", b".?AVWin7SaveDataManager_c@d11@@",
           b".?AVNuSaveCore@NuSaveSystem@@", b".?AVNuSaveCore_d11@NuSaveSystem@@",
           b".?AVISerialise@@", b".?AVSerialisable@@"]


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
    return image_base, secs


def main():
    d = GAME.read_bytes()
    ib, secs = sections(d)
    text = next(s for s in secs if s[0] == ".text")
    text_lo = ib + text[1]
    text_hi = text_lo + text[2]

    def off2va(off):
        for name, va, size, rawptr, rawsize in secs:
            if rawptr <= off < rawptr + rawsize:
                return ib + va + (off - rawptr)
        return None

    def va2off(va):
        rva = va - ib
        for name, sva, size, rawptr, rawsize in secs:
            if sva <= rva < sva + size:
                return rawptr + (rva - sva)
        return None

    out = []
    for cname in CLASSES:
        pat = cname
        td_name_off = d.find(pat)
        if td_name_off < 0:
            out.append(f"{cname.decode()}: brak w pliku")
            continue
        td_off = td_name_off - 0x10  # TypeDescriptor: vfptr(8), spare(8), name
        td_rva = off2va(td_off) - ib
        # COL: pTypeDescriptor (RVA, 32-bit) na pozycji 12
        col_rva_candidates = []
        needle = struct.pack("<I", td_rva)
        i = d.find(needle)
        while i != -1:
            col_off = i - 12
            if col_off >= 0 and struct.unpack_from("<I", d, col_off)[0] in (0, 1):
                col_rva_candidates.append(col_off)
            i = d.find(needle, i + 1)
        vtables = []
        for col_off in col_rva_candidates:
            col_va = off2va(col_off)
            ptr = struct.pack("<Q", col_va)
            j = d.find(ptr)
            while j != -1:
                vt_va = off2va(j) + 8
                slots = []
                k = 0
                while True:
                    v = struct.unpack_from("<Q", d, va2off(vt_va) + 8 * k)[0]
                    if not (text_lo <= v < text_hi):
                        break
                    slots.append(v)
                    k += 1
                    if k > 200:
                        break
                vtables.append((hex(vt_va), len(slots), [hex(s) for s in slots[:40]]))
                j = d.find(ptr, j + 1)
        out.append(f"{cname.decode()}: TD {hex(ib + td_rva)}, COL {[hex(ib + c) for c in []]} vtable: {len(vtables)}")
        for vt, n, slots in vtables:
            out.append(f"  vtable {vt}, sloty kodu: {n}")
            out.append("    " + ", ".join(slots))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
