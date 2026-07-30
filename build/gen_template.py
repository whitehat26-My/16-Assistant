#!/usr/bin/env python3
"""
Regenerates prompts/request_body.template.json from the Shortcut source.

BUILD_GUIDE.md tells anyone building Atlas by hand to paste that template into
a Text action. It has to be byte-for-byte the same request the compiled
Shortcut sends, or hand-built and imported copies drift apart and behave
differently for no visible reason.

Generating it rather than maintaining it by hand is what keeps that true.
Called automatically by build/build.sh; build/validate.py fails if the two
ever disagree.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHERRI = ROOT / "shortcut" / "assistant.cherri"
SCHEMA = ROOT / "prompts" / "response_schema.json"
OUT = ROOT / "prompts" / "request_body.template.json"

# Placeholder the guide tells the reader to swap for the Ask for Input variable.
USER_TEXT_PLACEHOLDER = "REPLACE_WITH_ASKED_INPUT"

source = CHERRI.read_text()

match = re.search(r'@systemPrompt = "(.*?)"\n\n/\*', source, re.S)
if not match:
    raise SystemExit(
        "could not find @systemPrompt in assistant.cherri - if you reformatted "
        "the source, update the regex in build/gen_template.py"
    )
system_prompt = match.group(1)

schema = json.loads(SCHEMA.read_text())
schema.pop("_comment", None)  # documentation only; Gemini would reject it

body = {
    "systemInstruction": {"parts": [{"text": system_prompt}]},
    "contents": [{"role": "user", "parts": [{"text": USER_TEXT_PLACEHOLDER}]}],
    "generationConfig": {
        "temperature": 0.2,
        "responseMimeType": "application/json",
        "responseSchema": schema,
    },
}

OUT.write_text(json.dumps(body, indent=2, ensure_ascii=False) + "\n")
print(f"  wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size} bytes)")
