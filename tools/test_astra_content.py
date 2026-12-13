import unittest
import tempfile
from pathlib import Path
from import_jjr1 import declare_entities, verify_resources

class StarlingContentTest(unittest.TestCase):
    def test_android_loader_regression(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            meta=root/"sunrise-mod.toml"
            meta.write_text('id = "jojomod"\nnamespaces = ["jcraft_additions", "mca"]\n')
            f=root/"assets/jojo_starling/credits/JOJO_V5_CREDITS.txt"
            f.parent.mkdir(parents=True)
            f.write_text("Original attribution")
            with self.assertRaisesRegex(ValueError,"Invalid Starling content path"):
                verify_resources(root)
            f.rename(f.with_name(f.name.lower()))
            with self.assertRaisesRegex(ValueError,"Undeclared Starling namespace"):
                verify_resources(root)
            declare_entities(root)
            declare_entities(root)
            self.assertEqual(meta.read_text().count("jojo_starling"),1)
            verify_resources(root)

    def test_effect_sources(self):
        import json
        from import_jjr1 import effect_source
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ids=set()
            for key in ("effect_satellite","effect_wormhole","effect_bubble_trap"):
                source=effect_source(root,key,"jojo_starling:entity/ported/"+key)
                self.assertNotIn(source,ids)
                ids.add(source)
                self.assertNotEqual(source,"jojomod:spin_ball")
                path=root/("data/jojo_starling/sunrise/item/"+key+"_source.json")
                self.assertEqual(json.loads(path.read_text()),{"template":"minecraft:snowball"})
