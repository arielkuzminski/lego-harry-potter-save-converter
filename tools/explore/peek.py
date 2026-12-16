"""Tylko odczyt pamieci harry1.exe: struktura zapisu i flaga bledu hasha."""
import ctypes as C, ctypes.wintypes as W, struct, subprocess
pid=int(subprocess.check_output(['powershell','-NoProfile','-Command','(Get-Process harry1).Id']))
k=C.WinDLL('kernel32',use_last_error=True);ps=C.WinDLL('psapi')
k.OpenProcess.restype=W.HANDLE
h=W.HANDLE(k.OpenProcess(0x0410,False,pid))
mods=(W.HMODULE*1)();n=W.DWORD();ps.EnumProcessModules.argtypes=[W.HANDLE,C.c_void_p,W.DWORD,C.c_void_p];ps.EnumProcessModules(h,mods,8,C.byref(n));base=mods[0]
k.ReadProcessMemory.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p]
def rd(a,s):
    b=C.create_string_buffer(s);r=C.c_size_t();assert k.ReadProcessMemory(h,a,b,s,C.byref(r)),hex(a);return b.raw
g=lambda va:base+va-0x140000000
sp=struct.unpack('<Q',rd(g(0x14142faa0),8))[0];s=rd(sp,0x5e148)
print('baza',hex(base),'struktura',hex(sp))
print('monety',struct.unpack_from('<I',s,0x1a80)[0],'slowa 1a88',struct.unpack_from('<HH',s,0x1a88),'poziom',s[0x5e102:0x5e122].split(b'\0')[0])
print('flagi bledow zapisu 0x1414d31bc:',hex(struct.unpack('<I',rd(g(0x1414d31bc),4))[0]))
p=0xe102;names=[]
while s[p]:
    names.append(s[p:p+32].split(b'\0')[0].decode());p+=struct.unpack_from('<I',s,p+32)[0]
print(len(names),'rekordow:',names)
