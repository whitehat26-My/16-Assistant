#!/usr/bin/env python3
"""
Checks the built Shortcut and keeps the three places intents are listed in
agreement with each other.

Run directly, or via build/build.sh which calls it after compiling:

    python3 build/validate.py

What this can and cannot tell you
---------------------------------
It verifies structure: the plist parses, the expected actions are present, the
request is shaped the way Gemini expects, and no API key got committed.

It cannot verify behaviour. Nothing here talks to Gemini or to an iPhone, so a
green run means "this is well-formed", not "this works on your phone". The
on-device checklist in README.md is the real test.
"""

import json
import plistlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SHORTCUT = ROOT / "shortcut" / "Atlas.shortcut"
CHERRI = ROOT / "shortcut" / "assistant.cherri"
SCHEMA = ROOT / "prompts" / "response_schema.json"
PROMPT = ROOT / "prompts" / "system_prompt.md"

KEY_PLACEHOLDER = "PASTE_YOUR_KEY_HERE"

failures: list[str] = []
notes: list[str] = []


def check(condition: bool, message: str) -> bool:
    if not condition:
        failures.append(message)
    return condition


# ---------------------------------------------------------------------------
# Intents must match across schema, catalogue, and dispatch
# ---------------------------------------------------------------------------

schema = json.loads(SCHEMA.read_text())
schema_intents = set(schema["properties"]["intent"]["enum"])

# Catalogue headings look like:   ### `timer`
catalogue_intents = set(re.findall(r"^### `([a-z_]+)`", PROMPT.read_text(), re.M))

# Dispatch branches look like:    if intent == "timer" {
cherri_src = CHERRI.read_text()
dispatch_intents = set(re.findall(r'if intent == "([a-z_]+)"', cherri_src))

check(
    schema_intents == catalogue_intents,
    f"schema vs catalogue mismatch: "
    f"only in schema {sorted(schema_intents - catalogue_intents)}, "
    f"only in catalogue {sorted(catalogue_intents - schema_intents)}",
)
check(
    schema_intents == dispatch_intents,
    f"schema vs dispatch mismatch: "
    f"only in schema {sorted(schema_intents - dispatch_intents)}, "
    f"only in dispatch {sorted(dispatch_intents - schema_intents)}",
)

notes.append(f"{len(schema_intents)} intents agree across schema, catalogue and dispatch")

# ---------------------------------------------------------------------------
# The built Shortcut
# ---------------------------------------------------------------------------

if not SHORTCUT.exists():
    failures.append(f"{SHORTCUT.relative_to(ROOT)} is missing - run build/build.sh")
else:
    try:
        plist = plistlib.loads(SHORTCUT.read_bytes())
    except Exception as exc:  # noqa: BLE001 - we want any parse failure reported
        plist = None
        failures.append(f"the Shortcut is not a readable plist: {exc}")

    if plist is not None:
        actions = plist.get("WFWorkflowActions", [])
        identifiers = [a.get("WFWorkflowActionIdentifier", "") for a in actions]
        blob = json.dumps(plist, default=str)

        check(len(actions) > 100, f"expected a substantial action list, found {len(actions)}")
        notes.append(f"{len(actions)} actions, {len(set(identifiers))} distinct")

        # Every intent needs somewhere to land. These are the actions that do
        # the actual work, one per capability area.
        required = {
            "is.workflow.actions.ask": "capture the request",
            "is.workflow.actions.downloadurl": "call Gemini",
            "is.workflow.actions.detect.dictionary": "parse the reply",
            "is.workflow.actions.conditional": "dispatch on intent",
            "is.workflow.actions.speaktext": "speak the answer",
            "is.workflow.actions.timer.start": "timer",
            "com.apple.mobiletimer-framework.MobileTimerIntents.MTCreateAlarmIntent": "alarm",
            "is.workflow.actions.addnewreminder": "reminder",
            "is.workflow.actions.addnewevent": "calendar_add",
            "is.workflow.actions.appendnote": "note",
            "is.workflow.actions.sendmessage": "message",
            "com.apple.mobilephone.call": "call",
            "is.workflow.actions.pausemusic": "music",
            "is.workflow.actions.wifi.set": "device/wifi",
            "is.workflow.actions.bluetooth.set": "device/bluetooth",
            "is.workflow.actions.setbrightness": "device/brightness",
            "is.workflow.actions.dnd.set": "device/dnd",
            "is.workflow.actions.weather.currentconditions": "weather",
            "is.workflow.actions.getcurrentlocation": "location",
            "is.workflow.actions.searchweb": "websearch",
            "is.workflow.actions.runworkflow": "home (companion shortcut)",
        }
        for ident, purpose in required.items():
            check(ident in identifiers, f"missing action for {purpose}: {ident}")

        # The two irreversible intents must be gated. Both confirms have to
        # offer Cancel, otherwise the gate is decorative.
        alerts = [
            a["WFWorkflowActionParameters"]
            for a in actions
            if a.get("WFWorkflowActionIdentifier") == "is.workflow.actions.alert"
        ]
        check(len(alerts) >= 2, f"expected 2 confirmation alerts (message, call), found {len(alerts)}")
        for i, params in enumerate(alerts):
            check(
                params.get("WFAlertActionCancelButtonShown") is True,
                f"confirmation alert #{i + 1} has no Cancel button - it would not actually gate anything",
            )

        # Sending must be silent, but only because a confirm already happened.
        sends = [
            a["WFWorkflowActionParameters"]
            for a in actions
            if a.get("WFWorkflowActionIdentifier") == "is.workflow.actions.sendmessage"
        ]
        for params in sends:
            check(
                params.get("ShowWhenRun") is False,
                "Send Message has Show When Run on, which breaks hands-free use",
            )

        # The Gemini request has to be shaped correctly or nothing works.
        download = next(
            (
                a["WFWorkflowActionParameters"]
                for a in actions
                if a.get("WFWorkflowActionIdentifier") == "is.workflow.actions.downloadurl"
            ),
            None,
        )
        if check(download is not None, "no Get Contents of URL action found"):
            url = download.get("WFURL", "")
            check("generativelanguage.googleapis.com" in url, f"unexpected API host: {url}")
            check(url.endswith(":generateContent"), f"URL should end in :generateContent, got {url}")
            check(download.get("WFHTTPMethod") == "POST", "the Gemini call must be a POST")
            check(download.get("WFHTTPBodyType") == "JSON", "the request body must be JSON")

            req = json.dumps(download, default=str)
            for needed in (
                "x-goog-api-key",
                "systemInstruction",
                "generationConfig",
                "responseSchema",
                "application/json",
            ):
                check(needed in req, f"the request is missing {needed}")

            # Constrained decoding is the whole reason this uses Gemini. If the
            # schema stopped reaching the model, parsing would start failing in
            # ways that look random.
            for intent in sorted(schema_intents):
                check(intent in req, f"intent {intent!r} is missing from the embedded responseSchema")

        # Nobody should ever ship their key.
        check(
            KEY_PLACEHOLDER in blob,
            f"the API key placeholder {KEY_PLACEHOLDER!r} is not in the built Shortcut - "
            "if you pasted a real key into assistant.cherri, take it out before committing",
        )
        for pattern, label in ((r"AIza[0-9A-Za-z_\-]{35}", "Google API key"),):
            found = re.search(pattern, blob)
            check(found is None, f"a real {label} appears to be embedded - do not commit this")

# The source must not carry a key either.
for pattern, label in ((r"AIza[0-9A-Za-z_\-]{35}", "Google API key"),):
    check(re.search(pattern, cherri_src) is None, f"a real {label} is present in assistant.cherri")

# ---------------------------------------------------------------------------
# The manual-build template must match what the compiled Shortcut sends
# ---------------------------------------------------------------------------

# Someone following BUILD_GUIDE.md pastes this template verbatim. If it drifts
# from assistant.cherri, hand-built and imported copies quietly behave
# differently, which is a miserable thing to debug.
TEMPLATE = ROOT / "prompts" / "request_body.template.json"

if not TEMPLATE.exists():
    failures.append(f"{TEMPLATE.relative_to(ROOT)} is missing - BUILD_GUIDE.md tells the user to paste it")
else:
    try:
        template = json.loads(TEMPLATE.read_text())
    except json.JSONDecodeError as exc:
        template = None
        failures.append(f"request_body.template.json is not valid JSON: {exc}")

    if template is not None:
        source_prompt = re.search(r'@systemPrompt = "(.*?)"\n\n/\*', cherri_src, re.S)
        if check(source_prompt is not None, "could not find @systemPrompt in assistant.cherri"):
            template_prompt = template["systemInstruction"]["parts"][0]["text"]
            check(
                template_prompt == source_prompt.group(1),
                "the system prompt in request_body.template.json no longer matches assistant.cherri - "
                "regenerate it (see build/build.sh notes) or hand-built copies will behave differently",
            )

        template_intents = set(
            template["generationConfig"]["responseSchema"]["properties"]["intent"]["enum"]
        )
        check(
            template_intents == schema_intents,
            f"request_body.template.json intents differ from the schema: "
            f"{sorted(template_intents ^ schema_intents)}",
        )
        check(
            template["contents"][0]["parts"][0]["text"] == "REPLACE_WITH_ASKED_INPUT",
            "the template's user-text placeholder changed - BUILD_GUIDE.md tells the user to "
            "look for REPLACE_WITH_ASKED_INPUT",
        )
        notes.append("manual-build template matches the compiled request")

# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

for note in notes:
    print(f"  ok    {note}")

if failures:
    print()
    for f in failures:
        print(f"  FAIL  {f}")
    print(f"\n{len(failures)} check(s) failed.")
    sys.exit(1)

print("\nAll structural checks passed.")
print("This does not mean it works on your phone - see the checklist in README.md.")
