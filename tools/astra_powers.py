"""Server-only ability routing; catalog labels are not executable commands."""
import json
import re

BARRAGE = {12,14,15,18,26,27,48,67,68,69,70,73}
EXTRA = {
    (14,5):"dodge",(15,5):"dodge",(4,5):"dodge",
    (21,2):"guard",(39,2):"guard",(62,2):"guard",
    (28,3):"echo",(29,3):"echo",(30,2):"freeze",
    (52,3):"heal",(55,3):"leap",(58,3):"boost",
    (61,3):"hide",(65,3):"radar",(51,3):"mark",
    (49,3):"lift",(71,2):"haze",(67,2):"sleep",
}

def upgrade_catalog(text):
    for word in "NÃO Névoa absorção bênção climático criação direção espaço estética favorável giratórias névoa plâncton possessão proteção redução refúgio reforço regeneração restauração zíper".split():
        text=text.replace(re.sub("[^a-zA-Z]","?",word),word)
    def append(match):
        row=match[0]
        if int(match[1]) in BARRAGE and '"Barragem"' not in row:
            if row.count('", "')>=8:
                raise ValueError("No free hotbar slot")
            return row[:-3]+', "Barragem"]),'
        return row
    return re.sub(r'^ *(?:\()(\d+), .*?\]\),',append,text,flags=re.M)

def routes(catalog, models):
    for line in catalog.splitlines():
        row=re.match(r'\s*\((\d+), ".*?", &\[(.*)\]\),',line)
        if not row or int(row[1]) not in models:
            continue
        i=int(row[1])
        for slot,name in enumerate(json.loads("["+row[2]+"]"),1):
            if name=="Barragem" and i in BARRAGE:
                yield i,slot,"barrage"
            elif (i,slot) in EXTRA:
                yield i,slot,EXTRA[i,slot]
            elif name in ("Ataque do Stand","Ataque do Tusk"):
                yield i,slot,"strike"
            elif name=="Restaurar energia" and i==68:
                yield i,slot,"recharge"
            elif name=="Marcar alvo" and i in (57,60,66):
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
    catalog=root/"src/catalog.rs"
    catalog.write_text(upgrade_catalog(catalog.read_text()))
    table=list(routes(catalog.read_text(),models))
    if len({(i,s) for i,s,_ in table})!=len(table):
        raise ValueError("Overlapping hotbar assignments")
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
    for name,cost,effect,seconds,level in [
        ("guard",18,"resistance",4,1),("heal",24,"regeneration",5,1),
        ("hide",25,"invisibility",7,0),("leap",10,"jump_boost",5,2),
        ("boost",20,"haste",8,1),("dodge",16,"speed",2,3)]:
        action(name,cost,40,[f"effect give @s minecraft:{effect} {seconds} {level} true"])
    for name,cost,radius,effect,seconds,level in [
        ("echo",14,5,"weakness",4,1),("freeze",25,4,"slowness",3,6),
        ("lift",22,4,"levitation",2,1),("haze",28,5,"poison",4,0),
        ("sleep",32,6,"slowness",5,5),("radar",8,12,"glowing",3,0)]:
        action(name,cost,40,[f"effect give @e[type=#jojomod:targets,tag=!astra_bound,distance=..{radius},sort=nearest,limit=8] minecraft:{effect} {seconds} {level} true"])
    # One timer per player, no scheduled commands losing the caster or target.
    def extend(file,lines):
        path=p/(file+".mcfunction")
        text=path.read_text() if path.exists() else ""
        if lines[0] not in text.splitlines():
            path.write_text(text.rstrip()+"\n"+"\n".join(lines)+"\n")
    extend("load",["scoreboard objectives add a_rush dummy","scoreboard objectives add a_origin dummy"])
    extend("player_tick",["execute if score @s a_rush matches 1.. at @s run function jojomod:astra/powers/rush_tick"])
    action("barrage",25,40,[
        "scoreboard players operation @s a_origin = @s jstand",
        "scoreboard players operation #current a_owner = @s a_owner",
        "scoreboard players operation #current a_form = @s jstand",
        "execute as @e[tag=astra_bound,distance=..6] if score @s a_owner = #current a_owner if score @s a_form = #current a_form run function jojomod:astra/powers/rush_signal",
        "scoreboard players set @s a_rush 23"])
    write("rush_signal",['data merge entity @s {CustomName:{text:"Astra · Barragem"},CustomNameVisible:0b}',"scoreboard players set @s a_flash 24"])
    write("rush_tick",[
        "execute unless score @s jon matches 1 run scoreboard players set @s a_rush 0",
        "execute unless score @s a_origin = @s jstand run scoreboard players set @s a_rush 0",
        "execute if entity @s[gamemode=spectator] run scoreboard players set @s a_rush 0",
        *[f"execute if score @s a_rush matches {tick} rotated ~ 0 positioned ^ ^1 ^1 if block ~ ~ ~ minecraft:air positioned ^ ^ ^1 if block ~ ~ ~ minecraft:air run damage {target},distance=..1.6] {amount} minecraft:player_attack by @s" for tick,amount in [(23,3),(12,3),(1,5)]],
        "execute if score @s a_rush matches 1.. run scoreboard players remove @s a_rush 1"])
    a=p/"ability.mcfunction"
    hook="execute if score @s jold matches 0 run function jojomod:astra/powers/dispatch"
    marker="execute if score @s jold matches 0 run tellraw"
    old=a.read_text()
    if marker not in old:
        raise ValueError("Missing ability fallback")
    if hook not in old:
        a.write_text(old.replace(marker,hook+"\n"+marker))
    print("Astra power routes:",len(table))
