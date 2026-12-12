import tempfile, unittest, zipfile
from pathlib import Path
from astra_mod_route import route
class RouteTest(unittest.TestCase):
    def test_routes(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.smod",Path(d)/"b.smod"
            def write(p,v,texture,code):
                with zipfile.ZipFile(p,"w") as z:
                    z.writestr("sunrise-mod.toml",f'id="jojo"\nversion="{v}"\n')
                    z.writestr("assets/jojo/test.png",texture)
                    z.writestr("src/lib.rs",code)
            write(a,"1","a","old");write(b,"2","b","old")
            self.assertEqual(route(a,b)["route"],"engine_validation_required")
            self.assertEqual(route(a,b,external_data_verified=True)["route"],"mod_only_candidate")
            write(b,"2","b","new")
            self.assertEqual(route(a,b,external_data_verified=True)["route"],"native_build_required")
            self.assertEqual(route(a,a)["route"],"unchanged")
    def test_unsafe(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.smod"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("../escape","bad")
            with self.assertRaises(ValueError):route(p,p)
if __name__=="__main__":unittest.main()
