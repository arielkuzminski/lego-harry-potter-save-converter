"""T2: odczyt pamięci działającej gry harry1.exe (tylko odczyt, bez zapisu do procesu).

Szuka w pamięci procesu fragmentów payloadu zapisu Steam (saves/steam-HP1Slot0) i GOG
(saves/gog-hp1.sav), i dla każdego trafienia:
- wylicza hipotetyczny początek payloadu w pamięci,
- porównuje bufor z plikiem (różnice bajt po bajcie, zakresy),
- zapisuje okno pamięci do out/mem/ (plik .bin + raport .txt).

Użycie (gra uruchomiona, wczytany slot 0, bez zapisu w grze):
    python tools/explore/memscan.py
Wymaga Windows (ctypes, ReadProcessMemory). Nic nie zapisuje do procesu.
"""
import csv
import ctypes
import ctypes.wintypes as wt
import io
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAVES = ROOT / "saves"
OUT = ROOT / "out" / "mem"
IMAGE = "harry1.exe"
PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
MEM_COMMIT = 0x1000
MEM_PRIVATE = 0x20000
MEM_IMAGE = 0x1000000
MEM_MAPPED = 0x40000
PAGE_NOACCESS = 0x01
PAGE_GUARD = 0x100
READABLE = {0x02, 0x04, 0x20, 0x40}  # READONLY, READWRITE, EXECUTE_READ, EXECUTE_READWRITE
MAX_REGION = 512 * 1024 * 1024
CHUNK_LEN = 32  # długość fragmentu wzorca


class MBI(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_uint64),
        ("AllocationBase", ctypes.c_uint64),
        ("AllocationProtect", wt.DWORD),
        ("PartitionId", wt.WORD),
        ("RegionSize", ctypes.c_uint64),
        ("State", wt.DWORD),
        ("Protect", wt.DWORD),
        ("Type", wt.DWORD),
    ]


k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.CloseHandle.argtypes = [wt.HANDLE]
k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                  ctypes.POINTER(ctypes.c_size_t)]


def find_pid(name):
    res = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {name}", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True)
    for row in csv.reader(io.StringIO(res.stdout)):
        if len(row) > 1 and row[0].lower() == name.lower():
            return int(row[1])
    return None


def regions(h):
    addr = 0
    mbi = MBI()
    while addr < 0x7FFFFFFFFFFF:
        n = k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi))
        if not n:
            break
        base, size = mbi.BaseAddress, mbi.RegionSize
        if (mbi.State == MEM_COMMIT and (mbi.Protect & 0xFF) in READABLE
                and not (mbi.Protect & PAGE_GUARD) and size <= MAX_REGION):
            yield base, size, mbi.Type
        addr = base + size


def read(h, addr, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got))
    if not ok:
        return None
    return buf.raw[:got.value]


def patterns_from_save(path, offset):
    """Dziesięć fragmentów payloadu, każdy unikalny w pliku (odrzucamy powtarzalne)."""
    data = path.read_bytes()[offset:]
    out = []
    # próbkujemy co 1 KB i wybieramy fragmenty z dużą liczbą różnych bajtów, unikalne w pliku
    for pos in range(0x100, len(data) - CHUNK_LEN, 1024):
        chunk = data[pos:pos + CHUNK_LEN]
        if len(set(chunk)) < 16:
            continue
        if data.find(chunk) != pos:
            continue
        out.append((pos, chunk))
        if len(out) >= 40:
            break
    return data, out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pid = find_pid(IMAGE)
    if pid is None:
        print(f"Nie znaleziono procesu {IMAGE}. Uruchom grę i wczytaj slot 0 (bez zapisu).")
        return
    h = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        raise OSError(f"OpenProcess nie powiodło się, kod {ctypes.get_last_error()}")
    report = [f"pid={pid}"]
    try:
        targets = {
            "steam": (SAVES / "steam-HP1Slot0", 0x20),
            "gog": (SAVES / "gog-hp1.sav", 0x2028),
        }
        pats = {name: patterns_from_save(p, off) for name, (p, off) in targets.items()}
        for name, (data, plist) in pats.items():
            report.append(f"[{name}] payload {len(data)} B, fragmenty: {[hex(p) for p, _ in plist]}")
        found = []
        scanned = 0
        for base, size, typ in regions(h):
            blob = read(h, base, size)
            if blob is None:
                continue
            scanned += size
            for name, (data, plist) in pats.items():
                for pos, chunk in plist:
                    i = blob.find(chunk)
                    while i != -1:
                        found.append((name, pos, base + i, base + i - pos, typ))
                        i = blob.find(chunk, i + 1)
        report.append(f"przeszukano {scanned} B pamięci, trafień: {len(found)}")
        per_frag = {}
        for name, pos, addr, start, typ in found:
            per_frag[(name, pos)] = per_frag.get((name, pos), 0) + 1
        for (name, pos), n in sorted(per_frag.items()):
            report.append(f"[{name}] fragment@{pos:#x}: {n} trafień")
        for name, pos, addr, start, typ in [f for f in found if f[0] == "steam"][:50]:
            report.append(f"[steam] fragment@{pos:#x} w pamięci @{addr:#x}, "
                          f"początek payloadu @{start:#x}, typ regionu {typ:#x}")
        # porównanie: dla każdego trafienia Steam zrzucamy pełny payload z pamięci
        for name, pos, addr, start, typ in found:
            if name != "steam":
                continue
            data = pats[name][0]
            mem = read(h, start, len(data))
            if mem is None:
                report.append(f"  nie udało się odczytać {len(data)} B od @{start:#x}")
                continue
            diffs = []
            i = 0
            while i < len(data):
                if mem[i] != data[i]:
                    j = i
                    while j < len(data) and mem[j] != data[j]:
                        j += 1
                    diffs.append((i, j))
                    i = j
                else:
                    i += 1
            same = len(data) - sum(b - a for a, b in diffs)
            report.append(f"  porównanie @{start:#x}: zgodnych {same}/{len(data)} B, zakresów różnic: {len(diffs)}")
            for a, b in diffs[:40]:
                report.append(f"    różnica payload {a:#x}-{b:#x} ({b - a} B)")
            (OUT / f"steam_payload_{start:x}.bin").write_bytes(mem)
    finally:
        k32.CloseHandle(h)
    (OUT / "memscan.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report[:200]))


if __name__ == "__main__":
    main()
