import struct, json, sys
def read_pack(path, want_prefix=None):
    f = open(path,'rb')
    def i32(): return struct.unpack('<i', f.read(4))[0]
    def s(): n=i32(); return f.read(n).decode('utf-8','replace')
    assert f.read(4)==b'PZPK'; ver=i32(); npages=i32()
    pages=[]
    for p in range(npages):
        pname=s(); n=i32(); mask=i32()
        ents=[]
        for e in range(n):
            nm=s(); x,y,w,h,ox,oy,fw,fh=struct.unpack('<8i', f.read(32))
            ents.append(dict(name=nm,x=x,y=y,w=w,h=h,ox=ox,oy=oy,fw=fw,fh=fh))
        L=i32(); off=f.tell()
        if want_prefix and any(e['name'].startswith(want_prefix) for e in ents):
            png=f.read(L)
        else:
            f.seek(L,1); png=None
        pages.append(dict(page=pname,mask=mask,entries=ents,pngoff=off,pnglen=L,png=png))
    return ver,pages
if __name__=='__main__':
    ver,pages=read_pack(sys.argv[1], sys.argv[2])
    print('ver',ver,'pages',len(pages))
    for p in pages:
        hits=[e for e in p['entries'] if e['name'].startswith(sys.argv[2])]
        if hits:
            print(p['page'], p['pnglen'], p['png'][:4])
            for e in hits: print(' ',e)
