"""Integrate the generic model archive reader into the Starling equipment registration."""
# Astra universal archive import routing (ZIP name Result compatibility) is installed by patch_import.py.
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
engine.write_text(engine.read_text()+'\n#[path = "astra_models.rs"]\nmod astra_models;\n')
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

entity=root/"crates/sunrise-client-gameplay/src/game/modding/native_entity_renderers.rs"
entity.write_text(entity.read_text()+'\n#[path = "astra_models.rs"]\nmod astra_models;\n#[path = "astra_jjr1/mod.rs"]\nmod astra_jjr1;\n#[path = "astra_jjr1_adapter.rs"]\nmod astra_jjr1_adapter;\n')
change(entity,"        let registered = REGISTERED.get().unwrap_or(&NO_RENDERERS);",'''        let mut astra_registered = REGISTERED.get().unwrap_or(&NO_RENDERERS).clone();
        for (id, renderer) in astra_models::entity_renderers() {
            astra_registered.entry(id).or_insert_with(|| RegisteredEntityRenderer::new(renderer, None));
        }
        for (id, renderer) in astra_jjr1_adapter::renderers() {
            astra_registered.entry(id).or_insert_with(|| RegisteredEntityRenderer::new(renderer, None));
        }
        let registered = &astra_registered;''')

shutil.copyfile(here/"astra_renderer"/"astra_jjr1_adapter.rs",engine.parent/"astra_jjr1_adapter.rs")
mob=engine.parent/"native_mob_draw.rs"
change(mob,"    mod_api::__private::built::EntityRenderState {",
       "    let mut astra_state: EntityRenderState = mod_api::__private::built::EntityRenderState {")
change(mob,'''        equipment,
    }
    .into()
}''','''        equipment,
    }
    .into();
    if m.kind.id.starts_with("jojo_starling:") &&
       (m.is_swinging() || matches!(m.custom_name.as_deref(),Some("Astra · Ataque" | "Astra · Barragem"))) {
        astra_state.set_render_data(super::native_entity_renderers::astra_strike_key(),
            m.custom_name.as_deref()==Some("Astra · Barragem"));
    }
    if m.kind.id.starts_with("jojo_starling:") {
        if let Some(name)=m.custom_name.as_deref().filter(|s|s.starts_with("AstraClip|") && s.len()<=128) {
            astra_state.set_render_data(super::native_entity_renderers::astra_clip_key(), name.to_owned());
        }
    }
    astra_state
}''')
entity.write_text(entity.read_text()+'''
pub(super) fn astra_strike_key() -> &'static mod_api::RenderDataKey<bool> {
    static KEY: OnceLock<mod_api::RenderDataKey<bool>> = OnceLock::new();
    KEY.get_or_init(|| mod_api::RenderDataKey::new(mod_api::Identifier::parse("jojomod:strike").unwrap()))
}
pub(super) fn astra_clip_key() -> &'static mod_api::RenderDataKey<String> {
    static KEY: OnceLock<mod_api::RenderDataKey<String>> = OnceLock::new();
    KEY.get_or_init(|| mod_api::RenderDataKey::new(mod_api::Identifier::parse("jojomod:clip_marker").unwrap()))
}
''')
