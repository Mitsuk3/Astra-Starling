"""Native Sunrise source package. No built-in Astra touch dependency."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys, re, tomllib

def export(stage, data, output):
    stage=Path(stage)
    with ZipFile(data) as z:
        assert z.testzip() is None and 'astra-jjr1.json' in z.namelist()
        items={n:z.read(n) for n in z.namelist() if n!='sunrise-mod.toml'}
    for name in ['Cargo.toml','sunrise-mod.toml']:
        text=(stage/name).read_text().replace('version = "0.0.12"', 'version = "0.0.16"')
        if name=='sunrise-mod.toml':
            text=re.sub(r'^description = .*$', 'description = "R: menu de habilidades. Alt esquerdo: alternar barra de poderes. Requer compilação nativa."',text,flags=re.M)
            assert 'native' in tomllib.loads(text)
        items[name]=text.encode()
    for src in (stage/'src').glob('*.rs'):
        text=src.read_text()
        if src.name=='gameplay.rs':
            text=text.replace("Registrar, Text, TextContent", "Registrar, Text, text::TextContent")
            assert 'if !fire || host.is_input_captured()' in text
            assert '("menu","key.keyboard.r"),("hotbar","key.keyboard.left.alt")' in text
            # The unmodified mod API lacks the APK touch bridge. Keep native
            # keyboard mappings and remove the touch-only entrypoints.
            text=text.replace('mod_api::astra_touch::reset(); ','').replace('use mod_api::astra_touch;','')
            text='\n'.join(l for l in text.splitlines() if 'for key in mod_api::astra_touch::take()' not in l)
            text=text.replace('astra_touch::show([w,h],vec![]);','').replace('astra_touch::show([w,h],hits);','')
            assert 'astra_touch' not in text
            text=text.split('type Targets=')[0]+(Path(__file__).parent/'keyboard/layout.rs').read_text()
            text=text.replace("if u.snapshot.is_some_and(|s|s.bar==1) && u.age<100",
                              "if u.snapshot.is_some_and(|s|s.bar==1 || u.menu) && u.age<100")
            text=text.replace("        if u.snapshot.is_some_and(|s|ready::slots(s.stand).contains(&slot)", """        if u.tree && u.menu {
            if slot<=6 {cmds.push(format!("/trigger jbuy set {slot}"));}
        }else if u.snapshot.is_some_and(|s|ready::slots(s.stand).contains(&slot)""")
        if src.name=='lib.rs':
            text=text.replace('fn key_mapping_pre(&self, _:','fn key_mapping_pre(&self, host:').replace('if event.pressed && gameplay::select_key','if event.pressed && !host.is_input_captured() && gameplay::select_key')
        items['src/'+src.name]=text.encode()
    gui="assets/jojomod/textures/gui/"
    dest=gui+"sprites/astra/"
    for path,b in list(items.items()):
        if path.startswith(gui+'abilities/') and path.endswith('.png'):
            items[dest+Path(path).name]=b
    for i,name in enumerate("7_4 5_2 7_3 7_1 19_0 8_3 15_0 30_1 7_5".split(),1):
        items[dest+f"weather_{i}.png"]=items[dest+name+'.png']
    items[dest+'portrait.png']=(Path(__file__).parent/'keyboard/weather.png').read_bytes()
    with ZipFile(output,'w',ZIP_DEFLATED,compresslevel=9) as z:
        for key,b in sorted(items.items()): z.writestr(key,b)
    gui="assets/jojomod/textures/gui/"
    dest=gui+"sprites/astra/"
    for path,b in list(items.items()):
        if path.startswith(gui+'abilities/') and path.endswith('.png'):
            items[dest+Path(path).name]=b
    for i,name in enumerate("7_4 5_2 7_3 7_1 19_0 8_3 15_0 30_1 7_5".split(),1):
        items[dest+f"weather_{i}.png"]=items[dest+name+'.png']
    items[dest+'portrait.png']=(Path(__file__).parent/'keyboard/weather.png').read_bytes()
    with ZipFile(output) as z:
        assert z.testzip() is None
        print(len(z.namelist()),'entries. Native source, compilation required.')
if __name__=='__main__':export(*sys.argv[1:])
