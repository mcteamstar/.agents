"""Feature tests: load_plugins loading and merging.

Uses runpy to call load_plugins directly rather than going through a
full subprocess run.

Run with: python3 -m unittest discover -s tests -v
"""

import json
import runpy
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from helpers import McpSyncBase  # noqa: E402


class PluginLoadTests(McpSyncBase):
    """load_plugins correctly loads, merges, and filters plugin definitions."""

    def setUp(self):
        super().setUp()
        self.api = runpy.run_path(str(self.repo / 'setup'), run_name='test_setup')

    def save_plugins(self, name, data):
        path = self.repo / 'plugins' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2))

    def load(self, harness='kiro'):
        return self.api['load_plugins'](harness)

    def test_base_entries_returned(self):
        self.save_plugins('plugins.json', {
            'my-plugin': {'path': '/some/path'},
        })
        result = self.load()
        self.assertIn('my-plugin', result)

    def test_harness_override_deep_merges_over_base(self):
        self.save_plugins('plugins.json', {
            'my-plugin': {'path': '/some/path', 'enabled': True},
        })
        self.save_plugins('kiro.plugins.json', {
            'my-plugin': {'alias': 'my-alias'},
        })
        result = self.load('kiro')
        self.assertEqual(result['my-plugin']['alias'], 'my-alias',
                         'harness override should add alias')
        self.assertEqual(result['my-plugin']['path'], '/some/path',
                         'base path should be preserved after harness override')

    def test_enabled_false_included_for_uninstall_processing(self):
        # enabled: false entries ARE returned — callers decide install vs uninstall
        self.save_plugins('plugins.json', {
            'active': {'path': '/active', 'enabled': True},
            'inactive': {'path': '/inactive', 'enabled': False},
        })
        result = self.load()
        self.assertIn('active', result)
        self.assertIn('inactive', result,
                      'enabled:false plugin should still be returned so caller can uninstall it')
        self.assertFalse(result['inactive']['enabled'])

    def test_no_path_or_url_skipped(self):
        self.save_plugins('plugins.json', {
            'incomplete': {'enabled': True},
        })
        result = self.load()
        self.assertNotIn('incomplete', result,
                         'entry with no path or url should be skipped')

    def test_url_entry_included(self):
        self.save_plugins('plugins.json', {
            'remote': {'url': 'https://github.com/example/plugin', 'enabled': True},
        })
        result = self.load()
        self.assertIn('remote', result, 'url-based entry should be included')
        self.assertEqual(result['remote']['url'], 'https://github.com/example/plugin')

    def test_harness_override_can_disable_base_entry(self):
        # enabled:false from harness override is returned; caller handles uninstall
        self.save_plugins('plugins.json', {
            'my-plugin': {'path': '/some/path', 'enabled': True},
        })
        self.save_plugins('kiro.plugins.json', {
            'my-plugin': {'enabled': False},
        })
        result = self.load('kiro')
        self.assertIn('my-plugin', result,
                      'disabled plugin should still be returned for uninstall processing')
        self.assertFalse(result['my-plugin']['enabled'])

    def test_missing_plugins_json_returns_empty(self):
        # plugins/plugins.json not created — load_plugins should return {}
        result = self.load()
        self.assertEqual(result, {})

    def test_comment_keys_stripped(self):
        self.save_plugins('plugins.json', {
            '_comment': 'this is a comment',
            'my-plugin': {'path': '/some/path', 'enabled': True},
        })
        result = self.load()
        self.assertNotIn('_comment', result, '_-prefixed keys should be stripped')
        self.assertIn('my-plugin', result)


class OpenCodePluginExtractionTests(McpSyncBase):
    """collect_opencode_plugins extracts skills and MCP from Agent Plugins manifests."""

    def setUp(self):
        super().setUp()
        self.api = runpy.run_path(str(self.repo / 'setup'), run_name='test_setup')
        # Build a fake Agent Plugins plugin under plugins/.cache/myplugin/
        self.plugin_root = self.repo / 'plugins' / '.cache' / 'myplugin'
        skills_dir = self.plugin_root / 'skills' / 'my-skill'
        skills_dir.mkdir(parents=True)
        (skills_dir / 'SKILL.md').write_text('My skill\n')

    def _write_manifest(self, data):
        (self.plugin_root / 'plugin.json').write_text(json.dumps(data))

    def _write_mcp(self, data):
        (self.plugin_root / 'mcp.json').write_text(json.dumps(data))

    def _collect(self, entry):
        plugins = {'myplugin': {'path': str(self.plugin_root), **entry}}
        return self.api['collect_opencode_plugins'](plugins)

    def test_extracts_skills_from_plugin_json(self):
        self._write_manifest({'name': 'myplugin', 'skills': ['./skills']})
        extra_skills, _, _, _ = self._collect({'enabled': True})
        self.assertTrue(any('skills' in s for s in extra_skills),
                        'skills path from plugin.json should be extracted')

    def test_falls_back_to_skills_dir(self):
        # No plugin.json — should find skills/ by convention
        extra_skills, _, _, _ = self._collect({'enabled': True})
        self.assertTrue(any('skills' in s for s in extra_skills),
                        'default skills/ dir should be found when plugin.json absent')

    def test_extracts_mcp_servers(self):
        self._write_mcp({'mcpServers': {
            'my-server': {'type': 'stdio', 'command': 'my-server', 'args': ['--run']}
        }})
        _, extra_mcp, _, _ = self._collect({'enabled': True})
        self.assertIn('my-server', extra_mcp)

    def test_disabled_entry_produces_remove_lists(self):
        self._write_manifest({'name': 'myplugin', 'skills': ['./skills']})
        self._write_mcp({'mcpServers': {'my-server': {'command': 'x'}}})
        extra_skills, extra_mcp, remove_skills, remove_mcp_names = self._collect({'enabled': False})
        self.assertEqual(extra_skills, [])
        self.assertEqual(extra_mcp, {})
        self.assertTrue(len(remove_skills) > 0, 'disabled plugin should produce remove_skills')
        self.assertIn('my-server', remove_mcp_names)

    def test_idempotent_no_duplicates(self):
        self._write_manifest({'name': 'myplugin', 'skills': ['./skills']})
        extra_skills1, _, _, _ = self._collect({'enabled': True})
        extra_skills2, _, _, _ = self._collect({'enabled': True})
        self.assertEqual(extra_skills1, extra_skills2)
        self.assertEqual(len(extra_skills1), len(set(extra_skills1)),
                         'no duplicate skills paths')
