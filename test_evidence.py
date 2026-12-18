import unittest
from evidence import totals,validate_reason
from patch import plan
from unittest.mock import patch

class TestEvidence(unittest.TestCase):
    def setUp(self):
        self.report=dict(before=dict(rows=[dict(check=k,status='FAIL') for k in 'abcdefg'],
                                     streams=[dict(codec_type='audio',channels=2),dict(codec_type='data',codec_tag_string='rtmd')]),
                         after=dict(rows=[dict(check=k,status='PASS') for k in 'abcdefg']+[dict(check='duration',status='REVIEW')]))

    def test_counts(self):
        self.assertEqual(totals(self.report)['fixed'],7)
        with self.assertRaises(ValueError):validate_reason(self.report,'Corrected 8 measured failures')
        self.assertEqual(validate_reason(self.report,'Corrected 7 measured failures')['manual'],1)
        with self.assertRaises(ValueError):validate_reason(self.report,'Preserve 5.1 ancillary layer')

    def test_unknown_extra_stays_blocked(self):
        with patch('patch.probe',return_value=dict(streams=[dict(codec_type='video'),dict(codec_type='audio',channels=2),dict(codec_type='data',codec_tag_string='other')])):
            with self.assertRaisesRegex(ValueError,'ancillary'):plan('src','custom-test',self.report['before'])

    def test_partial_preserves_cadence(self):
        import broadcast,learning,subprocess,tempfile,qc
        from demo_spec import training_bytes
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder, patch.object(learning,'DB',Path(folder)):
            sheet=learning.learn(training_bytes())
            key=learning.approve(sheet['id'],'Camera test',{k:0 for k in sheet['hits']})
            src=Path(folder)/'camera.mov'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=640x360:r=24000/1001','-f','lavfi','-i','sine=frequency=500:sample_rate=48000','-ac','2','-t','1.001','-c:v','libx264','-c:a','pcm_s16be',str(src)],check=True)
            info=qc.probe(src)
            info['streams'].append(dict(codec_type='data',codec_tag_string='rtmd'))
            info['streams'][1].pop('channel_layout',None)
            with patch('qc.probe',return_value=info),patch('patch.probe',return_value=info):
                original=qc.check(src,key)
                args,notes=plan(src,key,original)
                self.assertTrue(any('RTMD' in note for note in notes))
                self.assertNotIn('-r',args)
                self.assertNotIn('-ac',args)
            p=broadcast.create(key,src)
            broadcast.run(p.name,['patch'])
            after=broadcast.run(p.name,['inspect','after'])
            self.assertEqual(set(after['measurements']['open_checks']),{'Frame rate','Active duration'})
            self.assertIn('Video codec',after['measurements']['fixed_checks'])
            self.assertFalse(after['clearance'])
