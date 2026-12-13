"""Weather Report's localized weather effects. No dimension-wide weather writes."""
import json
from pathlib import Path

LABELS=["Invocar / recolher","Vendaval","Ataque do Stand","Chuva e neblina","Sensor de correntes","Descarga elétrica","Impulso de vento","Escudo de nuvens","Heavy Weather"]
EXTRA={
 (7,4):(LABELS[3],22,[(7,"slowness",5,2),(7,"weakness",5,0)]),
 (7,6):(LABELS[5],28,[(5,"glowing",2,0)]),
 (7,7):(LABELS[6],16,[(0,"speed",5,2),(0,"jump_boost",5,2),(0,"slow_falling",7,0)]),
 (7,8):(LABELS[7],24,[(0,"resistance",6,1),(0,"absorption",6,1)]),
 (7,9):(LABELS[8],45,[(8,"slowness",6,5),(8,"weakness",6,2)]),
}
def prepare(stage):
    p=stage/'src/catalog.rs'
    text=p.read_text()
    row=next(r for r in text.splitlines() if r.lstrip().startswith('(7, "Weather Report",'))
    orig=json.loads(row.split('&',1)[1].split(']),')[0]+']')
    assert len(orig)==5 and orig[4]=='Pulso de Stand'
    p.write_text(text.replace(row,row[:-3]+', '+json.dumps(LABELS[5:],ensure_ascii=False)[1:]+'),'))

def install(stage):
    base=stage/'data/jojomod/function/astra'
    def fn(name):return base/(name+'.mcfunction')
    def append(name,*lines):
        p=fn(name)
        p.write_text(p.read_text().rstrip()+'\n'+'\n'.join(lines)+'\n')
    target='@e[type=#jojomod:targets,tag=!astra_bound,distance=..5,sort=nearest,limit=1]'
    append('plus/s7_2_cast','particle minecraft:cloud ~ ~1 ~ 2 0.25 2 0.12 32 normal','playsound minecraft:entity.breeze.wind_burst player @s ~ ~ ~ 0.6 1.2')
    append('plus/s7_4_cast','scoreboard players set @s aw_rain 90','playsound minecraft:weather.rain player @s ~ ~ ~ 0.8 1')
    append('plus/s7_6_cast',f'execute at {target} run particle minecraft:electric_spark ~ ~1.5 ~ 0.2 1.2 0.2 0.1 55 normal',
           f'execute if entity {target} run damage {target} 7 minecraft:lightning_bolt by @s',
           'playsound minecraft:entity.lightning_bolt.thunder player @s ~ ~ ~ 0.35 1.4')
    append('plus/s7_7_cast','particle minecraft:cloud ~ ~0.2 ~ 0.5 0.2 0.5 0.09 14 normal')
    append('plus/s7_8_cast','scoreboard players set @s aw_cloud 120')
    append('plus/s7_9_cast','scoreboard players set @s aw_heavy 100','playsound minecraft:block.amethyst_block.chime player @s ~ ~ ~ 0.9 0.7')
    for key,lines in {
        'rain':['particle minecraft:rain ~ ~3 ~ 2.8 1.1 2.8 0.2 64 normal','particle minecraft:cloud ~ ~0.7 ~ 2.2 0.4 2.2 0.01 7 normal'],
        'cloud':['particle minecraft:cloud ~ ~1 ~ 0.58 0.43 0.58 0.005 8 normal'],
        'heavy':[]}.items():
        if key=='heavy':
            lines=[]
            for i,particle in enumerate(['flame','wax_on','happy_villager','soul_fire_flame','portal']):
                for x in [-2,-1,0,1,2]:
                    y=3.6-.30*x*x-i*.18
                    lines.append(f'particle minecraft:{particle} ~{x} ~{y:.2f} ~ 0.3 0.08 0.25 0 3 normal')
        obj='aw_'+key
        append('load',f'scoreboard objectives add {obj} dummy')
        append('tick',f'execute as @a[scores={{{obj}=1..}}] at @s run function jojomod:astra/plus/{key}_tick')
        fn('plus/'+key).write_text('\n'.join(lines)+'\n')
        fn('plus/'+key+'_tick').write_text('\n'.join([
            f'execute unless entity @s[gamemode=!spectator,scores={{jstand=7,jon=1}}] run scoreboard players set @s {obj} 0',
            *[f'execute if score @s {obj} matches {t} run function jojomod:astra/plus/{key}' for t in range(120,0,-10)],
            f'execute if score @s {obj} matches 1.. run scoreboard players remove @s {obj} 1'])+'\n')
    menu=[]
    for i,label in enumerate(LABELS,1):
        menu.append('tellraw @s '+json.dumps([{'text':f'[{i}] {label}','color':'aqua','click_event':{'action':'run_command','command':f'/trigger jselect set {i}'}}],ensure_ascii=False))
    fn('menu/stand_7').write_text('\n'.join(menu)+'\n')
    p=stage/'src/catalog.rs'
    s=p.read_text()
    row=next(r for r in s.splitlines() if r.lstrip().startswith('(7, "Weather Report",'))
    p.write_text(s.replace(row,'    (7, "Weather Report", &'+json.dumps(LABELS,ensure_ascii=False)+'),'))
    for n in [2,4]:
        p=fn(f'plus/s7_{n}_cast')
        p.write_text(p.read_text().replace(['Modo climático','Alterar clima'][n//2-1],LABELS[n-1]))
