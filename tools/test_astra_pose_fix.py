import math
import unittest
import astra_pose_fix as pose


class PoseTests(unittest.TestCase):
    def test_identity_and_nontrivial_bind(self):
        q=(0.,0.,.6,.8)
        for w in (0.,.18,1.):
            for a,b in zip(q,pose.rotation(q,q,w)):
                self.assertAlmostEqual(a,b)
        reflected=pose.rotation(q,pose.mul(q,(.6,0.,0.,.8)),1.)
        for a,b in zip(reflected,pose.mul(q,(-.6,0.,0.,.8))):
            self.assertAlmostEqual(a,b)

    def test_shortest_arc(self):
        for w in (0.,.18,.8,1.):
            a=pose.rotation((0,0,0,1),(0,.6,0,.8),w)
            b=pose.rotation((0,0,0,1),(0,-.6,0,-.8),w)
            self.assertEqual(a,b)
            self.assertAlmostEqual(math.hypot(*a),1.)

    def test_no_guess_on_invalid_format(self):
        with self.assertRaises(ValueError):
            pose.transform(b"xxxx","gold_experience")
