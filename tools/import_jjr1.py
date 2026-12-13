"""Import the exact V0.17 renderer data, without replacing the V0.12 clothing.
Keep the original JJR1 files and texture bytes, plus attribution.
"""
import argparse, hashlib, json, re, zipfile
from pathlib import Path
SOURCE_COMMIT="80ba8adc3e55d4aa997ced51344c5611dcfda0b5"
ENTRY=re.compile(r'Entry \{ id: "([^"]+)", model: "([^"]+)", texture: Some\("([^"]+)"\), texture_size: \[(\d+), (\d+)\], json: include_bytes!\("([^"]+)"\) \},')
def effect_source(root,key,sprite):
    # Every thrown type needs a different owned item. Never rebind a gameplay
    # item (in particular the existing Spin ball). No recipe or extra damage.
    name=key+"_source"
    def add(path,data):
        dest=root/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists() and json.loads(dest.read_text())!=data:
            raise ValueError("Conflicting effect source: "+path)
        dest.write_text(json.dumps(data,indent=2)+"\n")
    add(f"data/jojo_starling/sunrise/item/{name}.json",{"template":"minecraft:snowball"})
    add(f"assets/jojo_starling/items/{name}.json",
        {"model":{"type":"minecraft:model","model":f"jojo_starling:item/{name}"}})
    add(f"assets/jojo_starling/models/item/{name}.json",
        {"parent":"minecraft:item/generated","textures":{"layer0":sprite}})
    return "jojo_starling:"+name

def verify_resources(root):
    import tomllib
    manifest=tomllib.loads((root/"sunrise-mod.toml").read_text())
    allowed={manifest["id"],*manifest["namespaces"]}
    for top in ("assets","data"):
        for path in (root/top).rglob("*"):
            if not path.is_file():
                continue
            key=path.relative_to(root).as_posix()
            if not re.fullmatch(r"(?:assets|data)(?:/[a-z0-9_.-]+){2,}",key):
                raise ValueError("Invalid Starling content path: "+key)
            if key.split("/")[1] not in allowed and not key.startswith(("assets/minecraft/atlases/","data/minecraft/tags/")):
                raise ValueError("Undeclared Starling namespace: "+key)

def declare_entities(root):
    import tomllib
    manifest=root/"sunrise-mod.toml"
    text=manifest.read_text()
    ns=tomllib.loads(text)["namespaces"]
    if "jojo_starling" not in ns:
        ns.append("jojo_starling")
        text=re.sub(r"^namespaces = .*", "namespaces = "+json.dumps(ns),text,flags=re.M)
        if tomllib.loads(text)["namespaces"]!=ns:
            raise ValueError("Unable to declare JoJo entities")
        manifest.write_text(text)

def import_pack(source, clothes, target, engine=None, builtin=None):
    if builtin:
        declare_entities(builtin)
        gameplay = builtin / "src/gameplay.rs"
        code = gameplay.read_text()
        old = "Registrar, Text, TextContent};"
        new = "Registrar, Text, text::TextContent};"
        if code.count(old) + code.count(new) != 1:
            raise ValueError("Unexpected Starling HUD imports")
        code=code.replace(old,new).replace("ACT {}t", "Recarga {}t")
        code=code.replace('let label=format!("{name} | E {} | Pontos {}",s.energy,s.points);',
            'let label=if s.cooldown>0 {format!("{name} | E {} | {:.1}s",s.energy,s.cooldown as f32/20.0)} else {format!("{name} | E {} | Pontos {}",s.energy,s.points)};')
        gameplay.write_text(code)
    with zipfile.ZipFile(source) as z, zipfile.ZipFile(clothes) as c:
        assert z.testzip() is None and c.testzip() is None
        assert len(z.namelist())==len(set(z.namelist()))
        rows=ENTRY.findall(z.read("src/registry.rs").decode())
        assert len(rows)==88 and len({r[0] for r in rows})==88
        files={n:c.read(n) for n in c.namelist()}
        bindings=[]
        stats={"stand":0,"npc":0,"effect":0}
        for entity,model,sprite,w,h,rel in rows:
            assert entity.startswith("jojo_starling:") and re.fullmatch(r"[a-z0-9_]+",model)
            assert rel==f"renderer_data/{model}.bin"
            assert sprite==f"jojo_starling:entity/ported/{model}"
            raw=z.read("src/"+rel)
            assert raw.startswith(b"JJR1") and 4<len(raw)<=4*1024*1024
            tex=f"assets/jojo_starling/textures/entity/ported/{model}.png"
            png=z.read(tex)
            assert png[:8]==b"\x89PNG\r\n\x1a\n"
            assert int.from_bytes(png[16:20],"big")==int(w) and int.from_bytes(png[20:24],"big")==int(h)
            key=entity.split(":")[1]
            kind="npc" if key.startswith(("boss_","mca_")) else "effect" if key.startswith("effect_") else "stand"
            stats[kind]+=1
            entry=f"astra_jjr1/{model}.bin"
            files[entry]=raw
            files[tex]=png
            bindings.append({"entity":entity,"file":entry,"sprite":sprite,"kind":kind,"sha256":hashlib.sha256(raw).hexdigest()})
            if builtin:
                dest=builtin/tex
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(png)
                # Keep preview entity definitions from the original test package, except stands
                # with special item/vanilla semantics. Actual owner-bound summoning is separate.
                if key not in ("anubis","mr_president"):
                    src=f"data/jojo_starling/horizon/entity_type/{key}.json"
                    dest=builtin/src.replace("/horizon/","/sunrise/")
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    if kind=="effect":
                        decl=json.loads(z.read(src))
                        if decl!={"template":"minecraft:snowball"}:
                            raise ValueError("Unexpected effect declaration: "+src)
                        decl.update(item=effect_source(builtin,key,sprite),damage=0.0)
                        dest.write_text(json.dumps(decl,indent=2)+"\n")
                    else:
                        dest.write_bytes(z.read(src))
        assert stats=={"stand":71,"npc":8,"effect":9},stats
        if builtin:
            from astra_summons import install, mapping
            import astra_powers
            import astra_vehicles
            astra_vehicles.install(builtin)
            install(builtin, bindings)
            astra_powers.install(builtin, mapping((builtin/"src/catalog.rs").read_text(), bindings))
        for n in z.namelist():
            if n.startswith("assets/jojo_starling/credits/"):
                key=n.lower()
                if key in files or not re.fullmatch("assets/jojo_starling/credits/[a-z0-9_.-]+",key) or key.split("/")[-1] in (".",".."):
                    raise ValueError("Invalid or duplicate attribution path "+n)
                files[key]=z.read(n)
                if builtin:
                    dest=builtin/key
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(files[key])
        atlas="assets/minecraft/atlases/blocks.json"
        extra=json.loads(z.read(atlas))
        if builtin:
            dest=builtin/atlas
            old=json.loads(dest.read_text()) if dest.exists() else {"sources":[]}
            seen={json.dumps(v,sort_keys=True) for v in old["sources"]}
            old["sources"] += [v for v in extra["sources"] if json.dumps(v,sort_keys=True) not in seen]
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_text(json.dumps(old,indent=2))
            verify_resources(builtin)
        files["astra-jjr1.json"]=json.dumps({"schema":1,"entities":bindings},separators=(",",":")).encode()
        files[atlas]=z.read(atlas)
        if engine:
            engine.mkdir(parents=True,exist_ok=True)
            core=z.read("src/lib.rs").decode()
            # The original Horizon-specific entrypoint is not part of the pure renderer.
            core=core.split("extern crate self as jojo_render_core;",1)[0]
            core=core.replace("pub mod registry;","#[cfg(test)]\npub mod registry;")
            # Keep the original CPU renderer and tests; no external code executed from packs.
            (engine/"mod.rs").write_text(core)
            decoder=z.read("src/decode.rs").decode().replace("n>1_000_000","n>250_000")
            (engine/"decode.rs").write_text(decoder)
            (engine/"action_sync.rs").write_text(z.read("src/action_sync.rs").decode().replace("use crate::{Model, Node};","use super::{Model, Node};"))
            (engine/"registry.rs").write_bytes(z.read("src/registry.rs"))
            for row in bindings:
                dest=engine/"renderer_data"/Path(row["file"]).name
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(files[row["file"]])
        report={"source_commit":SOURCE_COMMIT,"models":len(bindings),**stats,"clothing":64}
        files["astra-entity-report.json"]=json.dumps(report,indent=2).encode()
        with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED) as out:
            for name,data in sorted(files.items()): out.writestr(name,data)
        print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path);p.add_argument("clothes",type=Path);p.add_argument("target",type=Path)
    p.add_argument("--engine",type=Path);p.add_argument("--builtin",type=Path)
    a=p.parse_args();import_pack(a.source,a.clothes,a.target,a.engine,a.builtin)
