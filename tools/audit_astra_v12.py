"""Verify every V1.2 exported original model, texture and clothing entry."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path
from export_astra_models import convert

def verify(original, clothing, combined):
    with zipfile.ZipFile(original) as source, zipfile.ZipFile(clothing) as clothes, zipfile.ZipFile(combined) as pack:
        assert pack.testzip() is None
        names = pack.namelist()
        assert len(names) == len(set(names))
        source_models = convert(clothes.read("src/models.rs").decode())
        assert len(source_models) == 64
        for name, model in source_models.items():
            assert json.loads(pack.read(name)) == model, name
        index = json.loads(pack.read("astra-jjr1.json"))
        assert index["schema"] == 1
        assert len(index["entities"]) == 88
        seen = set()
        counts = {"stand": 0, "npc": 0, "effect": 0}
        rows = []
        for row in index["entities"]:
            eid, binary, sprite, kind = (row[k] for k in ("entity","file","sprite","kind"))
            assert eid not in seen and kind in counts
            seen.add(eid)
            counts[kind] += 1
            file = Path(binary).name
            assert binary == "astra_jjr1/" + file and file.endswith(".bin")
            assert sprite == "jojo_starling:entity/ported/" + file[:-4]
            texture = "assets/" + sprite.replace(":", "/textures/") + ".png"
            raw = pack.read(binary)
            image = pack.read(texture)
            assert raw == source.read("src/renderer_data/" + file), eid
            assert image == source.read(texture), eid
            assert hashlib.sha256(raw).hexdigest() == row["sha256"], eid
            mode = "inventory_item" if eid == "jojo_starling:anubis" else "vanilla_turtle" if eid == "jojo_starling:mr_president" else "registered_entity_preview"
            rows.append({"entity":eid,"kind":kind,"runtime_mode":mode,"mesh_sha256":row["sha256"],"texture_sha256":hashlib.sha256(image).hexdigest()})
        assert counts == {"stand":71,"npc":8,"effect":9}, counts
        assert {"jojo_starling:anubis","jojo_starling:mr_president"} <= seen
        return {"clothing":{"models":len(source_models),"cubes":sum(len(p["cubes"]) for m in source_models.values() for p in m["parts"]),"original_geometry_parity":True},"entities":counts,"original_mesh_texture_parity":True,"entries":rows,"android_runtime_verified":False,"owner_bound_summon_verified":False}

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    for name in ("original","clothing","combined","report"): p.add_argument(name,type=Path)
    a=p.parse_args()
    report=verify(a.original,a.clothing,a.combined)
    a.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="entries"}))
