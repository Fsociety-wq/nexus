"""Render original icons/clock and verify live reduced-motion interruption."""
import shutil, subprocess, tempfile, unittest
from pathlib import Path
from test_foundation import LaunchTests, ROOT
fixture = LaunchTests.fixture
del LaunchTests

class VisualTests(unittest.TestCase):
    def test_visual_components_and_motion_accessibility(self):
        if not shutil.which('quickshell'):
            self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as directory:
            env, _ = fixture(self, Path(directory))
            result = subprocess.run(['quickshell', '--no-color', '-p', str(ROOT/'visual-test.qml')], env=env, capture_output=True, text=True, timeout=15)
            output = result.stdout + result.stderr
            self.assertIn('VISUAL_PASS', output, output)
            for failure in ('VISUAL_FAIL', 'WARN scene:', 'ReferenceError:', 'Error:'):
                self.assertNotIn(failure, output, output)
