import glob,zlib,struct,difflib
B='H:/Kopie zapasowe/LEGO Harry Potter 2026-12-16/'
o=open(glob.glob(B+'GOG - WB Games/LEGO*Potter?/SavedGames/Slot1/*')[0],'rb').read()
n=open(B+'Steam - LegoHarry1-4/HP1Slot0','rb').read(); m=open(B+'Steam - LegoHarry1-4/LHP1MetaData','rb').read()
def dump(b,o,c):
    for i in range(o,min(o+c,len(b)),16):
        r=b[i:i+16];print(f'{i:08x}',r.hex(' ').ljust(48),''.join(chr(x) if 32<=x<127 else '.' for x in r))
P=o[0x2028:]
print('old payload',len(P)); dump(P,0,192); print('old tail nonzero at',len(P.rstrip(b'\0')),'of',len(P))
print('new 0x20..'); dump(n,0x20,192)
hdr=struct.unpack('<IIII',n[:16]); print('new hdr',[hex(x) for x in hdr],'len',len(n)); print('meta hdr',[hex(x) for x in struct.unpack('<IIII',m[:16])])
def fnv(b,a):
    h=0x811c9dc5
    for x in b: h=((h^x)*0x01000193 if a else (h*0x01000193)^x)&0xffffffff
    return h
def sums(b):
    L=len(b)//4*4; w=struct.unpack('<%dI'%(L//4),b[:L]); s=sum(b)&0xffffffff; x=0
    for v in w: x^=v
    return dict(crc=zlib.crc32(b),crcinv=zlib.crc32(b)^0xffffffff,adler=zlib.adler32(b),sum8=s,sum32=sum(w)&0xffffffff,xor=x,fnv1a=fnv(b,1),fnv1=fnv(b,0))
for nm,b,t in(('NEW hdr',n,hdr[1]),('META hdr',m,struct.unpack('<I',m[4:8])[0]),('NEW tail',n,struct.unpack('<I',n[-4:])[0]),('OLD tail',P,None)):
    hit=[]
    for st in (0,8,12,16,20,24,28,32,36,40,64):
        for en in (len(b),len(b)-4,len(b)-8):
            if t is None: continue
            for k,v in sums(b[st:en]).items():
                if v==t: hit.append((k,st,en))
    print(nm,hex(t) if t is not None else '-','matches:',hit)
# structure map: zero/nonzero 64-byte occupancy correlation in windows
N=n[0x20:]
print('== windowed best shift (old payload offset - new payload offset)')
for w in range(0,len(N),16384):
    a=N[w:w+16384]; best=[]
    for s in range(-64,400,4):
        c=P[w+s:w+s+len(a)] if w+s>=0 else b''
        if len(c)<len(a)*0.8: continue
        t=e=0
        for x,y in zip(a[::3],c[::3]):
            if x or y: t+=1; e+=x==y
        if t>30: best.append((round(e/t,3),s,t))
    print(hex(w),sorted(best,reverse=True)[:2])
