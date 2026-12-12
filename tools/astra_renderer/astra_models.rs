//! Astra data-driven equipment geometry. Reads a bounded model entry only on resource reload.
use mod_api::{CubeDeformation, CubeListBuilder, LayerDefinition, MeshDefinition, ModelPart, PartPose};
use serde::Deserialize;
use std::{collections::HashSet, fs::File, io::Read, path::Path};

const MAX_JSON: u64 = 2 * 1024 * 1024;
const MAX_ARCHIVE: u64 = 256 * 1024 * 1024;
const MAX_PARTS: usize = 2048;
const MAX_CUBES: usize = 4096;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ModelSpec { schema: u32, texture: [u32; 2], parts: Vec<Part> }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Part { parent: usize, name: String, pose: [f32; 6], cubes: Vec<Cube> }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Cube { uv: [i32; 2], mirror: bool, origin: [f32; 3], size: [f32; 3], grow: f32 }

fn valid_component(s: &str) -> bool {
    !s.is_empty() && s.len() <= 128 && s.bytes().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || b"_.-".contains(&c))
        && s != "." && s != ".."
}
fn resource_name(id: &str) -> Option<String> {
    let (namespace, path) = id.split_once(':')?;
    if !valid_component(namespace) || !path.split('/').all(valid_component) { return None; }
    Some(format!("assets/{namespace}/astra_models/{path}.json"))
}
fn number(x: f32) -> bool { x.is_finite() && x.abs() <= 4096.0 }

fn bake(spec: ModelSpec) -> Result<ModelPart, String> {
    if spec.schema != 1 || spec.texture.iter().any(|&x| x == 0 || x > 8192)
        || spec.parts.is_empty() || spec.parts.len() > MAX_PARTS {
        return Err("unsupported model schema, texture or part count".into());
    }
    let mut mesh = MeshDefinition::new();
    let mut ids = vec![mesh.root()];
    let mut depths = vec![0usize];
    let mut names = HashSet::new();
    let mut total = 0usize;
    for p in spec.parts {
        if p.parent >= ids.len() || depths[p.parent] >= 48 || !valid_component(&p.name)
            || !names.insert((p.parent, p.name.clone())) || !p.pose.into_iter().all(number) {
            return Err("invalid model parent, name, depth or pose".into());
        }
        total = total.checked_add(p.cubes.len()).ok_or("cube count overflow")?;
        if total > MAX_CUBES { return Err("cube limit".into()); }
        let mut cubes = CubeListBuilder::create();
        for c in p.cubes {
            if !c.origin.into_iter().chain(c.size).chain([c.grow]).all(number)
                || c.size.iter().any(|&x| x < 0.0)
                || c.size.iter().any(|&x| x + 2.0 * c.grow < 0.0)
                || c.uv.iter().any(|&x| !(-8192..=8192).contains(&x)) {
                return Err("invalid cube".into());
            }
            cubes = cubes.tex_offs(c.uv[0], c.uv[1]).set_mirror(c.mirror)
                .add_box_with(c.origin, c.size, CubeDeformation::new(c.grow));
        }
        let [x,y,z,rx,ry,rz] = p.pose;
        ids.push(mesh.add_or_replace_child(ids[p.parent], &p.name, cubes, PartPose::offset_and_rotation(x,y,z,rx,ry,rz)));
        depths.push(depths[p.parent]+1);
    }
    Ok(LayerDefinition::create(mesh, spec.texture[0], spec.texture[1]).bake_root())
}

fn read_model(path: &Path, entry: &str) -> Result<Option<ModelPart>, String> {
    let file = match File::open(path) {
        Ok(f) => f,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(e.to_string()),
    };
    if file.metadata().map_err(|e| e.to_string())?.len() > MAX_ARCHIVE { return Err("archive too large".into()); }
    let mut archive = zip::ZipArchive::new(file).map_err(|e| e.to_string())?;
    let resource = match archive.by_name(entry) {
        Ok(f) => f,
        Err(zip::result::ZipError::FileNotFound) => return Ok(None),
        Err(e) => return Err(e.to_string()),
    };
    if resource.size() > MAX_JSON { return Err("model too large".into()); }
    let mut data = Vec::new();
    resource.take(MAX_JSON+1).read_to_end(&mut data).map_err(|e| e.to_string())?;
    if data.len() as u64 > MAX_JSON { return Err("model too large".into()); }
    let spec = serde_json::from_slice(&data).map_err(|e| e.to_string())?;
    bake(spec).map(Some)
}

pub(super) fn replacement(id: &str) -> Option<ModelPart> {
    let directory = std::env::var_os("ASTRA_UNIVERSAL_MODELS")?;
    let entry = resource_name(id)?;
    // Exactly one pack wins. Missing/bad entries preserve the original model.
    for name in ["universal-models.smod", "universal-models.hmod", "universal-models.zip"] {
        let path = Path::new(&directory).join(name);
        if !path.is_file() { continue; }
        return match read_model(&path, &entry) {
            Ok(model) => model,
            Err(err) => { log::warn!("Astra model {id}: {err}; original geometry retained"); None }
        };
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn resource_path() {
        assert_eq!(resource_name("jojomod:dio_chest").as_deref(), Some("assets/jojomod/astra_models/dio_chest.json"));
        assert!(resource_name("x:../escape").is_none());
    }
    #[test] fn model_schema() {
        let data = r#"{"schema":1,"texture":[64,64],"parts":[{"parent":0,"name":"head","pose":[0,0,0,0,0,0],"cubes":[{"uv":[0,0],"mirror":false,"origin":[-4,-8,-4],"size":[8,8,8],"grow":0.2}]}]}"#;
        assert!(bake(serde_json::from_str(data).unwrap()).is_ok());
        assert!(bake(serde_json::from_str(&data.replace("\"parent\":0","\"parent\":1")).unwrap()).is_err());
    }
}


// Entity bindings share the geometry schema with equipment. Only explicit non-vanilla
// entity IDs are accepted; existing native renderers take priority.
use mod_api::{BlockEntityDrawContext, EntityRenderState, EntityRenderer};
use std::{collections::BTreeMap, sync::Arc};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct EntityBindings { schema: u32, entities: Vec<EntityBinding> }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct EntityBinding {
    entity: String, model: String, sprite: String, scale: f32,
    #[serde(default)] offset: [f32; 3],
    #[serde(default)] idle: Option<Clip>,
    #[serde(default)] walk: Option<Clip>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Clip { duration: f32, looping: bool, tracks: Vec<Track> }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Track { part: String, keys: Vec<Key> }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Key {
    tick: f32,
    #[serde(default)] position: [f32; 3],
    #[serde(default)] rotation: [f32; 3],
    #[serde(default)] scale_delta: [f32; 3],
}
impl Clip {
    fn validate(&self, model: &ModelPart) -> bool {
        let lookup = model.part_lookup();
        let mut parts = HashSet::new();
        number(self.duration) && self.duration > 0.0 && self.tracks.len() <= 128 &&
        self.tracks.iter().all(|t| {
            valid_component(&t.part) && parts.insert(t.part.as_str()) && lookup.get(&t.part).is_some()
                && !t.keys.is_empty() && t.keys.len() <= 256
                && t.keys.iter().all(|k| number(k.tick) && k.tick >= 0.0 && k.tick <= self.duration
                    && k.position.into_iter().chain(k.rotation).chain(k.scale_delta).all(number)
                    && k.scale_delta.iter().all(|&v| (-0.99..=8.0).contains(&v)))
                && t.keys.windows(2).all(|w| w[0].tick < w[1].tick)
        })
    }
    fn apply(&self, model: &mut ModelPart, time: f32) {
        let time = if self.looping { time.rem_euclid(self.duration) } else { time.clamp(0.0, self.duration) };
        let mut lookup = model.part_lookup_mut();
        for track in &self.tracks {
            let Some(part) = lookup.get_mut(&track.part) else { continue };
            let upper = track.keys.partition_point(|k| k.tick <= time);
            let a = &track.keys[upper.saturating_sub(1)];
            let b = &track.keys[upper.min(track.keys.len()-1)];
            let t = if b.tick > a.tick { ((time-a.tick)/(b.tick-a.tick)).clamp(0.0,1.0) } else { 0.0 };
            let lerp = |a:[f32;3],b:[f32;3]| std::array::from_fn(|i| a[i]+(b[i]-a[i])*t);
            part.offset_pos(lerp(a.position,b.position));
            part.offset_rotation(lerp(a.rotation,b.rotation));
            part.offset_scale(lerp(a.scale_delta,b.scale_delta));
        }
    }
}
struct DataEntityRenderer { model: ModelPart, binding: EntityBinding }
impl EntityRenderer for DataEntityRenderer {
    fn submit(&self, entity: &EntityRenderState, draw: &mut dyn BlockEntityDrawContext) -> Result<(),String> {
        if !entity.age.is_finite() || !entity.yaw.is_finite() { return Err("invalid entity state".into()); }
        let moving = entity.living.as_ref().is_some_and(|l| l.walk_animation_speed > 0.05);
        let clip = if moving { self.binding.walk.as_ref().or(self.binding.idle.as_ref()) } else { self.binding.idle.as_ref() };
        let mut animated;
        let model = if let Some(clip) = clip {
            animated = self.model.clone();
            clip.apply(&mut animated, entity.age);
            &animated
        } else { &self.model };
        draw.push();
        draw.translate(self.binding.offset);
        draw.rotate_about([0.0,1.0,0.0], 180.0-entity.yaw, [0.0;3]);
        let s = self.binding.scale;
        draw.scale([s,-s,-s]);
        draw.translate([0.0,-1.501,0.0]);
        let ok = draw.model_part(model,&self.binding.sprite,0xFFFFFF);
        draw.pop();
        if ok { Ok(()) } else { Err("Astra entity sprite missing".into()) }
    }
}
pub(super) fn entity_renderers() -> BTreeMap<String, Arc<dyn EntityRenderer>> {
    let mut output = BTreeMap::new();
    let Some(directory) = std::env::var_os("ASTRA_UNIVERSAL_MODELS") else { return output };
    let Some(path) = ["universal-models.smod","universal-models.hmod","universal-models.zip"].iter()
        .map(|n| Path::new(&directory).join(n)).find(|p| p.is_file()) else { return output };
    let result = (|| -> Result<EntityBindings,String> {
        let f = File::open(&path).map_err(|e| e.to_string())?;
        if f.metadata().map_err(|e| e.to_string())?.len() > MAX_ARCHIVE { return Err("archive too large".into()); }
        let mut z = zip::ZipArchive::new(f).map_err(|e| e.to_string())?;
        let entry = match z.by_name("astra-entities.json") {
            Ok(e) => e,
            Err(zip::result::ZipError::FileNotFound) => return Ok(EntityBindings{schema:1,entities:vec![]}),
            Err(e) => return Err(e.to_string()),
        };
        if entry.size() > MAX_JSON { return Err("entity bindings too large".into()); }
        let mut data=Vec::new();
        entry.take(MAX_JSON+1).read_to_end(&mut data).map_err(|e| e.to_string())?;
        if data.len() as u64 > MAX_JSON { return Err("entity bindings too large".into()); }
        serde_json::from_slice(&data).map_err(|e| e.to_string())
    })();
    let spec = match result {
        Ok(spec) if spec.schema==1 && spec.entities.len()<=128 => spec,
        Ok(_) => { log::warn!("Astra: unsupported entity schema or count"); return output; },
        Err(e) => { log::warn!("Astra entity bindings: {e}"); return output; },
    };
    let mut budget=0usize;
    for binding in spec.entities {
        if binding.entity.starts_with("minecraft:") || resource_name(&binding.entity).is_none()
            || resource_name(&binding.sprite).is_none() || !number(binding.scale)
            || !(0.01..=8.0).contains(&binding.scale) || !binding.offset.into_iter().all(|v| number(v)&&v.abs()<=16.0)
            || output.contains_key(&binding.entity) { continue; }
        let Some(entry)=resource_name(&binding.model) else { continue };
        let Ok(Some(model))=read_model(&path,&entry) else { continue };
        if binding.idle.as_ref().is_some_and(|c| !c.validate(&model)) || binding.walk.as_ref().is_some_and(|c| !c.validate(&model)) { continue; }
        fn faces(m:&ModelPart)->usize { m.polygons.len()+m.children().map(|(_,p)| faces(p)).sum::<usize>() }
        budget=budget.saturating_add(faces(&model));
        if budget>120_000 { break; }
        let id=binding.entity.clone();
        output.insert(id,Arc::new(DataEntityRenderer{model,binding}) as Arc<dyn EntityRenderer>);
    }
    output
}
#[cfg(test)]
mod animation_tests {
    use super::*;
    #[test] fn interpolation() {
        let mut model=MeshDefinition::new();
        model.add_or_replace_child(model.root(),"head",CubeListBuilder::create(),PartPose::ZERO);
        let mut model=LayerDefinition::create(model,64,64).bake_root();
        let clip:Clip=serde_json::from_str(r#"{"duration":20,"looping":true,"tracks":[{"part":"head","keys":[{"tick":0},{"tick":10,"rotation":[0,2,0]},{"tick":20}]}]}"#).unwrap();
        assert!(clip.validate(&model));
        clip.apply(&mut model,5.0);
        assert!((model.get_child("head").unwrap().y_rot-1.0).abs()<0.001);
    }
}
