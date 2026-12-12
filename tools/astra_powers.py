"""Server-only ability routing; catalog labels are not executable commands."""
import json
import re

def routes(catalog, models):
    for line in catalog.splitlines():
        row=re.match(r'\s*\((\d+), ".*?", &\[(.*)\]\),',line)
        if not row or int(row[1]) not in models:
            continue
        i=int(row[1])
        for slot,name in enumerate(json.loads("["+row[2]+"]"),1):
            if name=="Ataque do Stand":
                yield i,slot,"strike"
            elif name=="Restaurar energia" and i==68:
                yield i,slot,"recharge"
            elif name=="Marcar alvo" and i==66:
                yield i,slot,"mark"
            elif name=="Soco / rajada" and i==73:
                yield i,slot,"strike"

def install(root, models):
    p=root/"data/jojomod/function/astra"
    folder=p/"powers"
    folder.mkdir(exist_ok=True)
    def write(name,lines):
        (folder/(name+".mcfunction")).write_text("\n".join(lines)+"\n")
    tag=root/"data/jojomod/tags/entity_type/targets.json"
    tag.parent.mkdir(exist_ok=True,parents=True)
    enemies="zombie skeleton husk drowned stray spider cave_spider slime witch creeper pillager vindicator ravager blaze magma_cube phantom wither_skeleton".split()
    bosses="dio kira_part_four pucci diavolo kars valentine".split()
    tag.write_text(json.dumps({"replace":False,"values":["minecraft:"+n for n in enemies]+
        [{"id":"jojo_starling:boss_"+n,"required":False} for n in bosses]}))
    table=list(routes((root/"src/catalog.rs").read_text(),models))
    write("dispatch",[
        f"execute if score @s jstand matches {i} if score @s jslot matches {s} run function jojomod:astra/powers/{name}"
        for i,s,name in table]+["execute if score @s jold matches 0 run function jojomod:astra/powers/extension"])
    extension=folder/"extension.mcfunction"
    if not extension.exists():
        extension.write_text("# Server data packs may override this function. Set jold to 3 when handled.\n")
    def action(name,cost,cooldown,commands):
        write(name,[
            "scoreboard players set @s jold 3",
            'execute unless score @s jon matches 1 run tellraw @s {"text":"Invoque o Stand primeiro."}',
            'execute if score @s jon matches 1 if score @s jcdact matches 1.. run tellraw @s {"text":"Aguarde a recarga."}',
            f'execute if score @s jon matches 1 if score @s jcdact matches 0 unless score @s jenergy matches {cost}.. run tellraw @s {{"text":"Energia insuficiente."}}',
            f"execute if score @s jon matches 1 if score @s jcdact matches 0 if score @s jenergy matches {cost}.. at @s run function jojomod:astra/powers/{name}_cast"])
        write(name+"_cast",commands+[f"scoreboard players remove @s jenergy {cost}",f"scoreboard players set @s jcdact {cooldown}"])
    target="@e[type=#jojomod:targets,tag=!astra_bound,sort=nearest,limit=1"
    action("strike",6,12,[
        "scoreboard players operation #current a_owner = @s a_owner",
        "execute as @e[tag=astra_bound,distance=..6] if score @s a_owner = #current a_owner run function jojomod:astra/powers/signal",
        *[f"execute if score @s js0 matches {level} rotated ~ 0 positioned ^ ^1 ^1 if block ~ ~ ~ minecraft:air positioned ^ ^ ^1 if block ~ ~ ~ minecraft:air run damage {target},distance=..1.6] {damage} minecraft:player_attack by @s" for level,damage in (("0..3",4),("4..7",5),("8..10",6))]])
    write("signal",['data merge entity @s {CustomName:{text:"Astra · Ataque"},CustomNameVisible:0b}',"scoreboard players set @s a_flash 9"])
    action("mark",12,40,[f"effect give {target},distance=..16] minecraft:glowing 6 0 true"])
    action("recharge",0,40,["scoreboard players set @s jenergy 100"])
    a=p/"ability.mcfunction"
    hook="execute if score @s jold matches 0 run function jojomod:astra/powers/dispatch"
    marker="execute if score @s jold matches 0 run tellraw"
    old=a.read_text()
    if marker not in old:
        raise ValueError("Missing ability fallback")
    if hook not in old:
        a.write_text(old.replace(marker,hook+"\n"+marker))
    print("Astra power routes:",len(table))
