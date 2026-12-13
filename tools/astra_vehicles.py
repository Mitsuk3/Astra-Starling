"""Generate the three JoJo cargo models. Design units are 1/16 block, front is +Z."""
from pathlib import Path
import argparse
import json
import random
import struct
import zlib
import zipfile

PALETTE = {
    "red":"c12825", "trim":"921e20", "scarlet":"e2382e", "black":"211f24",
    "rubber":"292630", "coal":"393742", "seat":"49464a", "steel":"94929a",
    "iron":"c5c4c8", "dark":"605e69", "pearl":"f0ebe4", "rim":"a3e1f4",
    "gold":"e1a141", "stop":"fa3827", "amber":"ff9c1c", "light":"ffd168",
    "oak":"aa7539", "edge":"c48a46", "plank":"945e2e", "cherry":"69421f",
    "band":"483227", "rope":"7e3621", "hay":"d9ac1a", "box":"bb7022",
    "glass":"8dd2f2"
}
WOOD = {"oak","edge","plank","cherry","box","hay"}
SIZES = {"carroca":(.60,(1.12,1.14,1.17)), "automovel":(.78,(1.26,1.32,1.4)),
         "caminhao":(.51,(1.,1.,1.))}

def texture(material):
    """Deterministic, tileable voxel surface for a new model material."""
    rng=random.Random(material)
    base=bytes.fromhex(PALETTE[material])
    data=bytearray()
    for y in range(16):
        data.append(0)
        stripe=rng.randrange(-11,12) if material in WOOD else 0
        for x in range(16):
            level=rng.randrange(-10,11)+stripe
            if material in WOOD:
                level+=5 if y%6==1 else -12 if y%6==0 else 0
            if material in {"light","amber","stop"}:
                level+=rng.randrange(-40,27)
                if abs(x-7.5)+abs(y-7.5)<5: level+=65
            alpha=255
            if material=="glass":
                # Sparse highlights also work on renderers with a cutout item pass.
                shine=(x+y in (5,8) and 1<x<6 and 1<y<6)
                alpha=220 if shine else 0
                level=36 if shine else 0
            data.extend([min(255,max(0,c+level)) for c in base]+[alpha])
    def chunk(t,d):
        return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d))
    return (b"\x89PNG\r\n\x1a\n"+chunk(b'IHDR',struct.pack(">IIBBBBB",16,16,8,6,0,0,0))+
            chunk(b'IDAT',zlib.compress(data,9))+chunk(b'IEND',b''))

class Model:
    def __init__(self,name):
        self.name=name
        self.s,self.scale=SIZES[name]
        self.elements=[]
        self.materials=set()

    def point(self,x,y,z):
        return [round(8+x*self.s,4),round(y*self.s,4),round(8+z*self.s,4)]

    def box(self,m,x,y,z,X,Y,Z,rot=None):
        a,b=self.point(x,y,z),self.point(X,Y,Z)
        assert all(-16<=p<q<=32 for p,q in zip(a,b)), (m,a,b)
        self.materials.add(m)
        faces={}
        for face in ("north","south","east","west","up","down"):
            w,h=(Z-z,Y-y) if face in ("east","west") else (X-x,Z-z) if face in ("up","down") else (X-x,Y-y)
            uv=[0,0,16,16] if m in ("glass","light","amber","stop") else [0,0,min(16,max(2,w)),min(16,max(2,h))]
            faces[face]={"texture":"#"+m,"uv":uv}
        element={"from":a,"to":b,"faces":faces}
        if rot:
            axis,angle,*center=rot
            element["rotation"]={"axis":axis,"angle":angle,"origin":self.point(*center)}
        self.elements.append(element)

    def both(self,m,x,y,z,X,Y,Z,rot=None):
        self.box(m,x,y,z,X,Y,Z,rot)
        self.box(m,-X,y,z,-x,Y,Z,rot)

    def wheels(self,centers,x,r,width,wagon=False):
        # Sidewalls are stepped rather than square. Spoke openings go through the rim.
        for z in centers:
            inside=x-width
            self.box("black",-inside,r-1,z-1,inside,r+1,z+1)
            if wagon:
                for i in range(8):
                    from math import cos,sin,pi
                    a=i*pi/4
                    turn=("x",45,0,r,z) if i%2 else None
                    b=a-(pi/4 if turn else 0)
                    for mat,lo,hi,h in [("rubber",r-1.5,r,3.34),("edge",r-3,r-1.5,2.73),("oak",0,r-2.7,.74)]:
                        if i%4 in (0,1):
                            sign=round(cos(b))
                            u,v=sorted((lo*sign,hi*sign))
                            self.both(mat,inside,r+u,z-h,x,r+v,z+h,turn)
                        else:
                            sign=round(sin(b))
                            u,v=sorted((lo*sign,hi*sign))
                            self.both(mat,inside,r-h,z+u,x,r+h,z+v,turn)
                self.both("edge",x-.1,r-1.55,z-1.55,x+1.1,r+1.55,z+1.55)
                self.both("oak",x+1.1,r-.85,z-.85,x+1.4,r+.85,z+.85)
            else:
                for bottom,top,half in [(0,.17,.58),(.17,.36,.87),(.36,1.64,1),(1.64,1.83,.87),(1.83,2,.58)]:
                    self.both("black" if bottom==0 else "rubber",inside,bottom*r,z-r*half,x,top*r,z+r*half)
                self.both("coal",x,r*.36,z-.64*r,x+.24,r*1.64,z+.64*r)
                self.both("steel",x+.24,r*.49,z-.51*r,x+.54,r*1.51,z+.51*r)
                self.both("iron",x+.54,r*.74,z-.26*r,x+.82,r*1.26,z+.26*r)
                if r>5:
                    for a,b in [(0,2.1),(0,-2.1),(-2.1,0),(2.1,0)]:
                        self.both("dark",x+.54,r+a-.36,z+b-.36,x+.74,r+a+.36,z+b+.36)

    def json(self):
        sy=[round(1/(self.s*n),6) for n in self.scale]
        size={"caminhao":.305,"automovel":.39,"carroca":.36}[self.name]
        display={"fixed":{"scale":sy,"translation":[0,round(8*(sy[1]-1),5),0]},
                 "gui":{"rotation":[22,135,0],"scale":[size]*3,"translation":[0,-1,0]},
                 "ground":{"scale":[.23]*3,"translation":[0,2,0]}}
        for hand in ("lefthand","righthand"):
            display["firstperson_"+hand]={"rotation":[0,45,0],"scale":[.28]*3}
            display["thirdperson_"+hand]={"rotation":[35,25,0],"scale":[.22]*3}
        materials={m:"jojomod:item/astra_frota/"+m for m in sorted(self.materials)}
        materials["particle"]="#oak" if self.name=="carroca" else "#red"
        return {"textures":materials,"elements":self.elements,"display":display}

def wagon():
    obj=Model("carroca")
    b,t=obj.box,obj.both
    obj.wheels([-14,12],16,8,3,True)
    t("cherry",6,6,-22,9,10,19)
    b("plank",-12,9,-23,12,11.5,20)
    for z in range(-23,20,4):
        b("oak" if z%8==1 else "edge",-12,11.5,z,12,12.45,min(20,z+3.92))
    t("oak",8.7,13.6,19,10.5,15.6,39)
    t("cherry",8.6,10.2,18,10.6,15.6,20)
    for z in (19,37):
        t("dark",8.45,13.3,z,10.75,15.9,z+1.8)
    t("dark",8.35,15.8,36,10.45,18.1,37)
    t("dark",8.35,15.8,39,10.45,18.1,40)
    t("steel",8.35,18.1,36,10.45,18.7,40)
    for z in (-23,-9,5,18):
        t("oak",10.25,12.45,z,12.4,21,z+2)
        t("edge",10.22,21,z-.03,12.43,21.4,z+2.03)
    for h in (14.2,18.35):
        t("edge",10.8,h,-21,12,h+1.6,18)
        b("oak",-10.25,h,-22.6,10.25,h+1.6,-21.4)
    # Lamp over the front bench.
    b("plank",7.7,12.45,10,10,36,12.3)
    b("oak",7.5,32.9,12.3,10.2,35.2,21)
    b("dark",8.5,30.85,18.6,9.15,32.9,19.35)
    for h in (25.9,30.4):
        b("coal",6.55,h,16.75,11.1,h+.7,21.3)
    b("light",6.9,26.6,17.1,10.75,30.4,20.95)
    for x in (6.7,10.52):
        for z in (16.9,20.72):
            b("band",x,26.6,z,x+.5,30.4,z+.5)
    b("oak",-10,12.45,6,7,13.8,10)
    # Hay, chest with latch, banded barrel.
    b("hay",-10,12.45,-8,0,27,5)
    for h in (15.2,22.4):
        b("rope",-10.08,h,-8.08,.08,h+.7,5.08)
    b("band",.1,12.45,-9.4,10,25.7,3.8)
    for y,Y in [(13.1,22.2),(22.8,25.2)]:
        b("box",.42,y,-9.05,10.11,Y,3.4)
        b("box",.55,y,3.4,9.6,Y,3.92)
    b("iron",9.95,21.1,-3.6,10.58,23.75,-2)
    b("plank",-1,12.45,-21,9.9,27.4,-10.1)
    for h in (14.2,25.2):
        b("band",-1.15,h,-21.15,10.05,h+1,-9.95)
    for z in (-20,-17,-14):
        b("oak",9.89,12.6,z,10,27.36,z+1.25)
    return obj


def cabin(obj,truck=False):
    b,t=obj.box,obj.both
    y,z=(14,31) if truck else (5,1)
    b("seat",-6,y,z-5,6,y+1.3,z+3)
    b("coal",-6,y+1.3,z-5,6,y+9.6,z-3.3)
    b("seat",-4,y+9.6,z-5,4,y+12,z-3.3)
    b("coal",-11,y+4.2,z+5,11,y+6.1,z+8)
    b("dark",-.7,y+5,z+2,.7,y+6.2,z+5)
    for h in (4.9,8.7):
        b("black",-2.9,y+h,z+2,2.9,y+h+.55,z+2.7)
    t("black",2.3,y+5.4,z+2,2.9,y+8.7,z+2.7)
    b("black",-2.3,y+6.7,z+2,2.3,y+7.3,z+2.7)

def car():
    obj=Model("automovel")
    b,t=obj.box,obj.both
    obj.wheels([-17,17],13.9,4.85,4.1)
    b("black",-9.65,3,-25,9.65,5,25)
    # Leave the driver's headroom open. Hood and deck only.
    for z,Z in ((-26,-13),(9,26)):
        b("red",-13,10,z,13,13.3,Z)
        b("trim",-9.7,4,z,9.7,10,Z)
    t("red",11,4,-11.6,13,13.3,11.6)
    for z,Z in ((-26,-22.4),(22.4,26)):
        t("red",9.7,4,z,13,10,Z)
    for z in (-17,17):
        t("red",11,10,z-5.4,13.25,11.55,z+5.4)
    b("red",-10.4,13.3,9.3,10.4,14.35,24.25)
    b("red",-11.75,22.25,-16,11.75,24.6,6.1)
    b("glass",-10,13.45,-15.48,10,22.2,-15.36)
    for z,Z in ((-16,-14.4),(-5.8,-4.45)):
        t("red",10.25,13.3,z,11.8,22.25,Z)
    t("glass",10.98,13.6,-14.4,11.06,22,-5.8)
    t("glass",10.98,13.6,-4.45,11.06,22,5.55)
    t("rim",10.8,13.3,-14.4,11.36,13.68,9)
    t("rim",10.85,21.94,-14.4,11.32,22.25,5.55)
    # The glass and four windshield rails share one pivot.
    turn=("x",-22.5,0,13.3,9.35)
    for x in (-11.42,-3.94,3.46,10.94):
        b("rim",x,13.13,8.97,x+.48,23.1,9.56,turn)
    for x in (-10.94,-3.46,3.94):
        b("glass",x,13.35,9.22,x+6.98,22.85,9.3,turn)
    for y in (13.15,22.7):
        b("rim",-11.42,y,8.95,11.42,y+.4,9.56,turn)
    b("steel",-13.9,3.7,25.7,13.9,6.5,27.7)
    b("dark",-7,6.5,26,7,12,26.2)
    for h in (7,9.15,11.3):
        b("steel",-7,h,26.2,7,h+.85,26.69)
    t("band",7,6.5,25.95,12.25,12.15,26.9)
    t("light",7.5,7.05,26.9,11.75,11.65,27.05)
    b("steel",-13.45,3.8,-27.4,13.45,6.1,-25.9)
    t("stop",8.1,7.1,-26.3,12.2,9.45,-25.9)
    b("pearl",-3.2,6.65,-26.2,3.2,8.2,-25.98)
    t("steel",13.04,11.1,-4,13.6,12.1,-.7)
    for z in (-5.4,8.9):
        t("trim",13.01,4.3,z,13.07,13.3,z+.24)
    t("dark",11.65,13.3,9.5,14.6,14.2,10.45)
    t("steel",12.65,14.2,9,16,16.9,10.95)
    t("iron",12.84,14.46,8.92,15.8,16.72,9)
    cabin(obj)
    return obj

def truck():
    obj=Model("caminhao")
    b,t=obj.box,obj.both
    obj.wheels([-37,-24,-11,31],15.8,6,5)
    t("black",6,6,-45,10,13,42)
    b("coal",-15,12.4,-46,15,14.4,18)
    b("steel",-15.4,14.4,-46.5,15.4,15.7,18)
    b("red",-15,12.4,18,15,20.3,43)
    b("trim",-10,8,19,10,12.4,42)
    b("red",-14.95,20.3,18,14.95,37.5,23.5)
    b("red",-14.95,34.45,23.5,14.95,37.5,41.4)
    b("red",-13.65,37.5,19,13.65,39.1,32)
    b("scarlet",-12,39.1,19.65,12,40.3,29.7)
    t("red",13.5,20.3,23.5,15,34.45,27.5)
    t("red",13.5,20.3,38.3,15,34.45,40.2)
    t("glass",14.27,20.3,27.5,14.4,34.45,38.3)
    for y in (20.3,33.7):
        t("coal",13.96,y,27.5,14.64,y+.54,38.3)
    t("pearl",14.98,16.1,18,15.18,18.25,40)
    t("pearl",14.98,15.1,40,15.18,17.25,43)
    t("pearl",14.98,34.8,36,15.18,37.2,41.4)
    for x in (-13.65,-6.8,.05,6.9):
        b("glass",x,21.55,40.24,x+6.65,33.4,40.34)
    for x in (-14.1,-7.09,-.12,6.72,13.58):
        b("dark",x,21.5,40.26,x+.38,33.8,40.64)
    b("red",-15,20.3,39,15,21.65,42.5)
    b("coal",-15.2,33.4,39.1,15.2,34.75,44.2)
    b("steel",-15.2,34.75,39.4,15.2,35.9,44)
    for x in (-10.5,-4,4,10.5):
        b("band",x-1.4,35.9,40.2,x+1.4,38.1,43.3)
        b("amber",x-1.02,36.18,43.3,x+1.02,37.85,43.49)
    for x in (-11,1):
        b("black",x,21.5,41,x+.9,23.7,41.8)
        b("black",x,23.55,40.5,x+8.8,24.2,41.6)
    t("black",14.8,20.4,35.9,19.5,21.26,37)
    t("black",14.8,32.5,35.9,19.5,33.4,37)
    t("black",18.55,21.26,35.9,19.45,32.5,37)
    t("steel",17.55,23,35.25,20.3,30.65,37.8)
    t("iron",17.85,23.25,35.12,20,30.4,35.25)
    # Grille, bumper cutout and fog lamps.
    b("black",-8.4,7,42.8,8.4,20.6,43.52)
    t("iron",7.4,7,43,8.7,20.9,44.35)
    for y in (8.4,11.25,14.1,16.95,19.8):
        b("steel",-7.4,y,43.5,7.4,y+1.1,44.15)
    t("red",8.7,7.7,38.5,15,14.55,43.6)
    t("pearl",8.7,14.55,42.97,15,16.55,43.75)
    t("band",9.2,8.37,43.5,14.65,13.54,44.54)
    t("light",9.73,8.92,44.54,14.16,13.02,44.78)
    b("dark",-15.6,2,42,15.6,8.3,45.2)
    for y in (2,6.65):
        b("steel",-15.7,y,42.5,15.7,y+1.65,45.94)
    t("steel",5,3.65,45.12,10,6.65,45.94)
    t("steel",14,3.65,45.12,15.7,6.65,45.94)
    t("amber",10.6,4.04,45.2,13.48,6.21,45.5)
    t("coal",10.7,12.15,23.9,16.3,13.9,38.1)
    t("coal",11,7,23,16.3,12.15,24.8)
    t("coal",11,7,37.2,16.3,12.15,39)
    for y in (5.1,8.35,11.5):
        t("steel",11,y,16.7,16,y+1.05,22.95)
    t("steel",10,5,-3.6,15.1,11.9,14.85)
    for z in (0,11):
        t("dark",10.1,4.78,z,15.32,12.12,z+1.42)
    t("dark",13.1,11,15.5,15.4,41.25,17.88)
    t("steel",12.85,40.5,14.2,15.68,42,17.94)
    t("iron",13.05,15,15.08,15.85,31,18.07)
    for y in range(16,31,2):
        for z in (15.35,16.89):
            t("dark",15.85,y,z,16,y+.93,z+.9)
    for z in (-44,-33,-22,-11,-1,11):
        t("amber",15.41,12.76,z,15.64,14.15,z+1.45)
    t("stop",9,9.8,-46.5,14.5,11.7,-45)
    b("steel",-15,7.65,-46.75,15,9.4,-44.85)
    # Five pallets, braced corners, banding and individual planks.
    for z in (-45,-33,-21,-9,3):
        b("cherry",-13.7,15.7,z,13.7,26.5,z+11.65)
        for y in (16,18.6,21.2,23.8):
            t("oak",13.7,y,z+.35,13.94,y+2.43,z+11.31)
            b("oak",-13.2,y,z-.1,13.2,y+2.43,z)
        for k in (z+.12,z+10.3):
            t("plank",13.95,15.7,k,14.27,26.6,k+1.2)
        b("oak",-13.75,26.5,z,13.75,26.98,z+11.65)
        t("dark",13.94,16.24,z+4.97,14.12,17.68,z+6.5)
    cabin(obj,True)
    return obj


def build():
    assets={}
    for obj in (wagon(),car(),truck()):
        model=obj.json()
        assets["assets/jojomod/models/item/"+obj.name+".json"]=json.dumps(model,separators=(",",":")).encode()
        for material in obj.materials:
            assets["assets/jojomod/textures/item/astra_frota/"+material+".png"]=texture(material)
    return assets

def pack(dest,astra=False):
    files=build()
    info={"pack_format":5,"description":"JoJo • Frota de carga | 1.15.2"}
    if astra:
        info={"min_format":[97,0],"max_format":[97,1],"description":"JoJo • Frota de carga | Astra Starling"}
        for name in SIZES:
            files[f"assets/jojomod/items/{name}.json"]=json.dumps(
                {"model":{"type":"minecraft:model","model":"jojomod:item/"+name}}).encode()
    files["pack.mcmeta"]=json.dumps({"pack":info},ensure_ascii=False).encode()
    with zipfile.ZipFile(dest,"w") as out:
        for name,data in sorted(files.items()):
            out.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)

def install(root):
    for name,data in build().items():
        target=root/name
        if name.endswith(".json") and not target.exists():
            raise ValueError("Missing vehicle model: "+name)
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(data)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--builtin",type=Path)
    ap.add_argument("--pack",type=Path)
    ap.add_argument("--astra-pack",type=Path)
    args=ap.parse_args()
    if args.builtin:
        install(args.builtin)
    if args.pack:
        pack(args.pack)
    if args.astra_pack:
        pack(args.astra_pack,astra=True)

