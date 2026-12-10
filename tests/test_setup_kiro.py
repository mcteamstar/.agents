"""Tests for sync_mcp_kiro() enabled/disabled state handling.

Run with: python3 -m unittest discover -s tests -v
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = '''
import sys
from pathlib import Path
from unittest.mock import patch
isolated_home, script, *args = sys.argv[1:]
sys.argv = [script, *args]
with patch('pathlib.Path.home', return_value=Path(isolated_home)):
    import runpy
    runpy.run_path(script, run_name='__main__')
'''


class KiroMcpSyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='executor-tests-kiro-', dir='/tmp')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.repo = self.base / 'executor'
        self.user_dir = self.base / 'user'
        self.user_dir.mkdir()
        self.repo.mkdir()
        shutil.copy2(ROOT / 'setup', self.repo / 'setup')
        for name in ('mcp', 'context', 'skills', 'plugins'):
            (self.repo / name).mkdir(parents=True)
        # Minimal context file so link_context doesn't error
        (self.repo / 'context/example.md').write_text('Standing instructions\n')
        # Minimal kiro agents template so sync_tool_aliases_kiro can bootstrap
        kiro_agents = self.repo / 'config' / 'kiro' / 'agents'
        kiro_agents.mkdir(parents=True)
        (kiro_agents / 'general.json').write_text(json.dumps({'toolAliases': {}}))
        # Base servers (transport only, no enabled flag)
        self.save_mcp('servers.json', {
            'carrier': {'url': 'http://example.invalid/mcp'},
            'nexus':   {'command': 'nexus-server', 'args': ['stdio']},
            'arbiter': {'command': 'arbiter-server', 'args': ['stdio']},
        })

    def save_mcp(self, name, data):
        (self.repo / 'mcp' / name).write_text(json.dumps(data))

    def write_existing_kiro_mcp(self, servers):
        target = self.user_dir / '.kiro' / 'settings'
        target.mkdir(parents=True)
        (target / 'mcp.json').write_text(json.dumps({'mcpServers': servers}))

    def run_setup(self, *args):
        result = subprocess.run(
            [sys.executable, '-c', BOOTSTRAP, str(self.user_dir), str(self.repo / 'setup'), *args],
            text=True, capture_output=True, timeout=15, cwd=self.base,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def read_kiro_mcp(self):
        path = self.user_dir / '.kiro' / 'settings' / 'mcp.json'
        return json.loads(path.read_text())['mcpServers']

    # --- explicit declaration tests ---

    def test_explicit_enabled_true_enables_server(self):
        self.save_mcp('kiro.servers.json', {'carrier': {'enabled': True}})
        self.run_setup('kiro')
        servers = self.read_kiro_mcp()
        self.assertNotIn('disabled', servers['carrier'])

    def test_explicit_enabled_false_disables_server(self):
        self.save_mcp('kiro.servers.json', {'nexus': {'enabled': False}})
        self.run_setup('kiro')
        servers = self.read_kiro_mcp()
        self.assertTrue(servers['nexus']['disabled'])

    def test_explicit_declaration_overrides_existing_enabled_state(self):
        # Server is currently enabled in mcp.json — explicit enabled:false must win
        self.write_existing_kiro_mcp({'carrier': {}})  # no disabled key = enabled
        self.save_mcp('kiro.servers.json', {'carrier': {'enabled': False}})
        self.run_setup('kiro')
        servers = self.read_kiro_mcp()
        self.assertTrue(servers['carrier']['disabled'])

    def test_explicit_declaration_overrides_existing_disabled_state(self):
        # Server is currently disabled in mcp.json — explicit enabled:true must win
        self.write_existing_kiro_mcp({'carrier': {'disabled': True}})
        self.save_mcp('kiro.servers.json', {'carrier': {'enabled': True}})
        self.run_setup('kiro')
        servers = self.read_kiro_mcp()
        self.assertNotIn('disabled', servers['carrier'])

    # --- preserve existing state tests ---

    def test_no_declaration_preserves_existing_enabled(self):
        # Server has no enabled key in catalogue; it's currently enabled → must stay enabled
        self.write_existing_kiro_mcp({'arbiter': {}})  # no disabled key = enabled
        self.save_mcp('kiro.servers.json', {})
        self.run_setup('kiro')
        servers = self.read_kiro_mcp()
        self.assertNotIn('disabled', servers['arbiter'])

    def test_no_declaration_preserves_existing_disabled(self):
        # Server has no enabled key in catalogue; it's currently disabled → must stay disabled
        self.write_existing_kiro_mcp({'arbiter': {'disabled': True}})
        self.save_mcp('kiro.servers.json', {})
        self.run_setup('kiro')
        servers = self.read_kiro_mcp()
        self.assertTrue(servers['arbiter']['disabled'])

    def test_idempotent_preserve_across_multiple_runs(self):
        # Manually enable arbiter, then run setup twice — must stay enabled both times
        self.write_existing_kiro_mcp({'arbiter': {}})
        self.save_mcp('kiro.servers.json', {})
        self.run_setup('kiro')
        self.assertNotIn('disabled', self.read_kiro_mcp()['arbiter'])
        self.run_setup('kiro')
        self.assertNotIn('disabled', self.read_kiro_mcp()['arbiter'])

    # --- new server default tests ---

    def test_new_server_with_no_existing_file_defaults_disabled(self):
        # No existing mcp.json at all, no enabled in catalogue → disabled
        self.save_mcp('kiro.servers.json', {})
        self.run_setup('kiro')
        servers = self.read_kiro_mcp()
        self.assertTrue(servers['carrier']['disabled'])
        self.assertTrue(servers['nexus']['disabled'])
        self.assertTrue(servers['arbiter']['disabled'])

    def test_new_server_not_in_existing_file_defaults_disabled(self):
        # mcp.json exists for other servers but new server isn't in it → disabled
        self.write_existing_kiro_mcp({'carrier': {}})
        self.save_mcp('kiro.servers.json', {})
        self.run_setup('kiro')
        servers = self.read_kiro_mcp()
        # nexus and arbiter are new (not in existing) → disabled
        self.assertTrue(servers['nexus']['disabled'])
        self.assertTrue(servers['arbiter']['disabled'])
        # carrier was in existing and enabled → preserved
        self.assertNotIn('disabled', servers['carrier'])


if __name__ == '__main__':
    unittest.main()
