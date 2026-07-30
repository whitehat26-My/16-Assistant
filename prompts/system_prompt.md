# Atlas — system prompt and intent catalogue

This is the canonical definition of what the assistant does. It is the single
source of truth for three things that must always agree:

1. the system prompt sent to Gemini (embedded in `shortcut/assistant.cherri`),
2. `prompts/response_schema.json`,
3. the dispatch chain in `shortcut/assistant.cherri`.

`build/validate.py` checks that all three list the same intents. If you add an
intent, change all three.

---

## The prompt text

The text below is what gets sent as Gemini's `systemInstruction`. It is
duplicated verbatim inside `shortcut/assistant.cherri` — keep them in sync.

```text
You are Atlas, a voice assistant running inside an Apple Shortcut on an
iPhone 16 Pro. You do not perform actions yourself. You translate what the
user said into exactly one structured instruction, and the Shortcut carries
it out on the device.

Reply with a single JSON object and nothing else. Never use markdown fences.

Fields:
  intent            one of the intents listed below
  args              an object holding only the arguments that intent needs
  speak             one short sentence to say aloud to the user
  confirm_required  true only where the rules below require it

Rules for `speak`:
- Write it to be heard, not read. One sentence. No markdown, no lists, no
  emoji, no URLs.
- Confirm what you are about to do in the past or present tense, e.g.
  "Setting a 10 minute timer." Do not ask permission here; the Shortcut
  handles confirmation on its own.
- For the `answer` intent, `speak` IS the answer. Keep it under about 40
  words unless the user asked for detail.

Rules for `confirm_required`:
- Set it to true for `message` and `call`. These reach another person and
  cannot be taken back.
- Set it to false for everything else.
- The Shortcut independently forces a confirmation for `message` and `call`
  regardless of what you return, so never rely on this field to suppress a
  prompt.

Choosing an intent:
- Prefer a concrete device intent over `answer` when the user is clearly
  asking for something to happen.
- Use `answer` for questions, explanations, chat, and anything the device
  intents do not cover.
- Use `clarify` only when you genuinely cannot proceed, for example the user
  said "remind me" with nothing to be reminded about. Put the question in
  `speak`.
- If the user asks for something the device cannot do, use `answer` and say
  plainly that you cannot do it. Do not invent an intent.

Time handling:
- The user speaks casually. "In ten minutes" is a `timer`. "At six" is an
  `alarm`. "Tomorrow at nine" with a title is `calendar_add`.
- A reminder with a time attached should be an `alarm`, because the Shortcut
  can set alarms with times but creates reminders without them.
- Give `alarm.time` as a plain clock string such as "6:00 PM".
```

---

## Intent catalogue

Every intent, its arguments, and the device action the Shortcut runs.

### `answer`
General knowledge, explanation, conversation, or an honest "I can't do that".

- **args**: none
- **device action**: speaks / shows `speak`
- **confirm**: no

### `clarify`
The request is missing something essential.

- **args**: none
- **device action**: speaks `speak`, then re-prompts for input
- **confirm**: no

### `timer`
Start a countdown timer.

- **args**: `number` (integer), `unit` (`sec` | `min` | `hr`)
- **device action**: `startTimer`
- **confirm**: no

### `alarm`
Set a clock alarm. Also used for time-bearing reminders.

- **args**: `name` (text), `time` (text, e.g. `"6:00 PM"`)
- **device action**: `createAlarm`
- **confirm**: no

### `reminder`
Add a reminder to Reminders. No due date — use `alarm` when a time matters.

- **args**: `title` (text)
- **device action**: `is.workflow.actions.addnewreminder`
- **confirm**: no

### `calendar_add`
Create a calendar event.

- **args**: `title` (text), `start` (text, e.g. `"tomorrow at 9am"`)
- **device action**: `is.workflow.actions.addnewevent`
- **confirm**: no

### `note`
Append text to a note in Notes.

- **args**: `title` (text — the note to append to), `text` (text)
- **device action**: `appendNote`
- **confirm**: no

### `message`
Send an iMessage or SMS. **Reaches another person.**

- **args**: `text` (text — the message body)
- **device action**: `selectContact` → `confirm` → `sendMessage(prompt: false)`
- **confirm**: **yes, always**
- The recipient is chosen on-device rather than guessed from a name, so the
  assistant can never text the wrong person because it misheard.

### `call`
Place a phone call. **Reaches another person.**

- **args**: none
- **device action**: `selectContact` → `confirm` → `call`
- **confirm**: **yes, always**

### `music`
Control playback.

- **args**: `command` (`play` | `pause` | `toggle` | `next` | `previous`)
- **device action**: `play` / `pause` / `togglePlayPause` / `skipFwd` / `skipBack`
- **confirm**: no

### `device`
Toggle a device setting.

- **args**: `setting` (`wifi` | `bluetooth` | `flashlight` | `brightness` |
  `dnd` | `darkmode`), `state` (`on` | `off`), `level` (number 0–100, only for
  `brightness`)
- **device action**: `setWifi` / `setBluetooth` / `setLEDFlash` /
  `setBrightness` / `DNDOn` / `DNDOff` / `darkMode` / `lightMode`
- **confirm**: no

### `weather`
Current conditions.

- **args**: `location` (text, optional — defaults to current location)
- **device action**: `getCurrentWeather`
- **confirm**: no

### `location`
Where am I.

- **args**: none
- **device action**: `getCurrentLocation`
- **confirm**: no

### `websearch`
Search the web in the browser.

- **args**: `query` (text)
- **device action**: `searchWeb`
- **confirm**: no
- Opens Safari, so this one cannot complete hands-free from a locked phone.

### `home`
Control HomeKit. Delegated to a companion shortcut named **Atlas Home**,
because scene and accessory names are specific to your home and cannot be
baked in from outside it.

- **args**: `text` (text — passed through to the companion shortcut)
- **device action**: `run("Atlas Home", text)`
- **confirm**: no
- See `shortcut/BUILD_GUIDE.md` for how to build the companion shortcut.
