import unittest,copy
import visamovi_core as V
class GateR3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.profile=V.demo_profile()
    def setUp(self):
        self.p=copy.deepcopy(self.profile);self.seq=V.fixture("pinça","r3-test",123456)
        self.e=V.classify(self.p,self.seq);self.assertFalse(self.e["abstain"])
        self.g=V.Gate();self.g.arm(True,self.p)
    def test_no_sequence_no_acceptance(self):
        self.assertFalse(self.g.emit(self.p,self.e,now=10)["accepted"])
        self.assertIsNone(V.resolve_binding(self.p,self.e))
    def test_nan_and_forged(self):
        for key in ("hold_seconds","margin","confidence","end_ts","distance"):
            x=dict(self.e,**{key:float("nan")})
            self.assertFalse(self.g.emit(self.p,x,now=10,seq=self.seq)["accepted"])
        x=dict(self.e,evidence="f"*64)
        self.assertFalse(self.g.emit(self.p,x,now=10,seq=self.seq)["accepted"])
        self.assertFalse(self.g.emit(self.p,dict(self.e,label="erguer braço"),now=10,seq=self.seq)["accepted"])
    def test_source_consent_revoked(self):
        src=copy.deepcopy(self.seq);src[1]["consent"]=False
        self.assertFalse(self.g.emit(self.p,self.e,now=10,seq=src)["accepted"])
        mixed=copy.deepcopy(self.seq);mixed[1]["source"]="offline_authorized"
        self.assertTrue(V.classify(self.p,mixed)["abstain"])
    def test_content_replay_renamed(self):
        one=self.g.emit(self.p,self.e,now=10,seq=self.seq);self.assertTrue(one["accepted"]);self.assertFalse(one["executed"])
        src=copy.deepcopy(self.seq)
        for f in src:f["session_id"]="replay-renamed"
        x=V.classify(self.p,src);self.assertFalse(x["abstain"]);self.assertEqual(x["evidence"],self.e["evidence"])
        self.assertFalse(self.g.emit(self.p,x,now=15,seq=src)["accepted"])
    def test_profile_change_requires_rearm(self):
        V.bind(self.p,"pinça","simular.voltar")
        x=V.classify(self.p,self.seq)
        self.assertFalse(self.g.emit(self.p,x,now=10,seq=self.seq)["accepted"]);self.assertFalse(self.g.active)
        self.g.arm(True,self.p);self.assertTrue(self.g.emit(self.p,x,now=12,seq=self.seq)["accepted"])
    def test_stale_result_after_rearm(self):
        V.bind(self.p,"pinça","simular.voltar");self.g.arm(True,self.p)
        self.assertFalse(self.g.emit(self.p,self.e,now=10,seq=self.seq)["accepted"])
    def test_untrusted_profile_and_arm(self):
        g=V.Gate();g.arm(True);self.assertFalse(g.active)
        self.assertFalse(g.emit(self.p,self.e,now=10,seq=self.seq)["accepted"])
if __name__=="__main__":unittest.main()
