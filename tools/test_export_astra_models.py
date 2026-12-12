import unittest
from export_astra_models import convert

SOURCE = '''Entry { item: "jojomod:example", sprite: "jojomod:tex", model: model_0 },
fn model_0() -> ModelPart {
    let mut mesh = MeshDefinition::new();
    let root = mesh.root();
    let bone_head = mesh.add_or_replace_child(root, "head", CubeListBuilder::create(), PartPose::ZERO);
    let _ = mesh.add_or_replace_child(bone_head, "box", CubeListBuilder::create().tex_offs(10, 20).set_mirror(true).add_box_with([-4.0f32, -8.0f32, -4.0f32], [8.0f32, 8.0f32, 8.0f32], CubeDeformation::new(0.2f32)), PartPose::offset_and_rotation(1.0f32, 2.0f32, 3.0f32, 0.0f32, 0.0f32, 0.0f32));
    LayerDefinition::create(mesh, 128, 64).bake_root()
}'''
class Converter(unittest.TestCase):
    def test_geometry(self):
        model = convert(SOURCE)["assets/jojomod/astra_models/example.json"]
        self.assertEqual(model["texture"],[128,64])
        self.assertEqual(model["parts"][1]["parent"],1)
        self.assertEqual(model["parts"][1]["pose"][:3],[1,2,3])
        self.assertEqual(model["parts"][1]["cubes"][0]["uv"],[10,20])
        self.assertTrue(model["parts"][1]["cubes"][0]["mirror"])
        self.assertEqual(model["parts"][1]["cubes"][0]["grow"],0.2)
    def test_reject_unknown(self):
        with self.assertRaises(ValueError):
            convert(SOURCE.replace("PartPose::ZERO","unrecognised()"))
if __name__=="__main__":unittest.main()
