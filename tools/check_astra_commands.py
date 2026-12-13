"""Offline command-shape and registry lint. Does not execute the server.

Use commands/data.json and registries/data.json from the 26.3-summary tag
of github.com/misode/mcmeta. Only the command paths used by the mod are tested.
"""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
import sys

def load(file,digest):
    raw=Path(file).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("Expected 26.3-summary data for "+str(file))
    return json.loads(raw)

def accepts(tree,reg,tokens,functions):
    def check(node,i):
        if i==len(tokens):
            return node.get('executable',False)
        if 'redirect' in node:
            path=node['redirect']
            node=tree
            for key in path:
                node=node['children'][key]
        word=tokens[i]
        for k,sub in node.get('children',{}).items():
            if sub['type']=='literal':
                if word!=k:
                    continue
                if k=='run' and node is tree['children']['execute']:
                    return check(tree,i+1)
                if check(sub,i+1):
                    return True
                continue
            parser=sub['parser'].split(':')[-1]
            n={'vec3':3,'block_pos':3,'rotation':2,'vec2':2}.get(parser,1)
            if parser in ('component','nbt_compound_tag','message','style','nbt_tag'):
                n=len(tokens)-i
            if i+n>len(tokens):
                continue
            if parser=='function' and word.startswith(('jojomod:','astra:','astraplus:')) and word not in functions:
                continue
            registry=sub.get('properties',{}).get('registry')
            if parser=='particle':
                registry='particle_type'
            if parser=='resource_location' and tokens[0]=='playsound':
                registry='sound_event'
            if registry and word.startswith('minecraft:'):
                key=registry.split(':')[-1]
                if key in reg and word.split(':')[-1] not in reg[key]:
                    continue
            if parser=='bool' and word not in ('true','false'):
                continue
            if parser in ('integer','float','double'):
                try:
                    (int if parser=='integer' else float)(word)
                except ValueError:
                    continue
            if check(sub,i+n):
                return True
        return False
    return check(tree,0)

def scan(stage,archives,tree,reg):
    functions={}
    def add(path,data):
        ns,name=path[5:-11].split('/function/',1)
        functions[ns+':'+name]=data.decode().splitlines()
    for f in stage.glob('data/*/function/**/*.mcfunction'):
        add(f.relative_to(stage).as_posix(),f.read_bytes())
    for archive in archives:
        with ZipFile(archive) as z:
            for k in z.namelist():
                if k.endswith('.mcfunction'):
                    add(k,z.read(k))
    errors=[]
    count=0
    for name,lines in functions.items():
        for n,line in enumerate(lines,1):
            line=line.strip()
            if not line or line.startswith('#'):
                continue
            count+=1
            if not accepts(tree,reg,line.split(),functions):
                errors.append(f'{name}:{n} {line}')
    print(f'{len(functions)} functions, {count} commands, {len(errors)} unmatched')
    for error in errors[:10]:
        print(error[:230])
    if errors:
        raise SystemExit(1)

if __name__=='__main__':
    tree=load(sys.argv[1],'9e14a839e32dbcaae044aeb987f1d9c4a4a3c8f7f3a8a3a87dc055e61fa8a84a')
    reg=load(sys.argv[2],'2e092bc461886f1af5a24727af4ba6a6839768a7cf2e1410b8cae495987f7dc0')
    scan(Path(sys.argv[3]),sys.argv[4:],tree,reg)
