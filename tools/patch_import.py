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

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--check", action="store_true", help="Validate source without writing")
    args = parser.parse_args()
    path = args.upstream / REL
    result = patch(path.read_text(encoding="utf-8"))
    if not args.check:
        path.write_text(result, encoding="utf-8")
    print("Astra import patch validated" + (" and applied" if not args.check else ""))
if __name__ == "__main__":
    main()
