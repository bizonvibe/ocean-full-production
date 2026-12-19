from contextlib import redirect_stdout
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ocean
from pipeline import common, preview, storage


class ReviewTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.project = self.root / 'projects/test'
        self.ch = self.project / 'ch01'
        common.save(self.ch / 'storyboard.json', {'shots': [{'start': 0}], 'tracks': []})
        self.master = self.root / 'video/out/test-ch01.mp4'
        self.master.parent.mkdir(parents=True)
        for mod, attr, path in [(preview, 'ROOT', self.root), (common, 'ROOT', self.root),
                                (common, 'VIDEO', self.root / 'video')]:
            self.enterContext(patch.object(mod, attr, path))

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'needs ffmpeg')
    def test_preview_is_disposable(self):
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=blue:s=1920x1080:r=30',
                        '-f', 'lavfi', '-i', 'sine', '-t', '1', '-c:v', 'libx264', '-c:a', 'aac',
                        self.master], check=True)
        record = dict(inputs=common.fingerprint(self.ch), video=common.digest(self.master), seconds=1)
        with redirect_stdout(io.StringIO()):
            preview.make(self.ch, self.master, record, compact=False)
            self.assertFalse(list((self.root / 'previews').rglob('*.mp4')))
            preview.make(self.ch, self.master, record)
            movie, = (self.root / 'previews').rglob('*.mp4')
            self.assertEqual(preview.streams(movie)['video']['height'], 720)
            self.assertEqual(list(storage.media(self.project)), [self.master])
            self.assertTrue(ocean.current(self.ch, record))
            with patch.object(preview.subprocess, 'run', side_effect=AssertionError):
                preview.make(self.ch, self.master, record)
            self.master.write_bytes(movie.read_bytes())
            self.assertFalse(ocean.current(self.ch, record))

    def test_brief_status(self):
        self.master.write_bytes(b'movie')
        first = dict(inputs=common.fingerprint(self.ch), video=common.digest(self.master),
                     review='ok', approved='ok')
        state = dict(mode='REVIEW', chapters=dict(ch01=first, ch02={}, ch03={}))
        for name in ('ch02', 'ch03'):
            common.save(self.project / name / 'storyboard.json', {'shots': [], 'tracks': []})
        with redirect_stdout(io.StringIO()) as output:
            ocean.status(self.project, state, brief=True)
        self.assertIn('ch02', output.getvalue())
        self.assertNotIn('ch01', output.getvalue())
        self.assertNotIn('ch03', output.getvalue())

    def test_failure_tail(self):
        with self.assertRaisesRegex(ValueError, 'LAST') as ctx:
            common.logged_run('test', sys.executable, '-c', 'print("A"*5000, flush=True); raise SystemExit("LAST")')
        with self.assertRaisesRegex(ValueError, "FIRST"):
            common.logged_run("reverse", sys.executable, "-c", 'print("FIRST"); print("A"*5000); exit(1)')
        self.assertLess(len(str(ctx.exception)), 1800)
        self.assertGreater((self.root / '.cache/logs/test.log').stat().st_size, 5000)
