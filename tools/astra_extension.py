"""Export a reloadable extension for the 1009 server dispatch hook."""
import argparse
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

# Only explicit labels from the integrated catalog can resolve to an action.
FIELDS = {
    14: "Parar / retomar tempo", 15: "Parar / retomar tempo",
    69: "Pausa temporal local", 70: "Pausa temporal local"
}
# Label, cost, cooldown in ticks, effects (recipient radius or self, name, seconds, amplifier).
SKILLS = {
    (1,4): ("Epitaph", 20, 40, [(10,"glowing",4,0),(0,"speed",3,1)]),
    (4,2): ("Acelerar o tempo", 30, 40, [(0,"speed",6,3),(0,"haste",6,1)]),
    (10,2): ("Modo névoa", 28, 40, [(5,"poison",4,0),(5,"weakness",4,0)]),
    (13,4): ("Inversao gravitacional", 22, 40, [(4,"levitation",2,1)]),
    (13,6): ("Pressao gravitacional", 24, 40, [(5,"slowness",4,4),(5,"weakness",3,1)]),
    (20,2): ("Modo mofo", 25, 40, [(6,"poison",5,0)]),
    (22,2): ("Modo envelhecimento", 24, 40, [(5,"slowness",5,1),(5,"weakness",5,1)]),
    (33,2): ("Alternar escudo de areia", 25, 40, [(0,"absorption",6,1)]),
    (34,2): ("Alternar gelo intenso", 25, 40, [(4,"slowness",3,7)]),
    (36,3): ("Ferro / invisibilidade", 22, 40, [(0,"invisibility",5,0)]),
    (38,2): ("Alternar regeneração", 24, 40, [(0,"regeneration",5,1)]),
    (53,2): ("Sombra", 20, 40, [(0,"invisibility",4,0),(0,"speed",3,0)]),
    (73,2): ("Chuva pesada", 24, 40, [(6,"slowness",3,2),(6,"weakness",3,1)]),
}

def target(radius):
    return f"@e[type=#jojomod:targets,tag=!astra_bound,distance=..{radius},sort=nearest,limit=12]"

def build(stage):
    base=stage/"data/jojomod/function/astra"
    if "powers/extension" not in (base/"powers/dispatch.mcfunction").read_text():
        raise ValueError("Missing server extension hook")
    reserved=set()
    for f in ("ability","powers/dispatch"):
        reserved.update((int(i),int(s)) for i,s in re.findall(
            r"jstand matches (\d+) if score @s jslot matches (\d+)",(base/(f+".mcfunction")).read_text()))
    catalog={}
    for i,name,labels in re.findall(r'\((\d+), "(.*?)", &\[(.*?)\]\),',(stage/"src/catalog.rs").read_text()):
        for slot,label in enumerate(json.loads("["+labels+"]"),1):
            catalog[int(i),slot]=(name,label)
    data={}
    def fn(name,*lines):
        data["data/astraplus/function/"+name+".mcfunction"]=("\n".join(lines)+"\n").encode()
    def obj(name,value):
        data[name]=json.dumps(value,ensure_ascii=False,separators=(",",":")).encode()
    obj("pack.mcmeta",{"pack":{"description":"Astra • Poderes locais • 1009","min_format":[121,0],"max_format":[121,0]}})
    for name in ("load","tick"):
        obj(f"data/minecraft/tags/function/{name}.json",{"values":["astraplus:"+name]})
    fn("load","scoreboard objectives add ap_remaining dummy","scoreboard objectives add ap_form dummy","scoreboard objectives add ap_wait dummy")
    fn("tick","scoreboard players remove @a[scores={ap_wait=1..}] ap_wait 1",
       "execute as @a[scores={ap_remaining=1..}] at @s run function astraplus:field_tick")
    fn("field_tick",
        "execute unless score @s ap_form = @s jstand run scoreboard players set @s ap_remaining 0",
        "execute unless score @s jon matches 1 run scoreboard players set @s ap_remaining 0",
        "execute if entity @s[gamemode=spectator] run scoreboard players set @s ap_remaining 0",
        *[f"execute if score @s ap_remaining matches {t} run function astraplus:field_pulse" for t in range(80,19,-10)],
        "execute if score @s ap_remaining matches 1 run function astraplus:end",
        "execute if score @s ap_remaining matches 1.. run scoreboard players remove @s ap_remaining 1")
    fn("field_pulse",
        f"effect give {target(7)} minecraft:slowness 1 8 true",
        f"effect give {target(7)} minecraft:weakness 1 8 true",
        "particle minecraft:end_rod ~ ~1 ~ 2 0.4 2 0.01 18 normal")
    fn("end","scoreboard players set @s ap_remaining 0",
        'title @s actionbar {"text":"O tempo voltou a correr","color":"aqua"}',
        "playsound minecraft:block.amethyst_block.chime player @s ~ ~ ~ 0.6 1.4")
    def spell(name,cost,cd,lines):
        fn(name,"scoreboard players set @s jold 3",
            'execute unless score @s jon matches 1 run tellraw @s {"text":"Invoque o Stand primeiro."}',
            'execute if score @s jon matches 1 if score @s jcdact matches 1.. run tellraw @s {"text":"Aguarde a recarga."}',
            f'execute if score @s jon matches 1 if score @s jcdact matches 0 unless score @s jenergy matches {cost}.. run tellraw @s {{"text":"Energia insuficiente."}}',
            *(['execute if score @s ap_wait matches 1.. run tellraw @s {"text":"Pausa temporal em recarga."}'] if cd>40 else []),
            f"execute {'unless score @s ap_wait matches 1.. ' if cd>40 else ''}if score @s jon matches 1 if score @s jcdact matches 0 if score @s jenergy matches {cost}.. run function astraplus:{name}_cast")
        fn(name+"_cast",f"scoreboard players remove @s jenergy {cost}",f"scoreboard players set @s jcdact {min(40,cd)}",
           *([f"scoreboard players set @s ap_wait {cd}"] if cd>40 else []),*lines)
    spell("start",40,200,["scoreboard players operation @s ap_form = @s jstand",
        "scoreboard players set @s ap_remaining 80",
        'title @s actionbar {"text":"Pausa local • 4 s","color":"gold"}',
        "playsound minecraft:block.beacon.activate player @s ~ ~ ~ 0.6 0.75"])
    fn("field","scoreboard players set @s jold 3",
       "execute if score @s ap_remaining matches 1.. run scoreboard players set @s jold 4",
       "execute if score @s jold matches 4 run function astraplus:end",
       "execute if score @s jold matches 3 run function astraplus:start",
       "scoreboard players set @s jold 3")
    spell("pulse",10,40,[f"effect give {target(6)} minecraft:glowing 3 0 true",
        "particle minecraft:enchant ~ ~1 ~ 1.4 0.4 1.4 0.15 32 normal",
        "playsound minecraft:block.note_block.chime player @s ~ ~ ~ 0.6 1.2"])
    routes={}
    def register(key,label,action):
        if key in reserved or key in routes or key[1]==1 or catalog[key][1]!=label:
            raise ValueError(f"Unexpected slot {key}: {label}")
        routes[key]=action
    for i,label in FIELDS.items():
        register((i,2),label,"field")
    for key,(label,cost,cd,effects) in SKILLS.items():
        name="s%d_%d"%key
        register(key,label,name)
        spell(name,cost,cd,[f"effect give {target(radius) if radius else '@s'} minecraft:{effect} {duration} {amp} true"
                            for radius,effect,duration,amp in effects]+[
            'title @s actionbar '+json.dumps({"text":label,"color":"light_purple"},ensure_ascii=False)])
    for key,(_,label) in catalog.items():
        if label in ("Pulso de Stand","Pulso") and key[0] not in (9,11,31,46,59):
            register(key,label,"pulse")
    data["data/jojomod/function/astra/powers/extension.mcfunction"]=("\n".join(
        f"execute if score @s jstand matches {i} if score @s jslot matches {slot} unless entity @s[gamemode=spectator] at @s run function astraplus:{name}"
        for (i,slot),name in sorted(routes.items()))+"\n").encode()
    return data,routes

def export(stage,path):
    data,routes=build(stage)
    with ZipFile(path,"w") as out:
        for k,v in sorted(data.items()):
            out.writestr(ZipInfo(k),v,compress_type=ZIP_DEFLATED)
    print("Extra slots:",len(routes),"including",list(routes.values()).count("pulse"),"pulses")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",type=Path)
    p.add_argument("path",type=Path)
    args=p.parse_args()
    export(args.stage,args.path)
