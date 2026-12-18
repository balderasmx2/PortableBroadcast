import unittest,subprocess
from pathlib import Path
from demo_spec import training_bytes
import quick,dispatch,broadcast as bc

class AgentTest(unittest.TestCase):
    def setUp(self):
        self.src=bc.ROOT/subprocess.check_output(['bash','fixture.sh','1.001'],text=True).strip()
        ticket=quick.register_master(self.src)['ticket']
        req=dict(master=ticket,spec=quick.read_spec(training_bytes())['ticket'],confirm=True,repair=True)
        self.p=quick.scan(req,agent=True)
        self.go=lambda *a:bc.run(self.p.name,list(a))

    def test_agent_drives(self):
        self.assertFalse((self.p/'report.json').exists())
        self.go()
        with self.assertRaises(ValueError):self.go('patch')
        self.go('inspect','before')
        self.assertFalse((self.p/'candidate').exists())
        with self.assertRaises(ValueError):self.go('patch')
        self.go('page','1')
        self.go('patch')
        with self.assertRaises(ValueError):self.go('review','Too early')
        self.go('inspect','after')
        self.assertFalse(self.go('review','Fixture only')['clearance'])
        self.assertEqual(dispatch.status(self.p)['state'],'complete')
        with self.assertRaises(ValueError):self.go('review','Again')

    def test_decline(self):
        self.go('inspect','before')
        self.go('page','1')
        self.go('review','Duration mismatch. Ask for a new export.')
        self.assertFalse((self.p/'candidate').exists())
