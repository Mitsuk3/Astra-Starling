import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import astra_vehicles as vehicles

class VehicleTest(unittest.TestCase):
    def test_materials_and_limits(self):
        assets=vehicles.build()
        for name,(scale,axes) in vehicles.SIZES.items():
            model=json.loads(assets[f"assets/jojomod/models/item/{name}.json"])
            for entry in model["elements"]:
                self.assertTrue(all(-16<=a<b<=32 for a,b in zip(entry["from"],entry["to"])))
                for face in entry["faces"].values():
                    ref=model["textures"][face["texture"][1:]].replace(":","/textures/")
                    self.assertTrue(assets["assets/"+ref+".png"].startswith(b"\x89PNG"))
                if "rotation" in entry:
                    self.assertIn(abs(entry["rotation"]["angle"]),(22.5,45.0))
            fixed=model["display"]["fixed"]
            for i,axis in enumerate(axes):
                self.assertAlmostEqual(scale*axis*fixed["scale"][i],1,places=5)
            bottom=min(e["from"][1] for e in model["elements"])
            self.assertAlmostEqual((bottom-8)*fixed["scale"][1]+fixed["translation"][1]+8,0,places=4)

    def test_archive(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"vehicles.zip"
            vehicles.pack(path)
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(set(z.namelist()),set(vehicles.build())|{"pack.mcmeta"})
                self.assertEqual(json.loads(z.read("pack.mcmeta"))["pack"]["pack_format"],5)
                self.assertTrue(all(n.startswith("assets/jojomod/") or n=="pack.mcmeta" for n in z.namelist()))

    def test_astra_items(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"astra.zip"
            vehicles.pack(path,astra=True)
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(json.loads(z.read("pack.mcmeta"))["pack"]["max_format"],[97,1])
                for name in vehicles.SIZES:
                    item=json.loads(z.read(f"assets/jojomod/items/{name}.json"))
                    self.assertEqual(item["model"]["model"],"jojomod:item/"+name)
                    self.assertIn(f"assets/jojomod/models/item/{name}.json",z.namelist())

