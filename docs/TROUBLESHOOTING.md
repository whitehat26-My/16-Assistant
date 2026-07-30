# Troubleshooting

Ordered roughly by how likely you are to hit each one.

---

## "Shortcut Cannot Be Opened" when importing

The most likely problem, and the one that was impossible to test from a Linux
machine.

Apple signs Shortcut files. Signing requires a Mac or Apple's signing service,
so `Atlas.shortcut` here is **unsigned**. Whether iOS accepts unsigned imports
is genuinely disputed across sources.

**Try, in order:**

1. **Run any shortcut once first.** The Private Sharing toggle doesn't appear
   until you have. This trips up a lot of people.
2. **Settings → Shortcuts → Private Sharing** → on.
3. **Change how the file arrives.** AirDrop and Files behave differently from a
   web download. Try AirDropping it, or putting it in iCloud Drive and opening
   it from the Files app.
4. **Turn on iCloud sync for Shortcuts.** Some reports say it's required.

**If none of that works,** stop fighting it and use
[`../shortcut/BUILD_GUIDE.md`](../shortcut/BUILD_GUIDE.md). The core loop is
about 12 actions and takes 15 minutes, and you'll understand the thing better
afterwards. This is a genuinely fine outcome, not a failure.

---

## It says something went wrong with the API

### 400 Bad Request

Usually the key. Check the first Text action in the shortcut actually contains
your key and not `PASTE_YOUR_KEY_HERE`.

### 403 Forbidden

The key is invalid, revoked, or belongs to a project without the Gemini API
enabled. Generate a fresh one at <https://aistudio.google.com/apikey>.

### 404 Not Found

**The model name has probably moved.** Google reshuffled the free tier twice in
2026 and retires model IDs fairly aggressively.

Fix: open the **Get Contents of URL** action and edit the URL. Swap
`gemini-2.5-flash-lite` for a current free-tier model:

```
https://generativelanguage.googleapis.com/v1beta/models/<MODEL>:generateContent
```

Candidates, in rough order of preference:

- `gemini-2.5-flash-lite` — the default; highest documented free daily limit
- `gemini-2.5-flash` — smarter, lower daily limit
- `gemini-flash-lite-latest` — an alias, if it still resolves

Current model IDs are at <https://ai.google.dev/gemini-api/docs/models>. If you
rebuild from source, change it in `shortcut/assistant.cherri` instead — it's
one line, marked with a comment.

### 429 Too Many Requests

You hit the free-tier rate limit. Either you've been testing hard, or you're
sending faster than ~15 requests per minute. It resets — wait a minute for the
per-minute cap, or until midnight Pacific for the daily one.

If you're hitting the daily cap in normal use, switch to
`gemini-2.5-flash-lite` (highest free daily limit) if you aren't already.

---

## It answers questions but doesn't *do* anything

The core loop works and dispatch isn't matching. Most likely the model is
returning `answer` for everything.

Check: run Atlas, ask *"set a timer for 2 minutes"*, and see whether it speaks
something like "Setting a 2 minute timer" (dispatch problem) or actually
answers conversationally (the model chose `answer`).

- **If it speaks the right thing but nothing happens** — the `If` comparison
  isn't matching. In a hand-built copy, check the If is comparing the `intent`
  variable and that the text matches exactly, lowercase.
- **If it answers conversationally** — the system prompt or schema didn't
  reach the model. In a hand-built copy, confirm you pasted the *whole*
  template into the Text action, and that Request Body is set to **File**, not
  JSON.

---

## Reminders or calendar events don't appear

These two are the only actions in Atlas that could not be verified against a
real device — Cherri doesn't define them, so the parameter keys were taken from
Shortcuts' own documented names:

| Action | Identifier | Key used |
| --- | --- | --- |
| Add Reminder | `is.workflow.actions.addnewreminder` | `WFReminderTitle` |
| Add Event | `is.workflow.actions.addnewevent` | `WFCalendarItemTitle`, `WFCalendarItemStartDate` |

If either misbehaves, the fix is easy: delete that one action in the Shortcuts
editor and re-add it from the action picker (**Add New Reminder** / **Add New
Event**), wiring the same variables in. The rest of the shortcut is unaffected.

Also check the obvious: permissions were granted, and you're looking at the
right list/calendar.

---

## Nothing works when the phone is locked

Expected for some things. See
[`CAPABILITIES.md`](CAPABILITIES.md#needs-a-tap-or-breaks-hands-free).

The usual cause is a permission that was never granted. Those prompts can't be
answered from a locked screen, so the shortcut stalls. Unlock the phone, run
Atlas manually, and exercise each area once — reminders, calendar, notes,
location.

---

## Messages send without asking, or won't send at all

Both are the same toggle, in opposite positions.

Open the **Send Message** action, tap the ⌄ chevron, find **Show When Run**:

- **On** → you must tap Send every time. Breaks hands-free.
- **Off** → sends immediately. This is what Atlas ships with, and it's only
  safe because a **Show Alert** with a Cancel button runs first.

If you removed the alert, put it back or turn Show When Run on. Don't run with
both off.

---

## Siri doesn't recognise "Atlas"

- The shortcut must be named exactly `Atlas`.
- Try [Vocal Shortcuts](TRIGGERS.md#vocal-shortcuts--hands-free-without-saying-siri)
  instead — trained on your own voice, and much more reliable for custom names.
- Failing that, rename to something else short and distinctive that isn't an
  app name or a system verb. Renaming changes the Siri phrase.

---

## Rebuilding from source fails

```bash
./build/build.sh
```

- **`go: command not found`** — install Go from <https://go.dev/dl/>.
- **`Unknown type '...'`** — you put a `/* block comment */` directly above an
  `action` definition. Cherri 1.3.2 misparses that. Use `//` line comments
  there.
- **`Undefined reference`** right after an `action` definition — you need a
  blank line after the definition, or it swallows the next statement.
- **Validation failures about intents** — you added an intent in one place but
  not all three. `validate.py` names which file is missing it.
