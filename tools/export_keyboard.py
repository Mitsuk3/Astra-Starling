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
            text=text.replace('[(1,"JoJo"),(2,"Barra"),(3,if s.active==1 {"Voltar"}else{"Invocar"})]', '[(1,"R Menu"),(2,"LAlt"),(3,"G Stand")]')
            text=text.replace('4}else{0},"Usar"', '4}else{0},"V Usar"').replace('1," X",false','1," R",false')
            text=text.replace('{"Poderes"}else{"Árvore"}','{"H Poderes"}else{"H Árvore"}').replace('(2,"Barra"),(3,if s.active==1{"Recolher"}else{"Invocar"}),(5,"ACT")','(2,"Alt esq."),(3,"G Stand"),(5,"X ACT")')
        items['src/'+src.name]=text.encode()
    with ZipFile(output,'w',ZIP_DEFLATED,compresslevel=9) as z:
        for key,b in sorted(items.items()): z.writestr(key,b)
    with ZipFile(output) as z:
        assert z.testzip() is None
        print(len(z.namelist()),'entries. Native source, compilation required.')
if __name__=='__main__':export(*sys.argv[1:])
