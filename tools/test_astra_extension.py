"""Trace a subset of scoreboard commands from the shipped ZIP, without a game client."""
from pathlib import Path
from zipfile import ZipFile
import re
import unittest

PACK=Path(__file__).resolve().parents[1]/"packs/Astra-Poderes.zip"

class ExtensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(PACK) as f:
            assert f.testzip() is None
            cls.programs={p.split("/function/")[1][:-11]:f.read(p).decode().splitlines()
                          for p in f.namelist() if p.endswith(".mcfunction")}

    def run_fn(self,fn,state):
        for cmd in self.programs[fn]:
            if cmd.startswith("execute "):
                tests,cmd=cmd[8:].split(" run ")
                ok=True
                for match in re.finditer(r"(if|unless) (.*?)(?= if | unless | at @s|$)",tests):
                    cond=match[2].split()
                    if cond[0]=="entity":
                        val=state.get("spectator",False)
                    elif cond[3]=="=":
                        val=state.get(cond[2])==state[cond[5]]
                    else:
                        a,sep,b=cond[4].partition("..")
                        val=state.get(cond[2],-1)
                        val=val==int(a) if not sep else int(a)<=val<=int(b or 999999)
                    ok &= (match[1]=="if")==val
                if not ok:
                    continue
            if cmd.startswith("function astraplus:"):
                self.run_fn(cmd.split(":")[1],state)
            elif cmd.startswith("scoreboard players "):
                parts=cmd.split()
                op,key=parts[2],parts[4]
                if op=="operation":
                    state[key]=state[parts[-1]]
                elif op=="remove":
                    state[key]-=int(parts[-1])
                else:
                    self.assertEqual(op,"set")
                    state[key]=int(parts[-1])
            elif cmd.startswith("effect give "):
                state["effects"]=state.get("effects",0)+1
            else:
                self.assertIn(cmd.split()[0],["title","particle","playsound","tellraw"])

    def player(self,i=15):
        return dict(jstand=i,jslot=2,jon=1,jcdact=0,jenergy=100,jold=0)

    def activate(self,p):
        self.run_fn("astra/powers/extension",p)

    def test_local_field_two_players(self):
        a,b=self.player(),self.player(14)
        self.activate(a)
        self.activate(b)
        self.assertEqual(a["jenergy"],60)
        self.assertEqual(a["ap_wait"],200)
        self.assertEqual(a["jcdact"],40)
        self.activate(b)
        self.assertEqual(b["ap_remaining"],0)
        self.assertEqual(b["jenergy"],60)
        for _ in range(80):
            self.run_fn("field_tick",a)
        self.assertEqual(a["effects"],14)
        self.assertEqual(a["ap_remaining"],0)
        a["jcdact"]=0
        self.activate(a)
        self.assertEqual(a["jenergy"],60)
        self.assertNotIn("effects",b)

    def test_reject_invalid_activation(self):
        for invalid in [dict(jon=0),dict(jslot=1),dict(jenergy=39),dict(jcdact=1),dict(spectator=True)]:
            p=self.player()
            p.update(invalid)
            self.activate(p)
            self.assertNotIn("ap_remaining",p)

    def test_cancel_on_change(self):
        for update in [dict(jon=0),dict(jstand=14),dict(spectator=True)]:
            p=self.player()
            self.activate(p)
            p.update(update)
            self.run_fn("field_tick",p)
            self.assertEqual(p["ap_remaining"],0)
            self.assertNotIn("effects",p)

    def test_every_assignment_and_targets(self):
        entries=self.programs["astra/powers/extension"]
        self.assertEqual(len(entries),85)
        seen=set()
        for line in entries:
            i,s=map(int,re.findall(r"matches (\d+)",line))
            self.assertNotIn((i,s),seen)
            seen.add((i,s))
            p=self.player(i)
            p["jslot"]=s
            self.activate(p)
            self.assertLess(p["jenergy"],100)
            self.assertEqual(p["jold"],3)
            self.assertLessEqual(p["jcdact"],40)
        for lines in self.programs.values():
            for cmd in lines:
                self.assertNotIn("tick freeze",cmd)
                self.assertNotIn("NoAI",cmd)
                if cmd.startswith("effect give ") and not cmd.startswith("effect give @s "):
                    self.assertIn("@e[type=#jojomod:targets,tag=!astra_bound,distance=..",cmd)
                    self.assertIn("limit=12]",cmd)

