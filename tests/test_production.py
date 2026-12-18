import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ocean
from pipeline import quality, storage
from pipeline.common import ROOT, chapters, digest, fingerprint, read, save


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

    def test_clean_voice_runner_reconstructs_approved_inputs(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            project = Path(tmp)
            first = project / 'ch01'
            first.mkdir()
            second = project / 'ch02'
            second.mkdir()
            audio = first / 'voice.wav'
            audio.write_bytes(b'voice')
            text = first / 'voice.txt'
            text.write_text('Первая глава')
            state = {'mode': 'REVIEW', 'chapters': {
                'ch01': dict(inputs=fingerprint(first), video='approved', approved='yes', review='ok')}}
            mp4 = ocean.output(project, 'ch01')
            save(project / 'media.json', {str(mp4.relative_to(ROOT)): 'approved',
                                          str(audio.relative_to(ROOT)): digest(audio)})
            audio.unlink()
            ocean.check_gate(second, state, archived=True)
            text.write_text('Изменённая глава')
            with self.assertRaises(ValueError):
                ocean.check_gate(second, state, archived=True)

    @patch('pipeline.storage.remote_storage.sync')
    @patch('pipeline.storage.local_access', return_value=False)
    def test_backup_and_restore_without_local_secrets(self, access, remote):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            project = Path(tmp)
            ch = project / 'ch01'
            ch.mkdir()
            audio = ch / 'voice.wav'
            audio.write_bytes(b'voice')
            objects = {audio: digest(audio)}
            storage.sync(project)
            remote.assert_called_once_with(project, objects)
            audio.unlink()
            storage.sync(project, restore=True)
            remote.assert_called_with(project, objects, restore=True)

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
