"""Podgląd zapisów gry: pułapka na kernel32!WriteFile w harry1.exe (tylko odczyt bufora).

Co robi:
- dołącza się do działającego procesu harry1.exe (DebugActiveProcess),
- wstawia INT3 na początku kernel32!WriteFile (tylko w pamięci procesu, nie w pliku .exe),
- przy każdym trafieniu zapisuje: uchwyt, rozmiar, adres powrotu ze stosu i - gdy rozmiar
  pasuje do zapisu slotu (389196/389164 B) - kopię bufora do out/writewatch/,
- przywraca bajt, wykonuje krok pojedynczy i wstawia pułapkę z powrotem,
- po czasie TIMEOUT kończy: odłącza debuggera (proces gry działa dalej).

Użycie (gra uruchomiona, w trakcie zapisu w grze):
    python tools/explore/writewatch.py [sekundy]
Nie zapisuje do plików gry ani do %APPDATA%.
"""
import ctypes
import ctypes.wintypes as wt
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "writewatch"
PROC_NAME = "harry1.exe"
SAVE_SIZES = {389196, 389164, 389132}
TIMEOUT = int(sys.argv[1]) if len(sys.argv) > 1 else 120

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
EXC_BP = 0x80000003
EXC_SS = 0x80000004
DBG_CONTINUE = 0x00010002
DBG_EXC_NOT_HANDLED = 0x80010001
CONTEXT_FULL = 0x10000B
THREAD_ALL = 0x1FFFFF
PROCESS_ALL = 0x1FFFFF
TF = 0x100

k32.OpenProcess.restype = wt.HANDLE
k32.OpenThread.restype = wt.HANDLE
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]


def find_pid(name):
    import subprocess
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if parts and parts[0].lower() == name.lower():
            return int(parts[1])
    return None


def read_mem(h, addr, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got))
    return buf.raw[:got.value] if ok else None


def write_mem(h, addr, data):
    got = ctypes.c_size_t(0)
    return bool(k32.WriteProcessMemory(h, ctypes.c_void_p(addr), data, len(data), ctypes.byref(got)))


class CtxBuf:
    """CONTEXT x64 (1232 B, wyrównane do 16)."""
    def __init__(self):
        raw = ctypes.create_string_buffer(1232 + 16)
        off = (16 - ctypes.addressof(raw) % 16) % 16
        self.raw = raw
        self.view = (ctypes.c_char * 1232).from_buffer(raw, off)
        self.off = off
        struct.pack_into("<I", raw, off + 0x30, CONTEXT_FULL)

    @property
    def ptr(self):
        return ctypes.addressof(self.view)

    def get(self, name):
        offs = {"Rax": 0x78, "Rcx": 0x80, "Rdx": 0x88, "Rbx": 0x90, "Rsp": 0x98,
                "R8": 0xB8, "R9": 0xC0, "Rip": 0xF8, "EFlags": 0x44}
        return struct.unpack_from("<Q" if name != "EFlags" else "<I", self.raw, self.off + offs[name])[0]

    def set(self, name, val):
        offs = {"Rip": 0xF8, "EFlags": 0x44}
        if name == "EFlags":
            struct.pack_into("<I", self.raw, self.off + offs[name], val)
        else:
            struct.pack_into("<Q", self.raw, self.off + offs[name], val)


def main():
    pid = find_pid(PROC_NAME)
    if not pid:
        print("Nie znaleziono procesu", PROC_NAME)
        return
    OUT.mkdir(parents=True, exist_ok=True)
    print("pid", pid, "timeout", TIMEOUT, "s")
    k32.GetModuleHandleW.restype = ctypes.c_void_p
    k32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
    k32.GetProcAddress.restype = ctypes.c_void_p
    k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    k32_mod = k32.GetModuleHandleW("kernel32.dll")
    wf = k32.GetProcAddress(k32_mod, b"WriteFile")
    if not k32.DebugActiveProcess(pid):
        print("DebugActiveProcess nie powiodło się, kod", ctypes.get_last_error())
        return
    h = k32.OpenProcess(PROCESS_ALL, False, pid)
    orig = read_mem(h, wf, 1)
    if orig is None:
        print("Nie można odczytać WriteFile")
        k32.DebugActiveProcessStop(pid)
        return
    write_mem(h, wf, b"\xCC")
    hits = 0
    log = open(OUT / "writewatch.txt", "a", encoding="utf-8")
    log.write(f"--- start {time.strftime('%H:%M:%S')} pid {pid}, WriteFile @ {wf:#x}\n")
    t_end = time.time() + TIMEOUT

    class DBG(ctypes.Structure):
        _fields_ = [("code", wt.DWORD), ("pid", wt.DWORD), ("tid", wt.DWORD), ("pad", wt.DWORD),
                    ("u", ctypes.c_byte * 160)]

    ev = DBG()
    pending_restore = {}
    while time.time() < t_end:
        if not k32.WaitForDebugEvent(ctypes.byref(ev), 500):
            continue
        cont = DBG_CONTINUE
        if ev.code == 1:  # EXCEPTION_DEBUG_EVENT
            code = struct.unpack_from("<I", bytes(ev.u), 0)[0]
            addr = struct.unpack_from("<Q", bytes(ev.u), 16)[0]
            if code == EXC_BP and addr == wf:
                th = k32.OpenThread(THREAD_ALL, False, ev.tid)
                ctx = CtxBuf()
                k32.GetThreadContext(th, ctypes.byref(ctx.view))
                rsp = ctx.get("Rsp")
                rcx, rdx, r8 = ctx.get("Rcx"), ctx.get("Rdx"), ctx.get("R8")
                ret = struct.unpack_from("<Q", read_mem(h, rsp, 8) or b"\0" * 8, 0)[0]
                hits += 1
                line = f"hit {hits} tid {ev.tid} h={rcx:#x} buf={rdx:#x} n={r8} ret={ret:#x}"
                if r8 in SAVE_SIZES or r8 == 0x20:
                    data = read_mem(h, rdx, r8)
                    if data:
                        (OUT / f"write_{hits:03d}_{r8}.bin").write_bytes(data)
                        line += f" -> zapisano bufor ({len(data)} B), ostatnie 4 B {data[-4:].hex()}"
                log.write(line + "\n")
                log.flush()
                print(line)
                # przywróć oryginalny bajt, krok pojedynczy, potem wróć pułapkę
                write_mem(h, wf, orig)
                ctx.set("Rip", wf)
                ctx.set("EFlags", ctx.get("EFlags") | TF)
                k32.SetThreadContext(th, ctypes.byref(ctx.view))
                pending_restore[ev.tid] = True
                k32.CloseHandle(th)
            elif code == EXC_SS and ev.tid in pending_restore:
                write_mem(h, wf, b"\xCC")
                del pending_restore[ev.tid]
            elif code == EXC_BP:
                pass
            else:
                cont = DBG_EXC_NOT_HANDLED
        k32.ContinueDebugEvent(ev.pid, ev.tid, cont)

    write_mem(h, wf, orig)
    k32.DebugActiveProcessStop(pid)
    log.write(f"--- koniec, trafień: {hits}\n")
    log.close()
    print("koniec, trafień:", hits)


if __name__ == "__main__":
    main()
