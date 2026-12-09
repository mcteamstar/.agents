"""Shared test scaffolding for .agents setup tests.

Provides McpSyncBase (isolated tmp dir + repo), HARNESS_CONFIG path map,
BOOTSTRAP runner, and read_mcp_servers helper.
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
import runpy, sys
from pathlib import Path
from unittest.mock import patch
isolated_home, script, *args = sys.argv[1:]
sys.argv = [script, *args]
with patch('pathlib.Path.home', return_value=Path(isolated_home)):
    runpy.run_path(script, run_name='__main__')
'''

# Two servers: one stdio, one remote. Neither has an enabled field by default.
BASE_SERVERS = {
    'alpha': {'command': 'alpha-server', 'args': ['--stdio']},
    'beta':  {'url': 'http://example.invalid/mcp'},
}

# Where each harness writes its MCP config, relative to user_dir.
HARNESS_CONFIG = {
    'kiro':        '.kiro/settings/mcp.json',
    'claude':      '.claude.json',
    'opencode':    '.config/opencode/opencode.json',
    'antigravity': '.gemini/config/mcp_config.json',
}


def read_mcp_servers(harness, doc):
    """Extract the server map from a parsed harness config dict."""
    if harness == 'opencode':
        return doc.get('mcp', {}).get('servers', {})
    return doc.get('mcpServers', {})


class McpSyncBase(unittest.TestCase):
    """Isolated tmp dir, fake repo, and fake user home for setup tests."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='agents-tests-', dir='/tmp')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.repo = self.base / 'agents'
        self.user_dir = self.base / 'user'
        self.user_dir.mkdir()
        self.repo.mkdir()
        shutil.copy2(ROOT / 'setup', self.repo / 'setup')
        for name in ('mcp', 'context', 'skills', 'plugins'):
            (self.repo / name).mkdir(parents=True)
        (self.repo / 'context/example.md').write_text('Standing instructions\n')
        self.save_mcp('servers.json', BASE_SERVERS)
        self.save_mcp('secrets.json', {})

    def save_mcp(self, name, data):
        path = self.repo / 'mcp' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2))

    def run_setup(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, '-c', BOOTSTRAP, str(self.user_dir),
             str(self.repo / 'setup'), *args],
            text=True, capture_output=True, timeout=15, cwd=self.base,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def harness_mcp(self, harness):
        path = self.user_dir / HARNESS_CONFIG[harness]
        doc = json.loads(path.read_text())
        return read_mcp_servers(harness, doc)
