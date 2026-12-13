"""Rebase imported animation deltas without reflecting meshes, UVs or bind poses.
Only run on the pinned, already audited JJR1 archive, never on user overrides.
"""
import hashlib
import json
import math
import struct
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ECHOES={"gold_experience":29,"ger":34}
WORLD={"the_world","the_world_over_heaven","shadow_the_world"}
STAR={"star_platinum","star_platinum_the_world"}
REBASE=WORLD|STAR|{"soft_and_wet","the_hand","whitesnake","tusk_act_4","tusk_act_3","november_rain"}
# Added to the assembled model in world units. Follow already adds 0.2 blocks.
LIFT={"aerosmith":.95,"manhattan_transfer":.8,"justice":.72,"killer_queen_bites_the_dust":.86,
      "made_in_heaven":.47,"metallica":.72,"the_fool":.31,"the_sun":2.50,"pearl_jam":.12,"horus":.10}
def mul(a,b):
    x,y,z,w=a
    i,j,k,l=b
    return (w*i+x*l+y*k-z*j,w*j-x*k+y*l+z*i,w*k+x*j-y*i+z*l,w*l-x*i-y*j-z*k)
def rotation(rest,value,weight):
    x,y,z,w=rest
    a,b,c,d=mul((-x,-y,-z,w),value)
    # S R S with S=diag(1,1,-1), expressed relative to each original joint.
    sign=-1 if d<0 else 1
    t=weight*sign
    delta=(-a*t,-b*t,c*t,1-weight+t*d)
    q=mul(rest,delta)
    length=math.sqrt(sum(v*v for v in q))
    return tuple(v/length for v in q)

class Buffer:
    def __init__(self,raw):
        if raw[:4]!=b'JJR1':raise ValueError('not a JJR1 model')
        self.raw=bytearray(raw)
        self.pos=4
    def read(self,fmt):
        val=struct.unpack_from('<'+fmt,self.raw,self.pos)
        self.pos+=struct.calcsize('<'+fmt)
        return val
    def u(self):return self.read('I')[0]
    def text(self):return self.read(str(self.u())+'s')[0].decode()
    def skip(self,n):self.pos+=n

def transform(raw,name):
    b=Buffer(raw)
    nodes=[]
    for index in range(b.u()):
        tr=b.read('3f')
        q=b.read('4f')
        if ECHOES.get(name)==index:
            # Four overlapping auxiliary forearms with no visibility channel.
            # Keep all meshes and node indices. Match Green Day's dormant FX.
            assert b.read('3f')==(1.,1.,1.)
            struct.pack_into('<3f',b.raw,b.pos-12,0.,0.,0.)
        else:b.skip(12)
        matrix=None
        if b.u():
            matrix=b.pos
            b.skip(64)
        nodes.append((tr,q,matrix))
        b.skip(4*b.u())
        if b.u():b.skip(4)
    roots=[b.u() for _ in range(b.u())]
    if name in LIFT:
        for i in roots:
            off=nodes[i][2]
            if off is None:raise ValueError("No fixed root transform for "+name)
            y=struct.unpack_from('<f',raw,off+52)[0]
            struct.pack_into('<f',b.raw,off+52,y+LIFT[name])
    start=b.pos
    for _ in range(b.u()):
        b.text()
        for _ in range(b.u()):
            for stride in (12,8,4):b.skip(stride*b.u())
    assert b.raw[start:b.pos]==raw[start:b.pos]
    count=b.u()
    for _ in range(count):
        clip=b.text()
        b.u()
        weight=1.
        if clip=='idle':
            if name in WORLD:weight=.18
            elif name in STAR:weight=.80
            elif name in ('the_hand','tusk_act_4','soft_and_wet'):weight=.55
        for _ in range(b.u()):
            tr,q,_=nodes[b.u()]
            prop=b.text()
            n=b.u()
            b.skip(4*n)
            if b.u()!=n:raise ValueError('key count mismatch')
            for _ in range(n):
                fmt=str(b.u())+'f'
                offset=b.pos
                val=b.read(fmt)
                if not all(map(math.isfinite,val)):raise ValueError('invalid animation')
                if name not in REBASE:continue
                if prop=='rotation':val=rotation(q,val,weight)
                elif prop=='translation':
                    val=tuple(x+weight*(y-x)*s for x,y,s in zip(tr,val,(1,1,-1)))
                else:continue
                struct.pack_into('<'+fmt,b.raw,offset,*val)
    if b.u():b.text()
    assert b.pos==len(raw)
    return bytes(b.raw),count

def export(source,target,engine=None):
    with ZipFile(source) as z:
        files={k:z.read(k) for k in z.namelist()}
    manifest=json.loads(files['astra-jjr1.json'])
    if 'poseRevision' in manifest:raise ValueError('already adjusted')
    manifest['poseRevision']=1
    changed=set()
    clips=0
    for entry in manifest['entities']:
        path=entry['file']
        name=Path(path).stem
        old=files[path]
        if hashlib.sha256(old).hexdigest()!=entry['sha256']:raise ValueError(path)
        data,count=transform(old,name)
        clips+=count
        if data!=old:
            assert entry['kind']=='stand'
            changed.add(name)
            files[path]=data
            entry['sha256']=hashlib.sha256(data).hexdigest()
        if engine is not None:
            (Path(engine)/'renderer_data'/Path(path).name).write_bytes(data)
    if changed!=REBASE|set(LIFT)|set(ECHOES) or clips!=448 or len(manifest['entities'])!=88:
        raise ValueError((changed,clips))
    files['astra-jjr1.json']=json.dumps(manifest,separators=(',',':')).encode()
    with ZipFile(target,'w') as out:
        for k,v in sorted(files.items()):
            out.writestr(ZipInfo(k),v,compress_type=ZIP_DEFLATED)
    print(f"JJR1: {len(changed)} adjusted, {clips} clips, {len(manifest['entities'])} original meshes")

if __name__=='__main__':
    import sys
    export(*sys.argv[1:])
