import unittest,copy,math,json
import visamovi_core as V
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.p=V.demo_profile()
 def test_norm_invariance(self):
    q=V.fixture("erguer braço","norm",99);a=V.normalize(q)[1];b=copy.deepcopy(q)
    for f in b:
      for k in f["keypoints"]:
        if k:k[0]=k[0]*1.3+.14;k[1]=k[1]*1.3-.03
    z=V.normalize(b)[1]
    self.assertLess(max(V.frame_distance(x["groups"],y["groups"]) for x,y in zip(a,z)),1e-10)
 def test_dtw(self):
    a=V.segment(V.fixture("pinça","a",1))["features"];b=V.segment(V.fixture("pinça","b",2))["features"];c=V.segment(V.fixture("fechar mão","c",3))["features"];self.assertLess(V.dtw_distance(a,b),V.dtw_distance(a,c));self.assertAlmostEqual(V.dtw_distance(a,a),0)
 def test_profile_train_sessions(self):
    self.assertEqual(len(self.p["templates"]),20);self.assertEqual(len({t["session_id"] for t in self.p["templates"]}),20);self.assertEqual(V.validate_profile(self.p),self.p)
 def test_no_consent(self):
    self.assertTrue(V.classify(self.p,V.fixture("pinça","c",2,"no-consent"))["abstain"])
 def test_occlusion(self):
    self.assertTrue(V.classify(self.p,V.fixture("erguer braço","c",2,"occlusion"))["abstain"])
 def test_face_forbidden(self):
    self.assertTrue(V.classify(self.p,V.fixture("pinça","c",2,"face"))["abstain"])
 def test_timestamps(self):
    self.assertTrue(V.classify(self.p,V.fixture("pinça","c",2,"timestamp"))["abstain"])
 def test_unknown_hold(self):
    for var in ("no-hold","no-tail","warp"):
      self.assertTrue(V.classify(self.p,V.fixture("pinça","c",2,var))["abstain"])
 def test_replay_training_id(self):
    self.assertTrue(V.classify(self.p,V.fixture("erguer braço","train-0-0",222))["abstain"])
 def test_lowconfidence(self):
    self.assertTrue(V.classify(self.p,V.fixture("pinça","c",2,"lowconfidence"))["abstain"])
 def test_unregistered_command(self):
    p=copy.deepcopy(self.p);self.assertRaises(ValueError,V.bind,p,"pinça","press_key_ctrl")
 def test_gate_strict(self):
    seq=V.fixture("pinça","gate-a",222);e=V.classify(self.p,seq);self.assertFalse(e["abstain"]);g=V.Gate()
    self.assertFalse(g.emit(self.p,e,seq=seq)["accepted"]);g.arm(True,self.p)
    self.assertFalse(g.emit(self.p,e,scope="real",seq=seq)["accepted"])
    r=g.emit(self.p,e,now=10.,seq=seq);self.assertTrue(r["accepted"]);self.assertFalse(r["executed"])
    self.assertFalse(g.emit(self.p,e,now=20.,seq=seq)["accepted"])
    seq2=V.fixture("pinça","gate-b",223);e2=V.classify(self.p,seq2);self.assertFalse(g.emit(self.p,e2,now=10.2,seq=seq2)["accepted"]);self.assertTrue(g.emit(self.p,e2,now=12.,seq=seq2)["accepted"])
 def test_gate_weak_or_forged(self):
    seq=V.fixture("pinça","gate-c",333);e=V.classify(self.p,seq);g=V.Gate();g.arm(True,self.p)
    for bad in (dict(e,confidence=.2),dict(e,schema="arbitrary"),dict(e,evidence="wrong"),dict(e,margin=.01),dict(e,hold_seconds=.1),dict(e,abstain=True)):
      self.assertFalse(g.emit(self.p,bad,seq=seq)["accepted"])
 def test_profile_roundtrip(self):
    p=json.loads(json.dumps(self.p));self.assertEqual(V.validate_profile(p),self.p)
    q=copy.deepcopy(p);q["templates"][0]["frames"][0][0][0][0]+=1.;self.assertRaises(ValueError,V.validate_profile,q)
 def test_native_votra_timing(self):
    C=V.votra_clock()
    if C is None:self.skipTest("VOTRA opcional não redistribuído")
    c=C(file_source=True,fps=25.);self.assertEqual(c.sample(0,0),(0.,"video_nominal_fps"));self.assertEqual(c.sample(1,.99),(.04,"video_nominal_fps"));self.assertRaises(ValueError,c.sample,1,2)
 def test_fixture_gate_metrics(self):
    r=V.evaluate(5000);self.assertEqual(r["false_action_fixture"],0);self.assertGreaterEqual(r["precision"],.95);self.assertGreaterEqual(r["recall"],.90);self.assertEqual(r["physical_actions"],0);self.assertEqual(r["sessions"],88)
if __name__=="__main__":unittest.main(verbosity=2)
