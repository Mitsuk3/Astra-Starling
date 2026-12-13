#!/usr/bin/env python3
"""Astra V0.01: relax local mod-only limits; preserve general archive safety."""
import argparse
from pathlib import Path

REL = Path("crates/sunrise-client/src/ha_launcher/content_files.rs")
OLD_INPUT = '    if kind == Kind::Mods && file.metadata()?.len() > 32 << 20 {\n        return Err("Sunrise mod exceeds 32 MiB".into());\n    }\n'
OLD_TOTAL = "if total > MAX_EXPANDED || kind == Kind::Mods && total > 64 << 20 {"
NEW_TOTAL = "if total > MAX_EXPANDED {"
TEST_MARK = "    #[test]\n    fn streamed_copy_is_bounded_and_cancellable()"
TEST = '''    #[test]
    fn astra_accepts_content_mod_over_64_mib() {
        let dir = std::env::temp_dir().join(format!(
            "astra-large-mod-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap().as_nanos()
        ));
        std::fs::create_dir(&dir).unwrap();
        let path = dir.join("large.smod");
        {
            let mut writer = zip::ZipWriter::new(std::fs::File::create(&path).unwrap());
            let options = zip::write::SimpleFileOptions::default()
                .compression_method(zip::CompressionMethod::Stored);
            writer.start_file("sunrise-mod.toml", options).unwrap();
            writer.write_all(b"id='astra_test'\\nname='Astra Test'\\nversion='1'\\napi='0.2'\\ncapabilities=['registries']\\n").unwrap();
            let chunk = vec![0u8; 1 << 20];
            for i in 0..9 {
                writer.start_file(format!("assets/astra_test/test_{i}.bin"), options).unwrap();
                for _ in 0..8 {
                    writer.write_all(&chunk).unwrap();
                }
            }
            writer.finish().unwrap();
        }
        assert!(std::fs::metadata(&path).unwrap().len() > 64 << 20);
        let result = validate(&path, Kind::Mods, "large.smod", || false);
        std::fs::remove_dir_all(dir).unwrap();
        assert!(result.is_ok(), "{result:?}");
    }

'''

def patch(text):
    for marker in (OLD_INPUT, OLD_TOTAL, TEST_MARK):
        if text.count(marker) != 1:
            raise ValueError("Unexpected upstream source; no changes written: " + marker[:80])
    for marker in ("MAX_INPUT: u64 = 256 << 20", "MAX_EXPANDED: u64 = 512 << 20"):
        if marker not in text:
            raise ValueError("Unexpected general safety limit")
    return text.replace(OLD_INPUT, "", 1).replace(OLD_TOTAL, NEW_TOTAL, 1).replace(TEST_MARK, TEST + TEST_MARK, 1)

ASTRA_VALIDATE = "\n// Astra's model packs are data archives, not standalone Sunrise native mods.\npub fn is_astra_archive(path: &Path) -> bool {\n    std::fs::File::open(path).ok()\n        .and_then(|file| zip::ZipArchive::new(file).ok())\n        .is_some_and(|mut archive| archive.by_name(\"astra-jjr1.json\").is_ok())\n}\n\npub fn validate_astra(path: &Path, name: &str, cancelled: impl Fn() -> bool)\n    -> crate::ha_launcher::client::Result<()> {\n    if !is_astra_archive(path) { return Err(\"Missing Astra model index\".into()); }\n    if std::fs::metadata(path)?.len() > 32 * 1024 * 1024 {\n        return Err(\"Astra model archive exceeds renderer limit (32 MiB)\".into());\n    }\n    validate_inner(path, Kind::Mods, name, &cancelled, true)?;\n    let mut archive = zip::ZipArchive::new(std::fs::File::open(path)?)?;\n    let index: serde_json::Value = {\n        let entry = archive.by_name(\"astra-jjr1.json\")?;\n        if entry.size() > 256 * 1024 { return Err(\"Astra model index too large\".into()); }\n        serde_json::from_reader(entry.take(256 * 1024 + 1))?\n    };\n    if index.get(\"schema\").and_then(|v| v.as_u64()) != Some(1) {\n        return Err(\"Unsupported Astra model index schema\".into());\n    }\n    let entries = index.get(\"entities\").and_then(|v| v.as_array())\n        .ok_or(\"Missing Astra model entries\")?;\n    if entries.is_empty() || entries.len() > 128 {\n        return Err(\"Invalid Astra model count\".into());\n    }\n    let valid = |s: &str| !s.is_empty() && s.len() < 128 &&\n        s.bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b\"_-\".contains(&b));\n    let mut ids = HashSet::new();\n    for row in entries {\n        if cancelled() { return Err(\"Import cancelled\".into()); }\n        let id = row.get(\"entity\").and_then(|v| v.as_str()).ok_or(\"Missing entity\")?;\n        let key = id.strip_prefix(\"jojo_starling:\").ok_or(\"Invalid Astra entity namespace\")?;\n        let file = row.get(\"file\").and_then(|v| v.as_str()).ok_or(\"Missing model file\")?;\n        let model = file.strip_prefix(\"astra_jjr1/\").and_then(|s| s.strip_suffix(\".bin\"))\n            .ok_or(\"Invalid Astra model path\")?;\n        let sprite = row.get(\"sprite\").and_then(|v| v.as_str()).ok_or(\"Missing model sprite\")?;\n        let kind = row.get(\"kind\").and_then(|v| v.as_str()).ok_or(\"Missing model kind\")?;\n        if !valid(key) || !valid(model) || !ids.insert(id) ||\n           sprite != format!(\"jojo_starling:entity/ported/{model}\") ||\n           !matches!(kind, \"stand\" | \"npc\" | \"effect\") {\n            return Err(\"Invalid or duplicate Astra model binding\".into());\n        }\n        {\n            let mut entry = archive.by_name(file)?;\n            if entry.size() > 4 * 1024 * 1024 { return Err(\"Astra model exceeds decoder limit\".into()); }\n            let mut magic = [0u8; 4];\n            entry.read_exact(&mut magic)?;\n            if &magic != b\"JJR1\" { return Err(\"Invalid JJR1 model signature\".into()); }\n        }\n        {\n            let mut entry = archive.by_name(&format!(\"assets/jojo_starling/textures/entity/ported/{model}.png\"))?;\n            let mut magic = [0u8; 8];\n            entry.read_exact(&mut magic)?;\n            if &magic != b\"\\x89PNG\\r\\n\\x1a\\n\" { return Err(\"Invalid Astra texture signature\".into()); }\n        }\n    }\n    Ok(())\n}\n"
ASTRA_STAGE = "        // A full Astra archive has its own runtime loader. Never install it as\n        // another jojomod in sunrise-mods: that conflicts with the built-in.\n        if request.kind == Kind::Mods && content_files::is_astra_archive(&staged) {\n            notice(\"Checking Astra universal models...\", false);\n            content_files::validate_astra(&staged, &name, || CANCEL.load(Ordering::Relaxed))?;\n            let root = std::env::var_os(\"ASTRA_UNIVERSAL_MODELS\")\n                .map(PathBuf::from).ok_or(\"Astra renderer directory is unavailable\")?;\n            std::fs::create_dir_all(&root)?;\n            if std::fs::symlink_metadata(&root)?.file_type().is_symlink() {\n                return Err(\"Refusing a redirected Astra directory\".into());\n            }\n            let target = root.join(\"universal-models.smod\");\n            let previous = root.join(\"universal-models.previous.smod\");\n            let data_target = root.join(\"astra-server-data.zip\");\n            // Prepare an optional world datapack before replacing the active archive.\n            let data_stage = request.cache.join(format!(\".astra-data-{stamp}.part\"));\n            let result = (|| -> Result<()> {\n                let mut archive = zip::ZipArchive::new(std::fs::File::open(&staged)?)?;\n                let has_data = archive.by_name(\"pack.mcmeta\").is_ok() &&\n                    archive.file_names().filter_map(|n| n.ok()).any(|n| n.starts_with(\"data/\") && !n.ends_with('/'));\n                if has_data {\n                    let output = std::fs::OpenOptions::new().write(true).create_new(true).open(&data_stage)?;\n                    let mut writer = zip::ZipWriter::new(output);\n                    let options = zip::write::SimpleFileOptions::default()\n                        .compression_method(zip::CompressionMethod::Deflated);\n                    for i in 0..archive.len() {\n                        if CANCEL.load(Ordering::Relaxed) { return Err(\"Import cancelled\".into()); }\n                        let mut entry = archive.by_index(i)?;\n                        let path = entry.name()?.into_owned();\n                        if !entry.is_dir() && (path == \"pack.mcmeta\" || path.starts_with(\"data/\")) {\n                            writer.start_file(path, options)?;\n                            std::io::copy(&mut entry, &mut writer)?;\n                        }\n                    }\n                    writer.finish()?.sync_all()?;\n                }\n                drop(archive);\n                if CANCEL.load(Ordering::Relaxed) { return Err(\"Import cancelled\".into()); }\n                for path in [&target, &previous, &data_target] {\n                    if let Ok(meta) = std::fs::symlink_metadata(path) {\n                        if !meta.is_file() || meta.file_type().is_symlink() {\n                            return Err(\"Refusing a redirected Astra file\".into());\n                        }\n                    }\n                }\n                if target.is_file() {\n                    std::fs::copy(&target, &previous)?;\n                }\n                move_into(&staged, &target)?;\n                if has_data {\n                    move_into(&data_stage, &data_target)?;\n                }\n                imported(if has_data {\n                    \"Astra models installed. Restart the app. Server datapack saved as astra-server-data.zip; install in your world.\"\n                } else {\n                    \"Astra models installed. Restart the app to load them.\"\n                }, request.kind);\n                Ok(())\n            })();\n            let _ = std::fs::remove_file(&data_stage);\n            return result;\n        }\n"
ASTRA_TEST = "\n    #[test]\n    fn astra_model_archive_routes_without_a_native_manifest() {\n        let dir = std::env::temp_dir().join(format!(\"astra-route-{}-{}\", std::process::id(),\n            std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos()));\n        std::fs::create_dir(&dir).unwrap();\n        let path = dir.join(\"route.part\");\n        let index = br#\"{\"schema\":1,\"entities\":[{\"entity\":\"jojo_starling:test\",\"file\":\"astra_jjr1/test.bin\",\"sprite\":\"jojo_starling:entity/ported/test\",\"kind\":\"stand\"}]}\"#;\n        std::fs::write(&path, archive(&[\n            (\"astra-jjr1.json\",index),\n            (\"astra_jjr1/test.bin\",b\"JJR1\"),\n            (\"assets/jojo_starling/textures/entity/ported/test.png\",b\"\\x89PNG\\r\\n\\x1a\\n\"),\n        ])).unwrap();\n        assert!(is_astra_archive(&path));\n        assert!(validate(&path,Kind::Mods,\"test.hmod\",||false).is_err());\n        assert!(validate_astra(&path,\"test.hmod\",||false).is_ok());\n        assert!(validate_astra(&path,\"test.hmod\",||true).is_err());\n        std::fs::write(&path, archive(&[(\"astra-jjr1.json\",index),(\"../escape\",b\"x\")])).unwrap();\n        assert!(validate_astra(&path,\"test.hmod\",||false).is_err());\n        std::fs::remove_dir_all(dir).unwrap();\n    }\n"

# Astra universal archive route, applied before the Android game is staged.
def patch_astra_route(text, documents):
    def replace(s, a, b):
        if s.count(a) != 1:
            raise ValueError("Unexpected Astra route anchor: " + a[:100])
        return s.replace(a,b,1)
    header = '''pub fn validate(
    path: &Path,
    kind: Kind,
    name: &str,
    cancelled: impl Fn() -> bool,
) -> crate::ha_launcher::client::Result<bool> {'''
    replacement = header + '''
    validate_inner(path, kind, name, cancelled, false)
}
fn validate_inner(
    path: &Path,
    kind: Kind,
    name: &str,
    cancelled: impl Fn() -> bool,
    astra: bool,
) -> crate::ha_launcher::client::Result<bool> {'''
    text = replace(text,header,replacement)
    text = replace(text,"Kind::Mods => manifest,","Kind::Mods => manifest || astra,")
    text = replace(text,"    if kind == Kind::Mods {\n        // Accept both sandboxed code","    if kind == Kind::Mods && !astra {\n        // Accept both sandboxed code")
    text = replace(text,"pub fn copy_bounded(",ASTRA_VALIDATE+"\npub fn copy_bounded(")
    text = replace(text,TEST_MARK,ASTRA_TEST+"\n"+TEST_MARK)
    anchor="        // Starling: a Horizon package is rewritten as Sunrise's, as the catalog's install does."
    documents=replace(documents,anchor,ASTRA_STAGE+"\n"+anchor)
    return text, documents

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--check", action="store_true", help="Validate source without writing")
    args = parser.parse_args()
    path = args.upstream / REL
    result = patch(path.read_text(encoding="utf-8"))
    documents = path.with_name("documents.rs")
    result, route = patch_astra_route(result, documents.read_text(encoding="utf-8"))
    if not args.check:
        path.write_text(result, encoding="utf-8")
        documents.write_text(route, encoding="utf-8")
    print("Astra import patch validated" + (" and applied" if not args.check else ""))
if __name__ == "__main__":
    main()
