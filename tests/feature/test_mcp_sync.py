"""Feature tests: MCP sync behaviour across all harnesses.

Each class tests one invariant. Harness-specific behaviour lives in tests/harness/.

Run with: python3 -m unittest discover -s tests -v
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from helpers import McpSyncBase, HARNESS_CONFIG  # noqa: E402


# ===========================================================================
# Feature: disabled key guard
# ===========================================================================

class DisabledKeyGuardTests(McpSyncBase):
    """setup must abort (exit 1) with a clear error if 'disabled' is detected
    in any mcp/*.servers.json or mcp/*.secrets.json file, for any harness."""

    def _assert_aborts_with_message(self, harness, filename):
        result = self.run_setup(harness, success=False)
        self.assertIn('disabled', result.stdout, 'error message should name the deprecated key')
        self.assertIn('enabled', result.stdout, 'error message should name the replacement key')
        self.assertIn(filename, result.stdout, 'error message should name the offending file')

    def test_kiro_aborts_on_disabled_in_servers(self):
        self.save_mcp('kiro.servers.json', {'alpha': {'disabled': True}})
        self._assert_aborts_with_message('kiro', 'kiro.servers.json')

    def test_claude_aborts_on_disabled_in_servers(self):
        self.save_mcp('claude.servers.json', {'alpha': {'disabled': False}})
        self._assert_aborts_with_message('claude', 'claude.servers.json')

    def test_opencode_aborts_on_disabled_in_servers(self):
        self.save_mcp('opencode.servers.json', {'alpha': {'disabled': True}})
        self._assert_aborts_with_message('opencode', 'opencode.servers.json')

    def test_antigravity_aborts_on_disabled_in_servers(self):
        self.save_mcp('antigravity.servers.json', {'alpha': {'disabled': True}})
        self._assert_aborts_with_message('antigravity', 'antigravity.servers.json')

    def test_aborts_on_disabled_in_secrets_file(self):
        self.save_mcp('kiro.secrets.json', {'alpha': {'disabled': False}})
        self._assert_aborts_with_message('kiro', 'kiro.secrets.json')

    def test_no_abort_when_all_files_use_enabled(self):
        self.save_mcp('kiro.servers.json', {'alpha': {'enabled': True}, 'beta': {'enabled': False}})
        self.run_setup('kiro')


# ===========================================================================
# Feature: enabled: true activates a server
# ===========================================================================

class EnabledTrueActivatesServerTests(McpSyncBase):
    """enabled: true should make the server active in every harness."""

    def _assert_active(self, harness):
        self.save_mcp(f'{harness}.servers.json', {'alpha': {'enabled': True}})
        self.run_setup(harness)
        servers = self.harness_mcp(harness)
        self.assertIn('alpha', servers, f'{harness}: server should be present')
        self.assertNotEqual(servers['alpha'].get('disabled'), True,
                            f'{harness}: server should not be disabled')

    def test_kiro(self):        self._assert_active('kiro')
    def test_claude(self):      self._assert_active('claude')
    def test_opencode(self):    self._assert_active('opencode')
    def test_antigravity(self): self._assert_active('antigravity')


# ===========================================================================
# Feature: enabled: false disables a server
# ===========================================================================

class EnabledFalseDisablesServerTests(McpSyncBase):
    """enabled: false should disable the server in every harness."""

    def _assert_disabled(self, harness):
        self.save_mcp(f'{harness}.servers.json', {'alpha': {'enabled': False}})
        self.run_setup(harness)
        servers = self.harness_mcp(harness)
        if harness == 'opencode':
            self.assertNotIn('alpha', servers, 'opencode: disabled server should be omitted')
        else:
            self.assertTrue(servers['alpha'].get('disabled'),
                            f'{harness}: disabled server should have disabled: true')

    def test_kiro(self):        self._assert_disabled('kiro')
    def test_claude(self):      self._assert_disabled('claude')
    def test_opencode(self):    self._assert_disabled('opencode')
    def test_antigravity(self): self._assert_disabled('antigravity')


# ===========================================================================
# Feature: absent enabled defaults to disabled
# ===========================================================================

class AbsentEnabledDefaultsToDisabledTests(McpSyncBase):
    """Absent enabled field should default to disabled in every harness."""

    def _assert_absent_means_disabled(self, harness):
        self.run_setup(harness)
        servers = self.harness_mcp(harness)
        if harness == 'opencode':
            self.assertEqual(servers, {}, 'opencode: no servers should be active')
        else:
            from helpers import BASE_SERVERS
            for name in BASE_SERVERS:
                self.assertTrue(servers[name].get('disabled'),
                                f'{harness}/{name}: absent enabled should default to disabled')

    def test_kiro(self):        self._assert_absent_means_disabled('kiro')
    def test_claude(self):      self._assert_absent_means_disabled('claude')
    def test_opencode(self):    self._assert_absent_means_disabled('opencode')
    def test_antigravity(self): self._assert_absent_means_disabled('antigravity')


# ===========================================================================
# Feature: enabled field is not leaked into harness config
# ===========================================================================

class EnabledFieldNotLeakedTests(McpSyncBase):
    """The canonical 'enabled' field should never appear in a harness server entry."""

    def _assert_not_leaked(self, harness):
        self.save_mcp(f'{harness}.servers.json', {'alpha': {'enabled': True}})
        self.run_setup(harness)
        for name, cfg in self.harness_mcp(harness).items():
            self.assertNotIn('enabled', cfg,
                             f'{harness}/{name}: enabled should not appear in native config')

    def test_kiro(self):        self._assert_not_leaked('kiro')
    def test_claude(self):      self._assert_not_leaked('claude')
    def test_opencode(self):    self._assert_not_leaked('opencode')
    def test_antigravity(self): self._assert_not_leaked('antigravity')


# ===========================================================================
# Feature: idempotency
# ===========================================================================

class IdempotencyTests(McpSyncBase):
    """Running setup twice should produce identical output."""

    def _assert_idempotent(self, harness):
        self.save_mcp(f'{harness}.servers.json', {'alpha': {'enabled': True}, 'beta': {'enabled': False}})
        self.run_setup(harness)
        path = self.user_dir / HARNESS_CONFIG[harness]
        before = path.read_bytes()
        self.run_setup(harness)
        self.assertEqual(path.read_bytes(), before, f'{harness}: second run should not change output')

    def test_kiro(self):        self._assert_idempotent('kiro')
    def test_claude(self):      self._assert_idempotent('claude')
    def test_opencode(self):    self._assert_idempotent('opencode')
    def test_antigravity(self): self._assert_idempotent('antigravity')
