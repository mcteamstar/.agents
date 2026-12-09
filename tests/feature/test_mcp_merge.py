"""Feature tests: MCP layer merging via load_mcp_servers.

Tests the merge order: servers.json → <harness>.servers.json → secrets.json
→ <harness>.secrets.json. Uses runpy to call load_mcp_servers directly
rather than going through a full subprocess run.

Run with: python3 -m unittest discover -s tests -v
"""

import json
import runpy
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from helpers import McpSyncBase  # noqa: E402


class McpLayerMergeTests(McpSyncBase):
    """load_mcp_servers correctly merges all four config layers."""

    def setUp(self):
        super().setUp()
        # Load setup API — AGENTS resolves to self.repo
        self.api = runpy.run_path(str(self.repo / 'setup'), run_name='test_setup')

    def merge(self, harness='kiro'):
        return self.api['load_mcp_servers'](harness)

    def test_base_servers_appear_in_result(self):
        # servers.json has 'alpha' and 'beta' (from BASE_SERVERS via setUp)
        result = self.merge()
        self.assertIn('alpha', result)
        self.assertIn('beta', result)
        self.assertEqual(result['alpha']['command'], 'alpha-server')

    def test_harness_override_wins_over_base(self):
        # harness file sets a field that overrides the base
        self.save_mcp('kiro.servers.json', {'alpha': {'env': {'KEY': 'harness-value'}}})
        result = self.merge('kiro')
        self.assertEqual(result['alpha']['env']['KEY'], 'harness-value')

    def test_harness_override_preserves_unmentioned_base_fields(self):
        # harness file only sets env; command from servers.json is preserved
        self.save_mcp('kiro.servers.json', {'alpha': {'env': {'KEY': 'val'}}})
        result = self.merge('kiro')
        self.assertEqual(result['alpha']['command'], 'alpha-server',
                         'base field not mentioned in override should be preserved')

    def test_harness_override_adds_new_server(self):
        # harness file introduces a server not in servers.json
        self.save_mcp('kiro.servers.json', {'gamma': {'url': 'http://gamma.invalid/mcp'}})
        result = self.merge('kiro')
        self.assertIn('gamma', result)

    def test_secrets_merge_env_into_server(self):
        self.save_mcp('secrets.json', {'alpha': {'env': {'SECRET_KEY': 'secret-value'}}})
        result = self.merge('kiro')
        self.assertEqual(result['alpha']['env']['SECRET_KEY'], 'secret-value')

    def test_harness_secrets_win_over_shared_secrets(self):
        self.save_mcp('secrets.json', {'alpha': {'env': {'KEY': 'shared'}}})
        self.save_mcp('kiro.secrets.json', {'alpha': {'env': {'KEY': 'harness-wins'}}})
        result = self.merge('kiro')
        self.assertEqual(result['alpha']['env']['KEY'], 'harness-wins')

    def test_harness_secrets_do_not_bleed_to_other_harness(self):
        self.save_mcp('kiro.secrets.json', {'alpha': {'env': {'KIRO_ONLY': 'kiro-secret'}}})
        result = self.merge('claude')
        self.assertNotIn('KIRO_ONLY', result.get('alpha', {}).get('env', {}),
                         'kiro-specific secret should not appear in claude merge')

    def test_aliases_key_not_written_to_harness_config(self):
        # @aliases in kiro.servers.json should not appear as a server entry
        # in ~/.kiro/settings/mcp.json — sync_mcp_kiro strips it
        self.save_mcp('kiro.servers.json', {
            '@aliases': {'@carrier/crews': 'carrier_crews'},
            'alpha': {'enabled': True},
        })
        self.run_setup('kiro')
        import json
        doc = json.loads((self.user_dir / '.kiro/settings/mcp.json').read_text())
        self.assertNotIn('@aliases', doc.get('mcpServers', {}),
                         '@aliases should not appear as a server in Kiro MCP config')
