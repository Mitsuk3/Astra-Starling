"""Disposable offline emulator only. Not shipped in the APK or player packs."""
import json
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED

FORMS=[(5,"ger","Gold Experience Requiem"),(3,"gold_experience","Gold Experience"),(15,"star_platinum","Star Platinum"),(14,"the_world","The World"),(1,"king_crimson","King Crimson")]
def build(directory, weather=False):
    directory=Path(directory)/"sunrise-mods"
    directory.mkdir(parents=True,exist_ok=True)
    with ZipFile(directory/"astraqa.smod","w",ZIP_DEFLATED) as z:
        z.writestr("sunrise-mod.toml",'''id = "astraqa"
name = "Astra offline QA"
version = "1.0.0"
side = "both"
api = "0.2"
capabilities = ["registries"]
''')
        def fn(name,lines):
            z.writestr("data/astraqa/function/"+name+".mcfunction","\n".join(lines)+"\n")
        for name in ["load","tick"]:
            z.writestr("data/minecraft/tags/function/"+name+".json",json.dumps({"values":["astraqa:"+name]}))
        fn("load",["scoreboard objectives add qa_time dummy"])
        fn("tick",["execute as @a at @s run function astraqa:player"])
        if not weather:fn("start",["time set noon","gamemode creative @s","weather clear",
            "fill ~-6 ~3 ~-6 ~6 ~3 ~7 minecraft:smooth_stone",
            "fill ~-6 ~4 ~-6 ~6 ~10 ~7 minecraft:air",
            "tp @s ~ ~4 ~ 0 9","scoreboard players set @s jstand 5",
            "scoreboard players set @s jsummon 1"])
        lines=["scoreboard players add @s qa_time 1",
               "execute if score @s qa_time matches 40 run function astraqa:start",
               "execute if score @s qa_time matches 600.. run scoreboard players set @s qa_time 100"]
        for i,(stand,key,label) in enumerate(FORMS):
            start=100+i*100
            lines.extend([f"execute if score @s qa_time matches {start} run scoreboard players set @s jstand {stand}",
                f'execute if score @s qa_time matches {start+5}..{start+99} if entity @e[type=jojo_starling:{key},tag=astra_bound,distance=..5] run title @s actionbar {{"text":"{label} • invocado","color":"gold"}}'])
            # For front-facing inspection, move only the summoned Stand during the full cycle.
            lines.append(f"execute if score @s qa_time matches {start}..{start+99} run tp @e[type=jojo_starling:{key},tag=astra_bound,distance=..5,limit=1] ~ ~0.06 ~2.85 180 0")
        if weather:
            # Separate input test on the same temporary platform, with the actual menu.
            fn("start",["time set noon","gamemode creative @s","weather clear",
                "fill ~-6 ~3 ~-6 ~6 ~3 ~7 minecraft:smooth_stone",
                "fill ~-6 ~4 ~-6 ~6 ~10 ~7 minecraft:air",
                "tp @s ~ ~4 ~ 0 9","scoreboard players set @s jstand 7",
                "scoreboard players set @s jpoints 10","scoreboard players set @s jsummon 1"])
            lines=lines[:2]+["execute if score @s qa_time matches 45.. run tp @e[type=jojo_starling:weather_report,tag=astra_bound,distance=..5,limit=1] ~ ~0.06 ~3.3 180 0",
                # Heavy Weather particles form directly overhead. Point the QA camera
                # up during the cast and return to the front view afterwards.
                "execute if score @s aw_heavy matches 55..100 run tp @s ~ ~ ~ 0 -78",
                "execute if score @s aw_heavy matches 30..50 run tp @s ~ ~ ~ 0 9"]
        fn("player",lines)

if __name__=="__main__":
    import sys
    build("qa-instance", "--weather" in sys.argv)
