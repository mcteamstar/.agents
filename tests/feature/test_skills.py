"""Feature tests: skills and context linking across harnesses.

Run with: python3 -m unittest discover -s tests -v
"""

import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from helpers import McpSyncBase  # noqa: E402


class SkillsLinkingTests(McpSyncBase):
    """Skills directories are symlinked into each harness after setup."""

    def setUp(self):
        super().setUp()
        # Add a real skill so there's something to link
        (self.repo / 'skills/example').mkdir(parents=True)
        (self.repo / 'skills/example/SKILL.md').write_text('Example skill\n')

    def _assert_skill_linked(self, harness, skills_dir):
        self.run_setup(harness)
        link = skills_dir / 'example'
        self.assertTrue(link.is_symlink(),
                        f'{harness}: example skill should be symlinked in {skills_dir}')
        self.assertEqual(os.readlink(str(link)), str(self.repo / 'skills/example'),
                         f'{harness}: symlink should point to skills/example in repo')

    def test_kiro(self):
        self._assert_skill_linked('kiro', self.user_dir / '.kiro/skills')

    def test_claude(self):
        self._assert_skill_linked('claude', self.user_dir / '.claude/skills')

    def test_opencode_registers_skills_path(self):
        # OpenCode doesn't symlink skills — it registers the skills dir path in JSON
        import json
        self.run_setup('opencode')
        doc = json.loads((self.user_dir / '.config/opencode/opencode.json').read_text())
        self.assertIn(str(self.repo / 'skills'), doc.get('skills', []),
                      'opencode: skills dir should be registered in opencode.json')


class StaleSymlinkPruningTests(McpSyncBase):
    """Symlinks pointing into the repo but whose target no longer exists are pruned."""

    def setUp(self):
        super().setUp()
        (self.repo / 'skills/example').mkdir(parents=True)
        (self.repo / 'skills/example/SKILL.md').write_text('Example skill\n')

    def test_kiro_prunes_stale_symlink(self):
        skills_dir = self.user_dir / '.kiro/skills'
        skills_dir.mkdir(parents=True)
        stale = skills_dir / 'old-skill'
        os.symlink(str(self.repo / 'skills/old-skill'), str(stale))
        self.assertTrue(stale.is_symlink(), 'precondition: stale symlink should exist')
        self.assertFalse(stale.exists(), 'precondition: stale symlink target should not exist')
        self.run_setup('kiro')
        self.assertFalse(stale.is_symlink(), 'stale symlink should have been pruned')

    def test_kiro_keeps_valid_symlink(self):
        # A symlink to a skill that still exists should not be removed
        skills_dir = self.user_dir / '.kiro/skills'
        skills_dir.mkdir(parents=True)
        # Pre-link the existing skill
        os.symlink(str(self.repo / 'skills/example'), str(skills_dir / 'example'))
        self.run_setup('kiro')
        self.assertTrue((skills_dir / 'example').is_symlink(),
                        'valid symlink should not have been removed')


class ContextLinkingTests(McpSyncBase):
    """Context files are symlinked into each harness steering/rules directory."""

    def _assert_context_linked(self, harness, ctx_dir):
        self.run_setup(harness)
        link = ctx_dir / 'example.md'
        self.assertTrue(link.is_symlink(),
                        f'{harness}: example.md should be symlinked in {ctx_dir}')
        self.assertEqual(os.readlink(str(link)), str(self.repo / 'context/example.md'))

    def test_kiro(self):
        self._assert_context_linked('kiro', self.user_dir / '.kiro/steering')

    def test_claude(self):
        self._assert_context_linked('claude', self.user_dir / '.claude/rules')
