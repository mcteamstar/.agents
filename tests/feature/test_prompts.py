"""Feature tests: prompts/ deprecation warning.

Run with: python3 -m unittest discover -s tests -v
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from helpers import McpSyncBase  # noqa: E402


class PromptsDeprecationTests(McpSyncBase):
    """setup warns when prompts/ exists but continues without aborting."""

    def setUp(self):
        super().setUp()
        # Create a prompts directory with a file
        (self.repo / 'prompts').mkdir()
        (self.repo / 'prompts/example.md').write_text('Example prompt\n')

    def test_warning_printed_mentioning_prompts_dir(self):
        result = self.run_setup('kiro')
        self.assertIn('prompts', result.stdout,
                      'setup should mention prompts/ in its warning')

    def test_setup_continues_after_warning(self):
        # run_setup asserts exit 0 by default — passes only if setup did not abort
        self.run_setup('kiro')

    def test_warning_not_printed_without_prompts_dir(self):
        (self.repo / 'prompts/example.md').unlink()
        (self.repo / 'prompts').rmdir()
        result = self.run_setup('kiro')
        self.assertNotIn('prompts/ detected', result.stdout,
                         'no warning should appear when prompts/ is absent')
