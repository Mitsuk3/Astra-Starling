import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
import astra_encounters as encounters
import astra_powers as powers

class EncounterTests(unittest.TestCase):
    def test_dispatch_and_tags(self):
        data=encounters.make()
        for path,body in data.items():
            if path.endswith(".json") or path.endswith(".mcmeta"):
                json.loads(body)
            for line in body.decode().splitlines():
                for key in re.findall(r'function astra:([a-z0-9_/]+)',line):
                    self.assertIn("data/astra/function/"+key+".mcfunction",data)
                for key in re.findall(r'#astra:([a-z0-9_/]+)',line):
                    self.assertIn("data/astra/tags/entity_type/"+key+".json",data)
        self.assertEqual(len(encounters.BOSSES),6)
        self.assertEqual(len(encounters.NPCS),2)

    def test_only_nearby_players_and_independent_cooldowns(self):
        data=encounters.make()
        for boss in encounters.BOSSES:
            body=data[f"data/astra/function/boss/{boss}.mcfunction"].decode()
            self.assertRegex(body,r"scoreboard players set @s a_delay [1-9]")
            self.assertIn("gamemode=!creative,gamemode=!spectator,distance=..10",body)
            self.assertNotIn("effect give @a ",body)
        near=data["data/astra/function/talk.mcfunction"].decode()
        self.assertIn("distance=..4",near)
        self.assertIn("unless score @s a_wait matches 1..",data["data/astra/function/near.mcfunction"].decode())

    def test_published_pack(self):
        path=Path(__file__).resolve().parents[1]/"packs/Astra-Encontros.zip"
        with zipfile.ZipFile(path) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual({k:z.read(k) for k in z.namelist()},encounters.make())

    def test_catalog_upgrade(self):
        orig='    (15, "Star Platinum", &["Invocar / recolher", "Parar / retomar tempo", "Ataque do Stand"]),'
        new=powers.upgrade_catalog(orig)
        self.assertEqual(powers.upgrade_catalog(new),new)
        self.assertEqual(list(powers.routes(new,{15})),[(15,3,"strike"),(15,4,"barrage")])
        self.assertEqual(len(powers.BARRAGE),12)
        self.assertNotIn("?",powers.upgrade_catalog("espa?o n?voa z?per"))

    def test_generated_rush_timeline(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"src").mkdir()
            (root/"src/catalog.rs").write_text('(15, "Star Platinum", &["Invocar / recolher"]),')
            p=root/"data/jojomod/function/astra"
            p.mkdir(parents=True)
            (p/"ability.mcfunction").write_text("execute if score @s jold matches 0 run tellraw @s {}")
            powers.install(root,{15})
            powers.install(root,{15})
            self.assertEqual((p/"player_tick.mcfunction").read_text().count("powers/rush_tick"),1)
            cast=(p/"powers/barrage_cast.mcfunction").read_text()
            self.assertIn("if score @s a_owner = #current a_owner if score @s a_form = #current a_form",cast)
            self.assertIn("remove @s jenergy 25",cast)
            duration=int(re.search(r'set @s a_rush (\d+)',cast)[1])
            script=(p/"powers/rush_tick.mcfunction").read_text()
            self.assertIn("unless score @s a_origin = @s jstand",script)
            self.assertIn("unless score @s jon matches 1",script)
            hits={int(n):int(d) for n,d in re.findall(r'a_rush matches (\d+) .*run damage .*? (\d+) minecraft:player_attack',script)}
            self.assertEqual([(t,hits[duration-t]) for t in range(duration) if duration-t in hits],[(0,3),(11,3),(22,5)])

