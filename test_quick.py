import unittest,tempfile,subprocess
from unittest.mock import patch
from pathlib import Path
import quick,learning
from demo_spec import training_bytes,demo_bytes

class QuickTest(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        m=patch.object(learning,'DB',Path(folder.name))
        m.start();self.addCleanup(m.stop)
        src=quick.ROOT/subprocess.check_output(['bash','fixture.sh','1.001'],text=True).strip()
        with patch('quick.subprocess.run',return_value=subprocess.CompletedProcess([],0,str(src)+'\n')):
            self.master=quick.choose()['ticket']

    def test_only(self):
        req=dict(spec=quick.read_spec(training_bytes())['ticket'],master=self.master,repair=False)
        with self.assertRaises(ValueError):quick.scan(req)
        p=quick.scan(dict(req,confirm=True))
        self.assertFalse((p/'candidate').exists())
        self.assertTrue(quick.load(p/'report.json')['can_patch'])

    def test_conflicts(self):
        r=quick.read_spec(demo_bytes(['MOV or MXF','Stereo PCM 16 bits 48 kHz']))
        self.assertTrue(r['limited'])
        p=quick.scan(dict(spec=r['ticket'],master=self.master,repair=True,confirm=True))
        self.assertFalse((p/'candidate').exists())
        self.assertFalse(quick.load(p/'report.json')['can_patch'])
        self.assertIn('Multiple options',(p/'checks.csv').read_text())
