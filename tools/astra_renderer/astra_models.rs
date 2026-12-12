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
