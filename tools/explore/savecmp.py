import os,sys,math,collections,struct
A=os.environ['APPDATA']
old=os.path.join(A,'WB Games','LEGO® Harry Potter™','SavedGames','Slot1','GAME1.LEGO®_Harry_Potter™SaveGameData')
old2=os.path.join(A,'WB Games','LEGO Harry Potter 2','SavedGames','Slot1','GAME1.LEGOHarryPotter2SaveGameData')
new=os.path.join(A,'LegoHarry1-4','HP1Slot0'); meta=os.path.join(A,'LegoHarry1-4','LHP1MetaData')
def ent(b):
    c=collections.Counter(b);n=len(b);return -sum(v/n*math.log2(v/n) for v in c.values())
def dump(b,o=0,n=128):
    for i in range(o,min(o+n,len(b)),16):
        r=b[i:i+16];print(f'{i:08x}',r.hex(' ').ljust(48),''.join(chr(x) if 32<=x<127 else '.' for x in r))
o=open(old,'rb').read();n=open(new,'rb').read()
for nm,b in(('OLD hp1',o),('OLD hp2',open(old2,'rb').read()),('NEW',n),('META',open(meta,'rb').read())):
    print('==',nm,len(b),'entropy %.2f'%ent(b),'zero%% %.1f'%(100*b.count(0)/len(b)));dump(b,0,128);print('tail');dump(b,max(0,len(b)-48),48)
print('size diff old-new',len(o)-len(n))
# find constant shift alignment
print('== best alignment by equal nonzero bytes')
res=[]
for s in range(-16,len(o)-len(n)+17):
    m=t=0
    for i in range(0,len(n),7):
        j=i+s
        if 0<=j<len(o) and (n[i] or o[j]): t+=1; m+=n[i]==o[j]
    res.append((m/max(t,1),s,m,t))
for r in sorted(res,reverse=True)[:6]: print('shift',r[1],'match %.3f'%r[0],r[2],'/',r[3])
# long common blocks
K=12; idx={}
for i in range(0,len(o)-K,4):
    k=o[i:i+K]
    if len(set(k))>3: idx.setdefault(k,i)
sh=collections.Counter()
for i in range(0,len(n)-K):
    k=n[i:i+K]
    if len(set(k))>3 and k in idx: sh[idx[k]-i]+=1
print('common block shifts',sh.most_common(12))
