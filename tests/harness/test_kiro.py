"""Harness-specific tests: Kiro.

Covers behaviour unique to Kiro — tool alias wiring via @aliases in
kiro.servers.json. Cross-harness MCP behaviour lives in tests/feature/.

Run with: python3 -m unittest discover -s tests -v
"""

import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from helpers import McpSyncBase  # noqa: E402


class KiroToolAliasTests(McpSyncBase):
    """Kiro @aliases in kiro.servers.json are merged into toolAliases in
    ~/.kiro/agents/general.json."""

    def setUp(self):
        super().setUp()
        config_dir = self.repo / 'config' / 'kiro' / 'agents'
        config_dir.mkdir(parents=True)
        (config_dir / 'general.json').write_text(json.dumps({'toolAliases': {}}))

    def _aliases_in_config(self):
        path = self.user_dir / '.kiro' / 'agents' / 'general.json'
        return json.loads(path.read_text()).get('toolAliases', {})

    def test_aliases_written_to_general_json(self):
        self.save_mcp('kiro.servers.json', {
            '@aliases': {'@carrier/crews': 'carrier_crews', '@carrier/launch': 'carrier_launch'},
        })
        self.run_setup('kiro')
        aliases = self._aliases_in_config()
        self.assertEqual(aliases['@carrier/crews'], 'carrier_crews')
        self.assertEqual(aliases['@carrier/launch'], 'carrier_launch')

    def test_aliases_are_non_destructive(self):
        # pre-existing aliases not in kiro.servers.json should be preserved
        self.save_mcp('kiro.servers.json', {'@aliases': {'@carrier/crews': 'carrier_crews'}})
        self.run_setup('kiro')
        self.save_mcp('kiro.servers.json', {'@aliases': {'@carrier/launch': 'carrier_launch'}})
        self.run_setup('kiro')
        aliases = self._aliases_in_config()
        self.assertIn('@carrier/crews', aliases, 'pre-existing alias should not be removed')
        self.assertIn('@carrier/launch', aliases)
