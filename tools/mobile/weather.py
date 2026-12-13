"""Add mask, crests and cloud scrolls to the original Weather Report rig."""
import io, math, hashlib, json, struct
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

def geometry(raw):
    from astra_pose_fix import Buffer
    b=Buffer(raw)
    assert b.u()==26
    for _ in range(26):
        b.skip(40)
        if b.u():b.skip(64)
        b.skip(4*b.u())
        if b.u():b.u()
    b.skip(4*b.u())
    assert b.u()==20
    extra={}
    def cube(k,x,y,z,w,h,d,color,angle=0):
        # Blockbench axes, front at local -Z. Rotation around the box centre.
        c,s=math.cos(angle),math.sin(angle)
        points=[]
        for i in range(8):
            a,b0,e=[v*(.5 if i&(1<<j) else -.5) for j,v in enumerate((w,h,d))]
            points.append((x+a*c-b0*s,y+a*s+b0*c,z+e))
        extra.setdefault(k,[]).append((points,color))
    # Dark eye sockets, magenta lenses and vertical striations.
    for side in (-1,1):
        def face(x,y,z,w,h,d,color,angle=0):
            cube(0,x*side,y,z,w,h,d,color,side*angle)
        face(2,-6.85,-4.16,3.1,1.69,.41,0,-.19)
        face(2,-6.83,-4.41,2.54,1.16,.21,5,-.19)
        for x in [1.25,2.,2.75]:
            face(x,-6.83-(x-2)*.19,-4.54,.14,1.12,.1,6,-.19)
        face(2.55,-7.23,-4.61,.43,.28,.09,4)
        face(1.95,-7.97,-4.26,3.92,.58,.62,3,-.23)
        face(3.49,-5.1,-4.07,.9,2.74,.62,2,.16)
        face(2.69,-3.57,-4.14,2.28,.61,.63,1,-.45)
        face(.92,-4.45,-4.18,.56,3.32,.6,1,.27)
        face(1.73,-5.27,-4.22,.92,1.85,.58,4,.32)
        face(3.45,-9.74,-2.45,.98,3.14,1.1,1,.51)
        face(3.72,-10.45,-2.66,.58,2.08,.97,4,.51)
        face(1.25,-10.1,-3.45,.92,3.83,1.06,2,.26)
        face(1.58,-11.53,-3.54,.47,1.86,.87,4,.26)
        face(4.29,-7.87,0,.87,2.09,2.25,2,.45)
        face(4.9,-8.75,0,.55,1.64,1.18,4,.63)
    cube(0,0,-8.54,-4.32,.71,3.8,.88,1)
    cube(0,0,-9.97,-4.57,.37,3.7,.5,4)
    cube(0,0,-4.02,-4.52,.92,3.96,.53,3)
    cube(0,0,-2.35,-4.52,.6,1.63,.46,1)
    # Stepped cloud banks and curling motifs, parented to the mantle.
    for side in [-1,1]:
        def puff(x,y,z,w,h,d,col):
            cube(8,x*side,y-1.48,z-1.4,w,h,d,col)
        puff(8,-1.23,0,7.6,2.84,5.5,2)
        puff(8.48,-2.88,-.12,5.96,2.38,4.9,3)
        puff(8.5,-4.31,.12,3.7,1.3,3.08,4)
        puff(5.75,-2.83,-.4,2.65,2.27,3.32,4)
        puff(10.8,-2.,-.25,3.45,1.54,3.17,4)
        puff(11.58,-.87,-.14,5.3,.78,2.75,3)
        puff(13.5,-1.21,0,3.3,.45,1.14,4)
        puff(6.4,-.31,-2.3,6.44,.72,1.59,4)
        for n in range(25):
            a=n*.32
            r=1.86-.062*n
            puff(8.35+math.cos(a)*r,-2.14+math.sin(a)*r,-2.82-.01*n,.58,.54,.62,1 if n<19 else 2)
        puff(10.9,-4.56,.4,1.68,.77,1.92,3)
        puff(11.8,-5.15,.55,1.95,.48,1.14,4)
        puff(12.85,-5.5,.53,.92,.36,.8,4)
        # Trailing wisps at the waist and outer knee.
        cube(15,side*4.08,-16.0,-3,3.94,1.16,2.18,3)
        cube(15,side*5.38,-16.78,-3,1.78,1.46,1.7,4)
        cube(15,side*6.15,-15.85,-3,4.66,.52,1.37,4)
        cube(15,side*3.43,-16.74,-3.95,2.43,1.16,1.66,4)
        cube(15,side*2.81,-15.79,-4.61,3.28,.52,.56,2)
        cube(15,side*6.55,-16.68,-2.45,1.11,.41,.75,3)
        puff(7.99,-4.88,.1,2.48,1.38,2.25,4)
        puff(8.45,-5.82,.1,1.65,.79,1.87,4)
        puff(9.08,-6.49,.1,1.15,.6,1.17,4)
        puff(9.86,-6.87,.1,1.26,.39,.87,4)
        k=16 if side<0 else 18
        cube(k,side*1.55,6.33,-1.98,2.15,1.65,1.8,3)
        cube(k,side*2.52,6.08,-1.9,1.65,.91,1.47,4)
        cube(k,side*1.55,6.33,-2.95,1.08,.81,.26,1)
    out=bytearray(raw[:b.pos])
    def emit(fmt,*v):out.extend(struct.pack('<'+fmt,*v))
    for _ in range(20):
        start=b.pos
        key=int(b.text());end=b.pos
        n=b.u()
        old=b.pos
        for part in range(n):
            for step in (12,8,4):b.skip(step*b.u())
        out.extend(raw[start:end])
        emit('I',n+int(key in extra))
        out.extend(raw[old:b.pos])
        if key not in extra:continue
        verts=[];uv=[];indices=[]
        for points,color in extra[key]:
            for j,quad in enumerate([(0,2,3,1),(4,5,7,6),(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3)]):
                offset=len(verts)
                verts.extend(points[i] for i in quad)
                col=color-1 if color in [2,3,4] and j in (1,2,5) else color
                uv.extend(((24*col+x)/1024,(448+y)/512) for x,y in [(5,5),(19,5),(19,19),(5,19)])
                indices.extend(offset+i for i in (0,1,2,0,2,3))
        emit('I',len(verts))
        for v in verts:emit('3f',*v)
        emit('I',len(uv))
        for pair in uv:emit('2f',*pair)
        emit('I',len(indices));emit(str(len(indices))+'I',*indices)
    out.extend(raw[b.pos:])
    return bytes(out)

def apply(pack,stage,engine=None):
    from PIL import Image
    with ZipFile(pack) as z:
        data={n:z.read(n) for n in z.namelist()}
    name='astra_jjr1/weather_report.bin'
    path='assets/jojo_starling/textures/entity/ported/weather_report.png'
    img=Image.open(io.BytesIO(data[path])).convert('RGBA')
    assert img.size==(1024,512) and not img.crop((0,448,168,472)).getbbox()
    for i,col in enumerate(['#172040','#4c699c','#93b7e2','#cee4fc','#f9fcff','#ff427f','#8b174d']):
        img.paste(col,(24*i,448,24*i+24,472))
    f=io.BytesIO()
    img.save(f,format='PNG')
    data[path]=f.getvalue()
    (stage/path).write_bytes(data[path])
    data[name]=geometry(data[name])
    if engine:(engine/'renderer_data/weather_report.bin').write_bytes(data[name])
    index=json.loads(data['astra-jjr1.json'])
    row=next(e for e in index['entities'] if e['file']==name)
    row['sha256']=hashlib.sha256(data[name]).hexdigest()
    index['weatherRevision']=1
    data['astra-jjr1.json']=json.dumps(index,separators=(',',':')).encode()
    with ZipFile(pack,'w') as z:
        for k,v in sorted(data.items()):z.writestr(ZipInfo(k),v,compress_type=ZIP_DEFLATED)
