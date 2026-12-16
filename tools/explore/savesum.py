import glob,zlib,struct
B='H:/Kopie zapasowe/LEGO Harry Potter 2026-12-16/'
o=open(glob.glob(B+'GOG - WB Games/LEGO*Potter?/SavedGames/Slot1/*')[0],'rb').read()[0x2028:]
n=open(B+'Steam - LegoHarry1-4/HP1Slot0','rb').read()[0x20:]
for nm,b in(('OLD',o),('NEW',n)):
    print(nm,len(b),'float0 %.3f'%struct.unpack('<f',b[:4]),'f4 %08x f8 %08x'%struct.unpack('<II',b[4:12]),'tail',b[-16:].hex(' '))
    T={'f4':struct.unpack('<I',b[4:8])[0],'f8':struct.unpack('<I',b[8:12])[0],'tail':struct.unpack('<I',b[-4:])[0]}
    T={v:k for k,v in T.items() if v}
    M=0xffffffff
    for st in (0,4,8,12,16,20,24,28,32):
        w=struct.unpack('<%dI'%((len(b)-st)//4),b[st:st+(len(b)-st)//4*4])
        hs={}
        for prime in (0x01000193,0x199933):
            for init in (0x811c9dc5,0):
                for a in (0,1): hs[(prime,init,a)]=init
        s8=0;s32=0;x=0;ss=0
        c=0
        for i in range(st,len(b)):
            y=b[i]
            for k in hs:
                h=hs[k]; h=((h^y)*k[0] if k[2] else (h*k[0])^y)&M; hs[k]=h
                if h in T and i>st+64: print('HIT fnv',hex(k[0]),hex(k[1]),k[2],T[h],'range',st,i+1)
            s8=(s8+y)&M; c=zlib.crc32(b[i:i+1],c)
            if i>st+64:
                for nme,v in(('sum8',s8),('crc',c),('~crc',c^M)):
                    if v in T: print('HIT',nme,T[v],'range',st,i+1)
        for j,v in enumerate(w):
            s32=(s32+v)&M; x^=v; ss=(ss+s32)&M
            for nme,q in(('sum32',s32),('xor32',x),('sumsum',ss),('-sum',-s32&M)):
                if q in T and j>16: print('HIT',nme,T[q],'range',st,st+4*j+4)
print('== aligned regions, both nonzero: equal vs different, per 4 KB')
for w in range(0,len(n),4096):
    r=[]
    for s in range(-128,129):
        e=d=0
        for i in range(w,min(w+4096,len(n)),1):
            j=i+s
            if 0<=j<len(o) and n[i] and o[j]:
                if n[i]==o[j]: e+=1
                else: d+=1
        r.append((e-d,s,e,d))
    r.sort(reverse=True)
    if r[0][2]>=12: print(hex(w),r[:2])
