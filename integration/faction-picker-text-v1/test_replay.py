import os, sys, tempfile, unittest, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import replay

SCENE = 'playable\n england\n cahokia\n castile\nend\nnonplayable\n slave\nend\n'


def u16(t):
    return replay.encode(t)


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.text = os.path.join(self.d, 'text'); os.makedirs(self.text)
        open(os.path.join(self.text, 'expanded.txt'), 'wb').write(u16('¬ x\r\n{ENGLAND_STRENGTH}a\r\n{ENGLAND_WEAKNESS}b\r\n{ENGLAND_UNIT}c\r\n'))
        open(os.path.join(self.text, 'campaign_descriptions.txt'), 'wb').write(u16('{IMPERIAL_CAMPAIGN_ENGLAND_TITLE}E\r\n{IMPERIAL_CAMPAIGN_ENGLAND_DESCR}F\r\n'))
        self.scene = os.path.join(self.d, 'descr_strat.txt'); open(self.scene, 'w').write(SCENE)

    def tearDown(self):
        shutil.rmtree(self.d)

    def run_fwd(self, src, out):
        return replay.main(['--text-dir', src, '--scene', self.scene, '--output-new', out])

    def test_forward_adds_only_missing_and_inverse_restores(self):
        out = os.path.join(self.d, 'out')
        self.assertEqual(self.run_fwd(self.text, out), 0)
        t = replay.decode(open(os.path.join(out, 'expanded.txt'), 'rb').read(), 'x')
        self.assertIn('{CAHOKIA_STRENGTH}', t); self.assertIn('{CASTILE_UNIT}Knights of Santiago\r\n', t)
        self.assertEqual(t.count('{ENGLAND_STRENGTH}'), 1)
        c = replay.decode(open(os.path.join(out, 'campaign_descriptions.txt'), 'rb').read(), 'x')
        self.assertIn('{IMPERIAL_CAMPAIGN_CASTILE_TITLE}Castile - Kingdom of Castile\r\n', c)
        self.assertNotIn('\n\n', c.replace('\r\n', '\x00'))
        back = os.path.join(self.d, 'back')
        replay.main(['--text-dir', out, '--scene', self.scene, '--output-new', back, '--inverse'])
        for n in ('expanded.txt', 'campaign_descriptions.txt'):
            self.assertEqual(open(os.path.join(back, n), 'rb').read(), open(os.path.join(self.text, n), 'rb').read())

    def test_second_forward_is_noop(self):
        out = os.path.join(self.d, 'out'); self.run_fwd(self.text, out)
        out2 = os.path.join(self.d, 'out2'); self.run_fwd(out, out2)
        for n in ('expanded.txt', 'campaign_descriptions.txt'):
            self.assertEqual(open(os.path.join(out, n), 'rb').read(), open(os.path.join(out2, n), 'rb').read())

    def test_refuses_existing_output(self):
        os.makedirs(os.path.join(self.d, 'out'))
        with self.assertRaises(SystemExit):
            self.run_fwd(self.text, os.path.join(self.d, 'out'))


if __name__ == '__main__':
    unittest.main()
