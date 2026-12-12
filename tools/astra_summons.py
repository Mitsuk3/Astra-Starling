"""Build server functions from the audited catalog, never from client input."""
import re

def mapping(catalog, bindings):
    available = {b["entity"].split(":")[1] for b in bindings if b["kind"] == "stand"}
    aliases = {5:"ger", 13:"cmoon"}
    result = {}
    for i, name in re.findall(r'^\s*\((\d+), "([^"]+)"', catalog, re.M):
        i = int(i)
        key = aliases.get(i, re.sub(r'[^a-z0-9]+','_',name.lower().replace("'","").replace("&","and")).strip("_"))
        if key in available and i not in (11,46,59):
            result[i] = key
    return result

def install(root, bindings):
    models = mapping((root/"src/catalog.rs").read_text(),bindings)
    if len(models)!=68 or len(set(models.values()))!=68:
        raise ValueError(f"Unexpected summon coverage: {models.keys()}")
    base = root/"data/jojomod/function/astra"
    folder = base/"physical"
    folder.mkdir(exist_ok=True)
    def write(name, lines):
        (folder/(name+".mcfunction")).write_text("\n".join(lines)+"\n")
    def append(name, lines):
        p=base/(name+".mcfunction")
        old=p.read_text().rstrip()
        if lines[0] not in old.splitlines():
            p.write_text(old+"\n"+"\n".join(lines)+"\n")
    append("load",["scoreboard objectives add "+n+" dummy" for n in ("a_owner","a_form","a_live","a_retry","a_flash")])
    # Server functions run serially. Snapshot one owner per invocation. No nearest-player lookup.
    write("bind",[
        'data merge entity @s {NoAI:1b,NoGravity:1b,Silent:1b,Invulnerable:1b,PersistenceRequired:1b,CanPickUpLoot:0b,DeathLootTable:"minecraft:empty"}',
        'tag @s add astra_bound',
        'scoreboard players operation @s a_owner = #current a_owner',
        'scoreboard players operation @s a_form = #current a_form',
        'scoreboard players set @s a_live 1',
        'scoreboard players set #found a_live 1'])
    write("candidate",['execute if score #found a_live matches 0 run function jojomod:astra/physical/follow'])
    write("follow",[
        'execute if score @s a_flash matches 1 run data remove entity @s CustomName',
        'execute if score @s a_flash matches 1.. run scoreboard players remove @s a_flash 1',
        'tp @s ^0.85 ^0.2 ^-0.85 ~ ~',
        'scoreboard players set @s a_live 1',
        'scoreboard players set #found a_live 1'])
    write("spawn",[
        'scoreboard players set @s a_retry 40',
        *[f'execute if score @s jstand matches {i} positioned ^0.85 ^0.2 ^-0.85 summon jojo_starling:{key} run function jojomod:astra/physical/bind' for i,key in sorted(models.items())]])
    write("owner",[
        'execute unless score @s a_owner matches 1.. run scoreboard players add #next a_owner 1',
        'execute unless score @s a_owner matches 1.. run scoreboard players operation @s a_owner = #next a_owner',
        'scoreboard players operation #current a_owner = @s a_owner',
        'scoreboard players operation #current a_form = @s jstand',
        'scoreboard players set #found a_live 0',
        'execute rotated ~ 0 as @e[tag=astra_bound,distance=..64] if score @s a_owner = #current a_owner if score @s a_form = #current a_form run function jojomod:astra/physical/candidate',
        'execute if score #found a_live matches 1 run scoreboard players set @s a_retry 0',
        'execute if score @s a_retry matches 1.. run scoreboard players remove @s a_retry 1',
        'execute if score #found a_live matches 0 unless score @s a_retry matches 1.. rotated ~ 0 run function jojomod:astra/physical/spawn'])
    append("tick",[
        'scoreboard players set @e[tag=astra_bound] a_live 0',
        'execute as @a[scores={jon=1},gamemode=!spectator] at @s run function jojomod:astra/physical/owner',
        'kill @e[tag=astra_bound,scores={a_live=0}]'])
    p=base/"summon.mcfunction"
    p.write_text(p.read_text().replace('Estado de invocação atualizado; entidade 3D ainda não portada.','Estado de invocação atualizado.'))
    print(f"Astra: {len(models)} owner-bound summon routes")
