"""Reconstruct audited V0.12 from the already uploaded V0.10; fail closed on any mismatch."""
import base64, hashlib, json, sys, zipfile, zlib
from pathlib import Path
source, output = map(Path, sys.argv[1:3])
assert hashlib.sha256(source.read_bytes()).hexdigest() == "50bf45201be1e2b68c65d4554bd3985c3c067c2e4905ed18279d6e721a8ba53f"
with zipfile.ZipFile(source) as z:
    assert z.testzip() is None and len(z.namelist()) == 1953
    files = {n: z.read(n) for n in z.namelist()}
groups = [
    ([0], .2, [0,2,3,4,7,8,9,10,11,12,14,15,16,17]),
    ([1], .01, [0,1]),
    ([2], .2, [0,1,4,5,6,7,8,9,10,11,13,14,16,17]),
    ([3], .02, [0,1,2,3,4,5,6,7,8,9,10,12,13,14,15,16,17,18,19,20,21,22,23,24]),
    ([55,56,57], .2, [0,3,4,5,6,7,8,9,10,11,13,14,15,16,17,18,19,20,21,22,23,24,25,26]),
    ([61,62,63], .2, [1,2,4,5,6,8,9,10,11,13,14,16,17,18,19,20,21,22,23,24,25,26]),
]
s = files["src/models.rs"].decode()
count = 0
for indices, amount, parts in groups:
    for idx in indices:
        for part in parts:
            marker = f'"jojo_{idx}_cube_{part}_0"'
            line = next(l for l in s.splitlines() if marker in l)
            assert "CubeDeformation::new(0.0f32)" in line, marker
            s = s.replace(line, line.replace("CubeDeformation::new(0.0f32)", f"CubeDeformation::new({amount}f32)"), 1)
            count += 1
assert count == 192
files["src/models.rs"] = s.encode()
assert hashlib.sha256(files["src/models.rs"]).hexdigest() == "d14aedf375177300903137260a691fc2c3f737d1500902fceb5c4f2d56f6ff0a"
payload = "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"
for name, value in json.loads(zlib.decompress(base64.b64decode(payload))).items():
    files[name] = value.encode("utf-8")
cat = json.loads(files["assets/jojomod/textures/gui/ability_catalog.json"])
rows = []
for sid, v in sorted(cat.items(), key=lambda q:int(q[0])):
    name = json.dumps(v["name"], ensure_ascii=False)
    ab = ", ".join(json.dumps(a["name"], ensure_ascii=False) for a in v["abilities"])
    rows.append(f"    ({int(sid)}, {name}, &[{ab}]),")
files["src/catalog.rs"] = ("pub static STANDS: &[(i32, &str, &[&str])] = &[\n" + "\n".join(rows) + "\n];\n").encode()
for lang in ("pt_br", "en_us"):
    n=f"assets/jojomod/lang/{lang}.json"
    a=json.loads(files[n])
    labels=["Menu de habilidades","Hotbar de poderes","Invocar / recolher","Ativar habilidade","Alternar ACT","Árvore de habilidades"] if lang=="pt_br" else ["Skills menu","Power hotbar","Summon / dismiss","Activate ability","Cycle ACT","Skill tree"]
    a["key.categories.jojomod"]="JoJo Astra"
    a.update({"key.jojomod."+k:v for k,v in zip(["menu","hotbar","summon","activate","act","tree"],labels)})
    files[n]=(json.dumps(a,ensure_ascii=False,indent=2)+"\n").encode()
assert len(files)==1959
digest = hashlib.sha256(b"".join(n.encode()+b"\0"+hashlib.sha256(v).digest() for n,v in sorted(files.items()))).hexdigest()
assert digest == "2a8400df5187914aac4f95133fbcc21af1acbc82389e443a1c33a7fcfb12eb9f", digest
with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name, value in sorted(files.items()):
        z.writestr(name,value)
print("All 1959 V0.12 entries match the audited local package digest.")
