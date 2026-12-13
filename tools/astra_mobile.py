"""Install the touch HUD, menu and authoritative ability routes into the staged APK."""
from pathlib import Path
import re, json, shutil, sys
import astra_extension

HERE=Path(__file__).parent/'mobile'

# Short-duration powers with explicit effects. The catalog retains the original names.
EXTRA={
 (1,2):("Fase • evasão",32,[(0,"invisibility",3,0),(0,"speed",3,2)]),
 (2,2):("Véu dimensional",26,[(0,"invisibility",4,0),(0,"resistance",4,1)]),
 (3,2):("Criação de vida",24,[(0,"regeneration",5,1),(0,"absorption",6,0)]),
 (5,2):("Verdade • proteção",32,[(0,"resistance",4,2),(6,"weakness",4,2)]),
 (5,4):("Restaurar vida",25,[(0,"regeneration",5,2)]),
 (5,5):("Elevação breve",22,[(0,"levitation",1,1),(0,"slow_falling",6,0)]),
 (7,2):("Vendaval",18,[(6,"levitation",1,1),(6,"slowness",3,1)]),
 (13,2):("Gravidade",18,[(0,"jump_boost",6,2),(0,"slow_falling",7,0)]),
 (16,2):("Armadura",20,[(0,"resistance",5,1)]),
 (17,2):("Manto de fogo",15,[(0,"fire_resistance",12,0)]),
 (19,3):("Esmeraldas",24,[(6,"poison",4,1),(6,"slowness",4,1)]),
 (23,4):("Disfarce",22,[(0,"invisibility",6,0)]),
 (30,4):("Barreira",18,[(0,"absorption",8,1)]),
 (33,3):("Cortina de areia",22,[(5,"slowness",4,2),(5,"weakness",4,1)]),
 (35,2):("Proteção solar",16,[(0,"fire_resistance",12,0)]),
 (36,2):("Reforço de ferro",24,[(0,"resistance",5,1)]),
 (40,3):("Bênção",20,[(0,"luck",10,1),(0,"absorption",5,0)]),
 (47,2):("Névoa",20,[(0,"invisibility",4,0),(5,"slowness",3,1)]),
 (48,3):("Bolha",22,[(5,"levitation",2,0),(5,"weakness",3,0)]),
 (54,3):("Impacto",24,[(4,"weakness",5,2),(4,"slowness",2,3)]),
 (56,3):("Toxina",22,[(7,"poison",4,1)]),
 (63,3):("Impulso",16,[(0,"speed",5,2),(0,"jump_boost",5,1)]),
 (65,2):("Conselho",15,[(0,"luck",12,1)]),
 (73,4):("Downpour",24,[(7,"slowness",5,2),(7,"weakness",5,1)]),
}

from mobile import weather_powers
EXTRA.update(weather_powers.EXTRA)

def attach(root):
    api=root/'crates/sunrise-mod-vocab/src'
    shutil.copyfile(HERE/'astra_touch.rs',api/'astra_touch.rs')
    with (api/'lib.rs').open('a') as f:f.write('\n#[doc(hidden)] pub mod astra_touch;\n')
    touch=root/'crates/sunrise-client-gameplay/src/game/starling/touch/mod.rs'
    code=touch.read_text()
    needle='        let p = [t.location.x as f32, t.location.y as f32];\n        if t.phase == TouchPhase::Started {'
    assert code.count(needle)==1
    touch.write_text(code.replace(needle,'''        let p = [t.location.x as f32, t.location.y as f32];
        let [sx,sy]=self.touch_size();
        let astra_point=[p[0]/sx as f32,p[1]/sy as f32];
        let astra_playing=self.touch_playing() && self.touch_shown() &&
            self.client.touch.editor.is_none() && astra_point[1]<0.88;
        #[cfg(target_os = "android")]
        let astra_playing=astra_playing &&
            (!self.mobile_controls_enabled() ||
                (self.client.mobile.controls.editor.is_none() &&
                 !self.client.mobile.ui.floating_menu &&
                 !self.client.mobile.controls.control_at_point(astra_point)));
        if mod_api::astra_touch::input(t.id,t.phase==TouchPhase::Started,
            matches!(t.phase,TouchPhase::Ended|TouchPhase::Cancelled),
            astra_point,astra_playing) {
            return true
        }
        if t.phase == TouchPhase::Started {'''))

def install(stage):
    weather_powers.prepare(stage)
    base=stage/'data/jojomod/function/astra'
    def file(name):return base/(name+'.mcfunction')
    def append(name,line):
        p=file(name)
        p.write_text(p.read_text().rstrip()+'\n'+line+'\n')
    source=(stage/'src/catalog.rs').read_text()
    catalog={int(i):json.loads('['+labels+']') for i,labels in re.findall(r'\((\d+), ".*?", &\[(.*?)\]\),',source)}
    assert len(catalog)==73
    skills=astra_extension.SKILLS
    try:
        astra_extension.SKILLS={**skills,**{key:(catalog[key[0]][key[1]-1],cost,40,fx) for key,(_,cost,fx) in EXTRA.items()}}
        data,routes=astra_extension.build(stage)
    finally:astra_extension.SKILLS=skills
    assert len(routes)==85+len(EXTRA)
    # Keep the extension hook available to old data packs without double dispatch.
    for path,raw in data.items():
        if not path.endswith('.mcfunction'):continue
        dest=base/'plus'/Path(path).name
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(raw.decode().replace('astraplus:','jojomod:astra/plus/'))
    for name in ['load','tick']:append(name,'function jojomod:astra/plus/'+name)
    dispatch=file('powers/dispatch')
    token='execute if score @s jold matches 0 run function jojomod:astra/powers/extension'
    assert dispatch.read_text().count(token)==1
    dispatch.write_text(dispatch.read_text().replace(token,token.replace('powers/extension','plus/extension')+'\n'+token))
    enabled=set(routes)
    for name in ['powers/dispatch','ability']:
        enabled.update((int(i),int(n)) for i,n in re.findall(r'jstand matches (\d+) if score @s jslot matches (\d+)',file(name).read_text()))
    assert len(enabled)==61+len(routes)+5
    lines=['pub fn slots(id:i32)->&\'static [i32]{match id{']
    for i,labels in catalog.items():
        nums=[1]+[slot for slot in range(2,len(labels)+1) if (i,slot) in enabled]
        assert all(n<=9 for n in nums)
        lines.append(f'{i}=>&{nums},')
    lines.append('_=>&[]}}')
    for (i,n),(label,_,_) in EXTRA.items():
        old=catalog[i][n-1]
        row=next(a for a in source.splitlines() if a.strip().startswith(f'({i}, "'))
        source=source.replace(row,row.replace(json.dumps(old,ensure_ascii=False),json.dumps(label,ensure_ascii=False)))
    (stage/'src/catalog.rs').write_text(source)
    (stage/'src/ready.rs').write_text('\n'.join(lines)+'\n')
    # All levels come from the server, including after a purchase.
    status=json.loads(file('status').read_text().split('tellraw @s ')[1])
    for i in range(6):status.extend([{'text':','},{'score':{'name':'@s','objective':f'js{i}'}}])
    file('status').write_text('tellraw @s '+json.dumps(status,separators=(',',':'))+'\n')
    file('bar').write_text('execute unless score @s jslot matches 1..9 run scoreboard players set @s jslot 1\n'+file('bar').read_text())
    weather_powers.install(stage)
    from mobile.item_fix import install as install_items
    install_items(stage)
    p=stage/'src/gameplay.rs'
    s=p.read_text().split('pub fn draw(')[0]
    # Screen.isInputCaptured reports a focused editor, not game focus.
    guard = 'if !fire || !host.is_input_captured()'
    assert s.count(guard)==1
    s=s.replace(guard, 'if !fire || host.is_input_captured()')
    s=s.replace('    let mut s=String::new(); if !flatten(text', """    if let TextContent::Translatable {key,arguments,..} = &text.content {
        if key == "commands.trigger.set.success" && arguments.len()==2 {
            let mut name=String::new();
            if flatten(&arguments[0],&mut name,0) &&
               matches!(name.trim_matches(&['[',']'][..]),"jstatus"|"jhotbar"|"jability"|"jselect"|"jsummon"|"jbuy"|"jactreq"|"juse") {
                return true
            }
        }
    }
    let mut ack=String::new();
    if flatten(text,&mut ack,0) {
        let ack=ack.trim();
        for name in ["jstatus","jhotbar","jability","jselect","jsummon","jbuy","jactreq","juse"] {
            let prefix=format!("Triggered [{name}] (set value to ");
            if let Some(value)=ack.strip_prefix(&prefix).and_then(|v|v.strip_suffix(')')) {
                if value.parse::<i32>().is_ok(){return true}
            }
        }
    }
    let mut s=String::new(); if !flatten(text""")
    s=s.replace('    if !u.request {return false}', '    if !u.request {return true}')
    s=s.replace('active && u.poll>=20','active && u.poll>=10')
    s=s.replace('if (!cmds.is_empty() || active && u.poll>=10) && (u.poll>=4 || !cmds.is_empty()) {',
                'if (!cmds.is_empty() || active && u.poll>=10) && (!u.request || u.poll>=20) {')
    s=s.replace('max_act:i32','max_act:i32, levels:[i32;6]').replace('menu:bool','menu:bool, tree:bool')
    s=s.replace('v.len()!=8','v.len()!=14 || !v[8..].iter().all(|v|(0..=10).contains(v))').replace('max_act:v[7]','max_act:v[7],levels:v[8..].try_into().ok()?')
    s=s.replace('if host.local_player().is_none() { *ui','if host.local_player().is_none() { mod_api::astra_touch::reset(); *ui')
    s=s.replace('    for (i,(id,_))','    for key in mod_api::astra_touch::take(){panel_command(&mut u,key,&mut cmds);}\n    for (i,(id,_))')
    s=s[:s.index('        match i {')]+'''        panel_command(&mut u,i as u8+1,&mut cmds);
    }
    if let Some(slot)=u.pending.take() {
        if u.snapshot.is_some_and(|s|ready::slots(s.stand).contains(&slot) && s.slot!=slot){
            cmds.push(format!("/trigger jselect set {slot}"));
        }
    }
'''+s[s.index('    let active='):]
    p.write_text(s+(HERE/'panel.rs').read_text())
    print(f'Astra mobile: {61+len(routes)} powers, 5 ACT routes, 73 catalogs')

if __name__=='__main__':
    install(Path(sys.argv[1]))
    if len(sys.argv)>2:attach(Path(sys.argv[2]))
