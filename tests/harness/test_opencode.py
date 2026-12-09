"""Harness-specific tests: OpenCode.

Covers behaviour unique to OpenCode — the inclusion/exclusion model (enabled
servers present, disabled servers absent) and the mcp.servers config path.
Cross-harness MCP behaviour lives in tests/feature/.

Run with: python3 -m unittest discover -s tests -v
"""

import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from helpers import McpSyncBase, HARNESS_CONFIG  # noqa: E402


class OpenCodeMcpTests(McpSyncBase):
    """OpenCode uses an inclusion model rather than a disabled flag.
    Enabled servers appear under mcp.servers; disabled servers are absent."""

    def test_active_servers_appear_under_mcp_servers_key(self):
        self.save_mcp('opencode.servers.json', {'alpha': {'enabled': True}})
        self.run_setup('opencode')
        doc = json.loads((self.user_dir / HARNESS_CONFIG['opencode']).read_text())
        self.assertIn('servers', doc.get('mcp', {}))
        self.assertIn('alpha', doc['mcp']['servers'])

    def test_mix_of_enabled_and_disabled(self):
        self.save_mcp('opencode.servers.json', {'alpha': {'enabled': True}, 'beta': {'enabled': False}})
        self.run_setup('opencode')
        servers = self.harness_mcp('opencode')
        self.assertIn('alpha', servers)
        self.assertNotIn('beta', servers)

    def test_no_active_servers_produces_empty_mcp_block(self):
        # all servers absent or disabled → empty mcp block, not missing key
        self.run_setup('opencode')
        doc = json.loads((self.user_dir / HARNESS_CONFIG['opencode']).read_text())
        self.assertEqual(doc.get('mcp'), {})
