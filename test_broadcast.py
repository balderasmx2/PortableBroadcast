import unittest,tempfile,subprocess
from broadcast import *
class Test(unittest.TestCase):
    def test_binding(self):
        for key in PROFILES:
            if key!='demo' and not (ROOT/'private'/(key+'.pdf')).exists():continue
            self.assertEqual(sha(document(key)),PROFILES[key][1])
        with self.assertRaises(ValueError):document('unknown')
    def test_separate(self):
        src=ROOT/subprocess.check_output(['bash','fixture.sh'],text=True).strip()
        first=sha(src);p=create('demo',src)
        before=run(p.name,['inspect','before'])
        self.assertTrue(any(r['status']=='FAIL' for r in before['rows']))
        self.assertIn('1280x1080',run(p.name,['page','1'])['untrusted_text'])
        run(p.name,['patch'])
        with self.assertRaises(ValueError):run(p.name,['review','premature'])
        after=run(p.name,['inspect','after'])
        self.assertEqual([r['check'] for r in after['rows'] if r['status']=='FAIL'],['Active duration'])
        self.assertFalse(run(p.name,['review','Test only'])['clearance'])
        with self.assertRaises(ValueError):run(p.name,['patch'])
        self.assertEqual(sha(src),first)
    def test_unknown(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'ine.pdf';p.write_bytes(b'fake')
            self.assertIn('unmapped',bind(p)[0]['profile'])
    def test_paths(self):
        with self.assertRaises(ValueError):case('../docs')
