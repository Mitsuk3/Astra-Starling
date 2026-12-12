import unittest
import tempfile
from pathlib import Path
from astra_summons import mapping, install

class Summons(unittest.TestCase):
    def test_special_and_alias(self):
        catalog = '\n'.join(f'    ({i}, "{name}", &[]),' for i,name in
            [(5,"Gold Experience Requiem"),(13,"C-Moon"),(59,"Anubis"),(46,"Mr President"),(11,"The Emperor"),(9,"Crazy Diamond")])
        rows = [{"entity":"jojo_starling:"+key,"kind":"stand"} for key in
                ("ger","cmoon","anubis","mr_president","the_emperor")]
        self.assertEqual(mapping(catalog,rows),{5:"ger",13:"cmoon"})

    def test_server_routes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            base=root/"data/jojomod/function/astra"
            base.mkdir(parents=True)
            (root/"src").mkdir()
            for name in ("load","tick","summon","ability"):
                (base/(name+".mcfunction")).write_text("# base\n")
            (root/"src/catalog.rs").write_text('\n'.join(f'    ({i}, "test{i}", &[]),' for i in range(100,168)))
            rows=[{"entity":f"jojo_starling:test{i}","kind":"stand"} for i in range(100,168)]
            install(root,rows)
            install(root,rows)
            read=lambda n:(base/(n+".mcfunction")).read_text()
            self.assertEqual(read("tick").count("physical/owner"),1)
            self.assertIn("kill @e[tag=astra_bound,scores={a_live=0}]",read("tick"))
            self.assertEqual(read("physical/spawn").count(" run function jojomod:astra/physical/bind"),68)
            owner=read("physical/owner")
            self.assertIn("if score @s a_owner = #current a_owner if score @s a_form = #current a_form",owner)
            self.assertNotIn("@p",owner)
            self.assertIn("if score #found a_live matches 0",read("physical/candidate"))
            self.assertIn("operation @s a_owner = #current a_owner",read("physical/bind"))
