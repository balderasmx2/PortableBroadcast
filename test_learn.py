import unittest,subprocess,tempfile
from unittest.mock import patch
from demo_spec import demo_bytes
import learning,broadcast
from pathlib import Path

from demo_spec import training_bytes as sample

class TestLearning(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        p=patch.object(learning,'DB',Path(folder.name))
        p.start();self.addCleanup(p.stop)
    def activate(self,d):
        return learning.approve(d['id'],'Channel 8',{k:0 for k in d['hits']})
    def test_approval(self):
        d=learning.learn(sample())
        self.assertFalse(learning.listings())
        self.assertIn('ProRes',learning.agent(d['id'],['page','1'])['untrusted_text'])
        self.assertFalse(learning.agent(d['id'],['advise','Check duration'])['approved'])
        with self.assertRaises(ValueError):learning.approve(d['id'],'Test',{'Wrapper':10})
        key=self.activate(d)
        self.assertEqual(learning.profile(key)['rules']['Frame rate']['value'],'60000/1001')
        (learning.DB/d['id']/'source.pdf').write_bytes(b'changed')
        with self.assertRaises(ValueError):learning.profile(key)
    def test_conflict(self):
        d=learning.learn(demo_bytes(['QuickTime MOV or MXF','Audio PCM 24 bits stereo 48 kHz']))
        self.assertTrue(learning.profile(self.activate(d))['restricted'])
        self.assertFalse(learning.extract(['No H264.','Do not use MOV.']))
        self.assertFalse(learning.extract(['']))
        with self.assertRaises(ValueError):learning.learn(b'invalid')
    def test_spanish(self):
        hits=learning.extract(['Sonoridad integrada -24 ± 2 LUFS. Audio PCM 24 bits 48,000 Hz estéreo.'])
        for k,v in [('Program loudness','-24.0'),('Sample rate','48000'),('Audio layout','Stereo'),('Loudness tolerance','2.0')]:
            self.assertEqual(hits[k][0]['value'],v)
    def test_qc_only(self):
        d=learning.learn(demo_bytes(['MOV or MXF','Audio PCM 16 bits stereo 48 kHz']))
        key=self.activate(d)
        src=broadcast.ROOT/subprocess.check_output(['bash','fixture.sh','1.001'],text=True).strip()
        p=broadcast.create(key,src)
        self.assertFalse(broadcast.run(p.name,[])['can_patch'])
        with self.assertRaises(ValueError):broadcast.run(p.name,['patch'])
        self.assertFalse((p/'candidate').exists())
    def test_repair(self):
        d=learning.learn(sample());key=self.activate(d)
        src=broadcast.ROOT/subprocess.check_output(['bash','fixture.sh','1.001'],text=True).strip()
        old=learning.sha(src)
        p=broadcast.create(key,src)
        broadcast.run(p.name,['inspect','before'])
        broadcast.run(p.name,['patch'])
        after=broadcast.run(p.name,['inspect','after'])
        self.assertEqual([x['check'] for x in after['rows'] if x['status']=='FAIL'],['Active duration'])
        self.assertEqual(old,learning.sha(src))
        self.assertFalse(after['clearance'])
