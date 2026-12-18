import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ocean
from pipeline import quality
from pipeline.common import chapters, digest, fingerprint, read, save


class ProductionTest(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        root = Path(workspace.name)
        script = root / 'input.md'
        script.write_text('# Море\n## Глава 1. Начало\nТекст\nГлава 2\nТекст')
        self.project = root / 'ocean'
        ocean.initialize(self.project, script, 'REVIEW')
        self.first, self.second = chapters(self.project)
        self.state = read(self.project / 'production.json')

    def test_gate_and_revision(self):
        mp4 = self.project / 'test.mp4'
        mp4.write_bytes(b'test')
        with patch.object(ocean, 'output', return_value=mp4):
            with self.assertRaises(ValueError):
                ocean.check_gate(self.second, self.state)
            self.state['chapters']['ch01'] = dict(inputs=fingerprint(self.first), video=digest(mp4),
                                                  review='verified', approved='yes')
            ocean.check_gate(self.second, self.state)
            (self.first / 'voice/voice.txt').write_text('Правка')
            with self.assertRaises(ValueError):
                ocean.check_gate(self.second, self.state)
        self.assertFalse(ocean.needs_approval('REVIEW', self.second))
        self.assertTrue(ocean.needs_approval('MANUAL', self.second))
        self.assertFalse(ocean.needs_approval('AUTO', self.first))

    def test_renamed_duplicate(self):
        for ch in chapters(self.project):
            board = read(ch / 'storyboard.json')
            board['shots'] = [dict(kind='video', source='same URL', file=ch.name + '.mp4')]
            save(ch / 'storyboard.json', board)
        with self.assertRaisesRegex(ValueError, 'Повтор видео'):
            quality.check_reuse(self.project)

    @patch('pipeline.quality.subprocess.check_output')
    def test_concat_timestamp_collapse(self, probe):
        probe.return_value = '6.066667\n6.100000\n6.133333\n'
        quality.check_timestamps('test.mp4')
        probe.return_value = '6.066667\n6.100000\n6.100011\n'
        with self.assertRaisesRegex(ValueError, '30 fps'):
            quality.check_timestamps('broken.mp4')

    def test_resume_keeps_script(self):
        path = self.project / 'scenario.md'
        original = digest(path)
        with self.assertRaises(ValueError):
            ocean.initialize(self.project, path, 'AUTO')
        self.assertEqual(digest(path), original)
