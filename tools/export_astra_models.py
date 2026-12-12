"""Translate the audited generated JoJo Rust geometry into Astra renderer schema v1.
Reject unrecognised code rather than silently losing model components."""
import argparse
import json
import math
import re
import zipfile
from pathlib import Path

ENTRY = re.compile(r'Entry \{ item: "([^"]+)", sprite: "([^"]+)", model: (model_\d+) \},')
FUNCTION = re.compile(r'fn (model_\d+)\(\) -> ModelPart \{\n(.*?)\n\}', re.S)
PART = re.compile(r'let (\w+) = mesh\.add_or_replace_child\((\w+), "([^"]+)", (.*), (PartPose::(?:ZERO|offset_and_rotation\([^)]*\)|offset\([^)]*\)|rotation\([^)]*\)))\);')
CUBE = re.compile(r'\.tex_offs\((-?\d+), (-?\d+)\)\.set_mirror\((true|false)\)\.add_box_with\(\[([^]]+)\], \[([^]]+)\], CubeDeformation::new\(([^)]+)\)\)')
END = re.compile(r'LayerDefinition::create\(mesh, (\d+), (\d+)\)\.bake_root\(\)')

def numbers(s, count):
    v = [float(x.strip().removesuffix("f32")) for x in s.split(",")]
    if len(v) != count or any(not math.isfinite(x) or abs(x) > 4096 for x in v):
        raise ValueError("invalid numeric tuple: " + s)
    return v

def convert(source):
    entries = ENTRY.findall(source)
    functions = FUNCTION.findall(source)
    if len(entries) != len(functions) or len({e[0] for e in entries}) != len(entries) or len({f[0] for f in functions}) != len(functions):
        raise ValueError("inconsistent model registry")
    result = {}
    by_name = dict(functions)
    for item, sprite, fn in entries:
        parts, ids, names, texture = [], {"root": 0}, set(), None
        for raw in by_name[fn].splitlines():
            line = raw.strip()
            if line in ("let mut mesh = MeshDefinition::new();", "let root = mesh.root();") or not line:
                continue
            end = END.fullmatch(line)
            if end:
                texture = list(map(int, end.groups()))
                continue
            m = PART.fullmatch(line)
            if not m:
                raise ValueError(f"{fn}: unrecognised statement: {line}")
            var, parent, name, builder, pose = m.groups()
            if parent not in ids or (ids[parent], name) in names:
                raise ValueError(f"{fn}: invalid hierarchy")
            names.add((ids[parent], name))
            if pose == "PartPose::ZERO":
                p = [0.0]*6
            else:
                mode, args = pose.split("(", 1)
                v = numbers(args[:-1], 6 if mode.endswith("offset_and_rotation") else 3)
                p = v if len(v)==6 else v+[0.0]*3 if mode.endswith("offset") else [0.0]*3+v
            cubes = []
            prefix = "CubeListBuilder::create()"
            if not builder.startswith(prefix):
                raise ValueError(f"{fn}: invalid cube builder")
            tail = builder[len(prefix):]
            while tail:
                c = CUBE.match(tail)
                if not c:
                    raise ValueError(f"{fn}: unsupported cube: {tail}")
                u,v,mirror,origin,size,grow = c.groups()
                cubes.append({"uv":[int(u),int(v)],"mirror":mirror=="true","origin":numbers(origin,3),"size":numbers(size,3),"grow":numbers(grow,1)[0]})
                tail = tail[c.end():]
            parts.append({"parent":ids[parent],"name":name,"pose":p,"cubes":cubes})
            if var != "_":
                if var in ids: raise ValueError(f"{fn}: duplicate variable {var}")
                ids[var] = len(parts)
        if not texture or not parts:
            raise ValueError(f"{fn}: no texture or parts")
        namespace, path = item.split(":",1)
        result[f"assets/{namespace}/astra_models/{path}.json"] = {"schema":1,"texture":texture,"parts":parts}
    return result

def export(source_zip, output):
    with zipfile.ZipFile(source_zip) as z:
        source = z.read("src/models.rs").decode()
    models = convert(source)
    assert len(models)==64, len(models)
    expected = source.count(".add_box_with(")
    actual = sum(len(p["cubes"]) for model in models.values() for p in model["parts"])
    assert actual == expected and actual > 0, (actual,expected)
    manifest = {"format":"astra-universal-models","schema":1,"models":len(models),"cubes":actual,"source":source_zip.name}
    with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("astra-renderer.json",json.dumps(manifest,indent=2))
        for path, model in sorted(models.items()):
            z.writestr(path,json.dumps(model,separators=(",",":"),allow_nan=False))
    print(json.dumps(manifest))

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    export(a.source,a.output)
