"""Bundle the same editor compiler, encoder and redistributable drawings for Node."""
import json
from pathlib import Path

from ..webfont import encoder_script


HERE = Path(__file__).parent


def script(source, projects):
    """Produce a standalone CommonJS program without relying on npm or a checkout."""
    data = json.dumps({"source": source, "projects": projects}, separators=(",", ":"))
    parts = [
        "#!/usr/bin/env node",
        "'use strict';",
        "// Beck Type workbench · https://type.rmbk.me/skill.md",
        (HERE.parent / "outlines.js").read_text(encoding="utf8"),
        (HERE.parent / "design-kit.js").read_text(encoding="utf8"),
        (HERE / "agent.js").read_text(encoding="utf8"),
        encoder_script(),
        f"runWorkbench({data});",
    ]
    return ("\n".join(parts) + "\n").encode()
