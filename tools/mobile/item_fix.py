"""Fix built-in item icon references and add an explicit server-side acquisition route."""
import json
from pathlib import Path

RELICS=[('heart',2),('left_arm',24),('right_arm',64),('eyes',0),('spine',37),('ribcage',21),('ears',65),('legs',0),('skull',0)]
ITEMS=['stand_arrow','requiem_arrow','stand_remover']+['corpse_'+n for n,_ in RELICS]

def icons(stage):
    assets=stage/'assets'
    atlas=assets/'minecraft/atlases/blocks.json'
    data=json.loads(atlas.read_text()) if atlas.exists() else {'sources':[]}
    added=0
    missing=[]
    for path in sorted(assets.glob('*/models/item/**/*.json')):
        obj=json.loads(path.read_text())
        changed=False
        for key,ref in obj.get('textures',{}).items():
            if not isinstance(ref,str) or ref.startswith('#') or ':' not in ref: continue
            ns,loc=ref.split(':',1)
            if ns=='minecraft': continue
            source=assets/ns/'textures'/(loc+'.png')
            if loc.startswith('items/'):
                new='item/'+loc[6:]
                target=assets/ns/'textures'/(new+'.png')
                if source.is_file() and not target.exists():
                    target.parent.mkdir(parents=True,exist_ok=True)
                    target.write_bytes(source.read_bytes())
                if target.is_file():
                    obj['textures'][key]=ns+':'+new
                    changed=True
                    loc=new
                    source=target
            if not source.is_file():
                other=('items/'+loc[5:]) if loc.startswith('item/') else ''
                alt=assets/ns/'textures'/(other+'.png')
                if other and alt.is_file():
                    source.parent.mkdir(parents=True,exist_ok=True)
                    source.write_bytes(alt.read_bytes())
                else:
                    missing.append(str(path.relative_to(stage))+': '+ref)
                    continue
            row={'type':'single','resource':ns+':'+loc}
            if row not in data['sources']:
                data['sources'].append(row)
                added+=1
        if changed:
            path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    atlas.parent.mkdir(parents=True,exist_ok=True)
    atlas.write_text(json.dumps(data,indent=2)+'\n')
    print('Astra icon atlas: added',added,'missing texture refs',len(missing))
    for m in missing: print('Astra missing:',m)

def install(stage):
    icons(stage)
    root=stage/'data/jojomod'
    base=root/'function/astra'
    def put(name, lines):
        path=base/(name+'.mcfunction')
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text('\n'.join(lines)+'\n')
    def append(name, lines):
        path=base/(name+'.mcfunction')
        path.write_text(path.read_text().rstrip()+'\n'+'\n'.join(lines)+'\n')
    # Use a dedicated prefix to avoid collisions with older experimental datapacks.
    scores=['aui_hand','aui_item','aui_ok','aui_paid','aui_count','aui_lock']+['aui_r'+str(i) for i in range(9)]
    append('load',['scoreboard objectives add juse trigger']+['scoreboard objectives add '+s+' dummy' for s in scores])
    append('init_player',['scoreboard players add @s juse 0']+['scoreboard players add @s '+s+' 0' for s in scores])
    append('player_tick',['execute if score @s aui_lock matches 1.. run scoreboard players remove @s aui_lock 1','execute if score @s juse matches 1.. if score @s aui_lock matches 0 unless entity @s[gamemode=spectator] run function jojomod:astra/item_use/held','scoreboard players set @s juse 0','scoreboard players enable @s juse'])
    m=root/'item_modifier/astra/aui_decrement.json'
    m.parent.mkdir(parents=True,exist_ok=True)
    m.write_text(json.dumps({'function':'minecraft:set_count','count':-1,'add':True}))
    lines=['scoreboard players set @s aui_item 0','scoreboard players set @s aui_hand 0']
    for i,name in enumerate(ITEMS,1):
        lines.append(f'execute if items entity @s weapon.mainhand jojomod:{name} run scoreboard players set @s aui_item {i}')
    for i,name in enumerate(ITEMS,1):
        lines.append(f'execute if score @s aui_item matches 0 if items entity @s weapon.offhand jojomod:{name} run scoreboard players set @s aui_hand 1')
        lines.append(f'execute if score @s aui_item matches 0 if items entity @s weapon.offhand jojomod:{name} run scoreboard players set @s aui_item {i}')
    for i,name in enumerate(ITEMS,1):
        lines.append(f'execute if score @s aui_item matches {i} run function jojomod:astra/item_use/{name}')
    lines.append('execute if score @s aui_item matches 0 run tellraw @s {"text":"Segure uma flecha ou relíquia na mão.","color":"yellow"}')
    put('item_use/held',lines)
    put('item_use/reset',['scoreboard players set @s jon 0','scoreboard players set @s jdeliv 0','scoreboard players set @s jslot 0','scoreboard players set @s jcdact 0','function jojomod:astra/act_sync'])
    for i,name in enumerate(ITEMS):
        if i==0:
            checks=['execute if score @s jstand matches 0 run scoreboard players set @s aui_ok 1','execute if score @s jstand matches 3 run scoreboard players set @s aui_ok 1']
            action=['function jojomod:astra/stand_arrow']
        elif i==1:
            checks=['execute if score @s jstand matches 3 run scoreboard players set @s aui_ok 1','execute if score @s jstand matches 16 run scoreboard players set @s aui_ok 1']
            action=['execute if score @s jstand matches 3 run scoreboard players set @s jstand 5','execute if score @s jstand matches 16 run scoreboard players set @s jstand 67','function jojomod:astra/item_use/reset','function jojomod:astra/stand_name']
        elif i==2:
            checks=['execute if score @s jstand matches 1.. run scoreboard players set @s aui_ok 1']
            action=['function jojomod:astra/stand_remover']
        else:
            j=i-3
            _,stand=RELICS[j]
            checks=[f'execute if score @s aui_r{j} matches 0 run scoreboard players set @s aui_ok 1']
            action=[f'scoreboard players set @s aui_r{j} 1']
            if stand:
                action+=['scoreboard players operation @s jold = @s jstand',f'execute if score @s jstand matches 0 run scoreboard players set @s jstand {stand}','execute unless score @s jold = @s jstand run function jojomod:astra/item_use/reset']
            action+=['function jojomod:astra/item_use/relic_progress']
        lines=['scoreboard players set @s aui_ok 0','scoreboard players set @s aui_paid 0']+checks
        lines+=['execute if score @s aui_ok matches 0 run tellraw @s {"text":"Item preservado: aquisição ou evolução indisponível.","color":"yellow"}']
        for h,slot in enumerate(['weapon.mainhand','weapon.offhand']):
            prefix=f'execute if score @s aui_ok matches 1 if score @s aui_hand matches {h} if items entity @s {slot} jojomod:{name}'
            lines += [prefix+' if entity @s[gamemode=creative] run scoreboard players set @s aui_paid 1',
                      prefix+f' unless entity @s[gamemode=creative] store success score @s aui_paid run item modify entity @s {slot} jojomod:astra/aui_decrement']
        lines+=['execute if score @s aui_paid matches 1.. run scoreboard players set @s aui_lock 10','execute if score @s aui_paid matches 1.. run function jojomod:astra/item_use/apply_'+name]
        put('item_use/'+name,lines)
        put('item_use/apply_'+name,action)
    lines=['scoreboard players set @s aui_count 0']+[f'scoreboard players operation @s aui_count += @s aui_r{i}' for i in range(9)]
    lines+=['scoreboard players operation @s jold = @s jstand','execute if score @s jstand matches 24..26 if score @s aui_count matches 6.. run scoreboard players set @s jstand 27','execute if score @s jstand matches 24..25 if score @s aui_count matches 4.. run scoreboard players set @s jstand 26','execute if score @s jstand matches 24 if score @s aui_count matches 2.. run scoreboard players set @s jstand 25','execute unless score @s jold = @s jstand run function jojomod:astra/item_use/reset','function jojomod:astra/stand_name']
    put('item_use/relic_progress',lines)
    for n in ('stand_arrow','stand_remover','stand_name','act_sync'):
        if not (base/(n+'.mcfunction')).is_file(): raise ValueError('Missing base function '+n)
    print('Astra item-use: 12 held-item routes; creative preserves items.')
