import unittest
import astra_powers
import tempfile
from pathlib import Path
from astra_summons import mapping, install

class Summons(unittest.TestCase):
    def test_power_selection_obeys_original_slots(self):
        catalog = '''(1, "King Crimson", &["Invocar / recolher", "Apagar o tempo", "Ataque do Stand"]),
        (9, "Crazy Diamond", &["Ataque do Stand"]),
        (68, "The World Over Heaven", &["Invocar / recolher", "Restaurar energia", "Ataque do Stand"]),'''
        self.assertEqual(list(astra_powers.routes(catalog,{1,68})),
                         [(1,3,"strike"),(68,2,"recharge"),(68,3,"strike")])

    def test_power_cost_and_targets(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"src").mkdir()
            (root/"src/catalog.rs").write_text('(1, "King Crimson", &["Ataque do Stand"]),')
            p=root/"data/jojomod/function/astra"
            p.mkdir(parents=True)
            a=p/"ability.mcfunction"
            a.write_text("execute if score @s jold matches 0 run tellraw @s {}")
            astra_powers.install(root,{1})
            astra_powers.install(root,{1})
            self.assertEqual(a.read_text().count("powers/dispatch"),1)
            self.assertIn("jcdact matches 0 if score @s jenergy matches 6..",(p/"powers/strike.mcfunction").read_text())
            for line in (p/"powers/strike_cast.mcfunction").read_text().splitlines():
                if "run damage" in line:
                    self.assertIn("type=#jojomod:targets,tag=!astra_bound,sort=nearest,limit=1",line)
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
