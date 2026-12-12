"""Integrate the generic model archive reader into the Starling equipment registration."""
import shutil
import sys
from pathlib import Path
root=Path(sys.argv[1])
here=Path(__file__).resolve().parent
engine=root/"crates/sunrise-client-gameplay/src/game/modding/client_item_extensions.rs"
java=root/"packaging/android/java/io/github/juanluci/starling/StarlingActivity.java"
def change(path, old, new):
    s=path.read_text()
    if s.count(old)!=1: raise ValueError(f"unexpected upstream in {path}: {old}")
    path.write_text(s.replace(old,new,1))
shutil.copyfile(here/"astra_renderer"/"astra_models.rs",engine.parent/"astra_models.rs")
change(engine,"use super::*;","use super::*;\n#[path = \"astra_models.rs\"]\nmod astra_models;")
change(engine,'''        let baked =
            EquipmentModel::bake(model).map_err(|why| format!("armour model {name}: {why}"))?;''','''        let original = || EquipmentModel::bake(model).map_err(|why| format!("armour model {name}: {why}"));
        let baked = if let Some(candidate) = astra_models::replacement(name) {
            match EquipmentModel::bake(&candidate) {
                Ok(value) => value,
                Err(why) => {
                    log::warn!("Astra model {name} failed to bake: {why}; using original");
                    original()?
                }
            }
        } else { original()? };''')
change(java,"        loadGame();",'''        try {
            String astraShared = sharedFolder(this);
            File astraModels = astraShared == null ? getFilesDir() : new File(astraShared);
            Os.setenv("ASTRA_UNIVERSAL_MODELS", astraModels.getAbsolutePath(), true);
        } catch (ErrnoException e) {
            android.util.Log.w("AstraRenderer", "Could not set model directory", e);
        }
        loadGame();''')
