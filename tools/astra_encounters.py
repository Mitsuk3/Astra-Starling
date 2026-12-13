"""Build the optional server data pack for the registered JoJo entities (26.3)."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json
import argparse

# Cooldown is measured in half seconds. Each action is resolved at its own boss.
BOSSES = {
    "dio": (15, "DIO • O tempo desacelera", ("foe","slowness",2,4)),
    "diavolo": (12, "Diavolo • Epitáfio", ("self","invisibility",2,0)),
    "kars": (18, "Kars • Regeneração", ("self","regeneration",4,1)),
    "kira_part_four": (16, "Kira • Marca da perseguição", ("foe","glowing",6,0)),
    "pucci": (14, "Pucci • Aceleração", ("self","speed",4,2)),
    "valentine": (20, "Valentine • Barreira dimensional", ("self","resistance",4,2)),
}
NPCS = ("mca_female","mca_male")
PLAYER = "@a[gamemode=!creative,gamemode=!spectator,distance=..10,sort=nearest,limit=1]"
NEAR = "@e[type=#astra:residents,distance=..4,limit=1,sort=nearest]"

def make():
    data={}
    def obj(key,value):
        data[key]=json.dumps(value,ensure_ascii=False,separators=(",",":")).encode()
    def fn(key,*lines):
        data["data/astra/function/"+key+".mcfunction"]=("\n".join(lines)+"\n").encode()
    obj("pack.mcmeta",{"pack":{"description":"Astra • Encontros e moradores","min_format":[121,0],"max_format":[121,0]}})
    for name in ("load","tick"):
        obj(f"data/minecraft/tags/function/{name}.json",{"values":["astra:"+name]})
    for name,ids in (("residents",NPCS),("bosses",["boss_"+k for k in BOSSES])):
        obj(f"data/astra/tags/entity_type/{name}.json",{"values":["jojo_starling:"+k for k in ids]})
    fn("load",*["scoreboard objectives add "+k+" dummy" for k in ("a_clock","a_delay","a_friend","a_wait")],
       "scoreboard objectives add a_talk trigger","scoreboard players set #pulse a_clock 0")
    fn("tick","scoreboard players add #pulse a_clock 1",
       "execute if score #pulse a_clock matches 10.. run function astra:pulse")
    # Scan each loaded entity once per pulse, even if multiple players are nearby.
    fn("pulse","scoreboard players set #pulse a_clock 0",
       "execute as @e[type=#astra:bosses] at @s run function astra:boss",
       "execute as @e[type=#astra:residents] at @s if entity @e[type=#astra:bosses,distance=..8] run effect give @s minecraft:speed 2 1 true",
       "execute as @a at @s run function astra:player")
    fn("boss","execute if score @s a_delay matches 1.. run scoreboard players remove @s a_delay 1",
       f"execute unless score @s a_delay matches 1.. if entity {PLAYER} run function astra:warn")
    fn("warn",*[f"execute if entity @s[type=jojo_starling:boss_{k}] run function astra:boss/{k}" for k in BOSSES])
    for k,(timer,label,(subject,effect,seconds,strength)) in BOSSES.items():
        target=PLAYER if subject=="foe" else "@s"
        fn(f"boss/{k}",f"scoreboard players set @s a_delay {timer}",
           f'title {PLAYER} actionbar '+json.dumps({"text":label,"color":"gold"},ensure_ascii=False),
           f"effect give {target} minecraft:{effect} {seconds} {strength} true")
    fn("player","scoreboard players add @s a_friend 0",
       "execute if score @s a_wait matches 1.. run scoreboard players remove @s a_wait 1",
       "execute if score @s a_talk matches 1.. run function astra:talk",
       "scoreboard players set @s a_talk 0","scoreboard players enable @s a_talk")
    fn("talk",
       f'execute unless entity {NEAR} run tellraw @s {{"text":"Aproxime-se de um morador.","color":"gray"}}',
       f"execute if entity {NEAR} run function astra:near")
    fn("near",
       'execute if score @s a_wait matches 1.. run tellraw @s {"text":"Volte daqui a pouco. Estou de olho na estrada."}',
       'execute unless score @s a_wait matches 1.. run function astra:visit')
    fn("visit","scoreboard players set @s a_wait 60",
       "execute if score @s a_friend matches ..9 run scoreboard players add @s a_friend 1",
       'execute if score @s a_friend matches 1..2 run tellraw @s {"text":"Bem-vindo! Se vir uma marca dourada, procure abrigo."}',
       'execute if score @s a_friend matches 3.. run tellraw @s {"text":"Que bom te ver! Descanse um pouco antes de seguir."}',
       "execute if score @s a_friend matches 3.. run effect give @s minecraft:regeneration 3 0 true",
       'execute if entity @e[type=#astra:bosses,distance=..20] run tellraw @s {"text":"Cuidado, há um chefe por perto!","color":"red"}',
       'tellraw @s [{"text":"Amizade com a comunidade • ","color":"aqua"},{"score":{"name":"@s","objective":"a_friend"}},{"text":"/10"}]')
    return data

def export(path,stage=None):
    data=make()
    if stage:
        for tag in ("bosses","residents"):
            for kind in json.loads(data[f"data/astra/tags/entity_type/{tag}.json"])["values"]:
                if not (stage/"data/jojo_starling/sunrise/entity_type"/(kind.split(":")[1]+".json")).is_file():
                    raise ValueError("Missing entity "+kind)
    with ZipFile(path,"w") as out:
        for k,v in sorted(data.items()):
            out.writestr(ZipInfo(k),v,compress_type=ZIP_DEFLATED)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("path",type=Path)
    parser.add_argument("--stage",type=Path)
    args=parser.parse_args()
    export(args.path,args.stage)

