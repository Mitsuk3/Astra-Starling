// Run as an example of the same Starling package crate used by the APK.
use std::{env,fs,path::PathBuf};
use sunrise_mod_package::{Content,Manifest};

fn main() {
    let dir=PathBuf::from(env::args_os().nth(1).expect("stage directory"));
    let source=fs::read_to_string(dir.join("sunrise-mod.toml")).unwrap();
    let builtin=format!("{}\nbuiltin = true\ndefault_enabled = true\n",
        source.split("\n[native]").next().unwrap().trim_end());
    let manifest=Manifest::parse(&builtin).expect("built-in manifest");
    let content=Content::read(&dir,&manifest).expect("Starling cannot load JoJo content");
    let models=fs::read_to_string(dir.join("src/models.rs")).unwrap();
    let mut bindings=0;
    for tail in models.split("Entry { item: \"").skip(1) {
        let id=tail.split('"').next().unwrap();
        assert!(content.items.iter().any(|i|i.id==id),"missing armor item {id}");
        bindings+=1;
    }
    println!("Starling accepted {} items, {} entity types and {} armor bindings",
        content.items.len(), content.entity_types.len(), bindings);
    assert_eq!(bindings,64);
    assert_eq!(content.items.len(),227);
    assert_eq!(content.entity_types.len(),87);
}
