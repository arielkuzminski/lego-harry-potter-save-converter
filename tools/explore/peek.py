"""Tylko odczyt pamięci harry1.exe albo harry2.exe: struktura zapisu i flaga błędu hasha.

Użycie: python tools/explore/peek.py [1|2]
"""
import ctypes as C, ctypes.wintypes as W, struct, subprocess, sys
# wskaźnik na strukturę, jej rozmiar, flagi błędów, monety, postęp, klocki, pula
GAMES={"1":(0x14142faa0,0x5e148,0x1414d31bc,0x1a80,0x1a88,0x1a8a,0xe102),
       "2":(0x1419d6ea0,0x54160,0x1419ecb4c,0x1a78,0x1a80,0x1a82,0x415c)}
game=sys.argv[1] if len(sys.argv)>1 else "1"
PTR,SIZE,FLAGS,COINS,PROGRESS,BRICKS,POOL=GAMES[game]
pid=int(subprocess.check_output(['powershell','-NoProfile','-Command',f'(Get-Process harry{game}).Id']))
k=C.WinDLL('kernel32',use_last_error=True);ps=C.WinDLL('psapi')
k.OpenProcess.restype=W.HANDLE
h=W.HANDLE(k.OpenProcess(0x0410,False,pid))
mods=(W.HMODULE*1)();n=W.DWORD();ps.EnumProcessModules.argtypes=[W.HANDLE,C.c_void_p,W.DWORD,C.c_void_p];ps.EnumProcessModules(h,mods,8,C.byref(n));base=mods[0]
k.ReadProcessMemory.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p]
def rd(a,s):
    b=C.create_string_buffer(s);r=C.c_size_t();assert k.ReadProcessMemory(h,a,b,s,C.byref(r)),hex(a);return b.raw
g=lambda va:base+va-0x140000000
sp=struct.unpack('<Q',rd(g(PTR),8))[0];s=rd(sp,SIZE)
print('baza',hex(base),'struktura',hex(sp))
print('monety',struct.unpack_from('<I',s,COINS)[0],'postęp',struct.unpack_from('<H',s,PROGRESS)[0],'klocki',s[BRICKS])
print('flagi błędów zapisu:',hex(struct.unpack('<I',rd(g(FLAGS),4))[0]))
p=POOL;names=[]
while p<POOL+0x50000 and s[p]:
    names.append(s[p:p+32].split(b'\0')[0].decode());p+=struct.unpack_from('<I',s,p+32)[0]
print(len(names),'rekordów:',names)
