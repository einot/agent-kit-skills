"""Every guard entry the kit documents blocks the call when its guard fails.

Claude Code lets a tool call through when a hook times out or cannot start,
unless the entry says `"onFailure": "block"`. A guard script cannot cover that
case itself, because it is not running. So the wiring is checked here: the two
fixtures, and every JSON block in a SKILL.md that names a guard script, which
is what an installer copies.

This proves what the files say, not that Claude Code honours it. VERIFICATION.md
records the dispatches that show it does.
"""

import json
import re
from pathlib import Path
from typing import Any

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_FIXTURES = Path(__file__).resolve().parent / "fixtures"
_GUARD = re.compile(r"/(?:path|bash)-guard\.sh")
_JSON_BLOCK = re.compile(r"^(`{3,})json\n(.*?)^\1$", re.MULTILINE | re.DOTALL)

# Named rather than globbed, so a skill that loses its wiring fails here.
SOURCES = [
    _FIXTURES / "settings.json",
    _FIXTURES / "settings-read-allowlist.json",
    *(
        _REPO_ROOT / "skills" / name / "SKILL.md"
        for name in (
            "agent-kit",
            "agent-kit-architect",
            "agent-kit-coder",
            "agent-kit-security-auditor",
            "agent-kit-test-author",
        )
    ),
]


def _guard_hooks(value: Any) -> list[dict[str, Any]]:
    """Every hook object under `value` whose command runs a guard script."""
    if isinstance(value, list):
        return [hook for item in value for hook in _guard_hooks(item)]
    if not isinstance(value, dict):
        return []
    command = value.get("command")
    if isinstance(command, str) and _GUARD.search(command):
        return [value]
    return [hook for item in value.values() for hook in _guard_hooks(item)]


@pytest.mark.parametrize("source", SOURCES, ids=lambda p: str(p.relative_to(_REPO_ROOT)))
def test_every_guard_entry_blocks_when_the_guard_fails(source: Path) -> None:
    text = source.read_text(encoding="utf-8")
    blocks = [text] if source.suffix == ".json" else [m[1] for m in _JSON_BLOCK.findall(text)]
    blocks = [block for block in blocks if _GUARD.search(block)]
    hooks = [hook for block in blocks for hook in _guard_hooks(json.loads(block))]

    assert hooks, f"{source} documents no guard entry"
    # A guard named in a block but not found as an entry would go unchecked.
    assert len(hooks) == sum(len(_GUARD.findall(block)) for block in blocks)
    for hook in hooks:
        assert hook.get("onFailure") == "block", hook["command"]
        assert hook.get("timeout") == 60, hook["command"]
