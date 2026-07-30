# What Atlas can and can't do

The original ask was "handle anything inside the phone." iOS doesn't allow
that, and it's better to know where the walls are than to find them one at a
time.

Three categories below: things that work fully, things that need a tap, and
things that are impossible on iOS 18.

---

## Works fully — including hands-free from a locked phone

These run start to finish with the phone in your pocket, once you've granted
permissions from an unlocked phone the first time.

| What | Intent | Notes |
| --- | --- | --- |
| Answer a question | `answer` | The single most-used one. Pure Gemini. |
| Set a timer | `timer` | Seconds, minutes or hours. |
| Set an alarm | `alarm` | Also handles "remind me at 6" — see below. |
| Add a reminder | `reminder` | No due date. Use an alarm when time matters. |
| Add a calendar event | `calendar_add` | Natural language dates work. |
| Append to a note | `note` | |
| Send a message | `message` | Confirmed first, then sends silently. |
| Place a call | `call` | Confirmed first. |
| Control playback | `music` | Play, pause, skip, back. Apple Music. |
| Wi-Fi / Bluetooth | `device` | Same disconnect semantics as Control Centre. |
| Flashlight | `device` | |
| Brightness | `device` | 0–100. |
| Do Not Disturb | `device` | |
| Dark / light mode | `device` | |
| Weather | `weather` | Speaks temperature and conditions. |
| Current location | `location` | |
| HomeKit | `home` | Via the Atlas Home companion shortcut. |

### Why "remind me at 6" becomes an alarm

The Shortcuts action for creating a reminder takes a title but no reliable due
date. The alarm action takes a name *and* a time. So Atlas routes anything with
a time attached to an alarm, which actually gets you woken up, rather than to a
dateless reminder that silently never fires.

---

## Needs a tap, or breaks hands-free

| What | Why |
| --- | --- |
| **Send a message** | By design here — Atlas always confirms first. You could remove the gate, but a misheard name texting the wrong person is a bad trade. |
| **Place a call** | Same. |
| **Web search** (`websearch`) | Opens Safari. Opening any app forces an unlock, so this can't finish from a locked phone. |
| **First run of anything** | Calendar, Reminders, Notes and Location each show a one-time permission prompt that can't be answered from a locked screen. Do these once, unlocked. |
| **HomeKit, first time** | The Atlas Home companion needs building once by hand. After that it's fully unattended. |

---

## Not possible

### Sending email — hard blocked

Apple requires a manual tap on Send for email. Unlike Send Message, there is
**no** "Show When Run" toggle that removes it. This isn't a limitation of
Atlas; no shortcut can send email unattended.

*Workaround if you really need it:* POST to an email API (Mailgun, Resend, or
similar) with `Get Contents of URL`, which is fully silent. That means an
account and probably a bill, so it's deliberately not built in.

### Reading your messages — not on iOS 18

The `Find Message` and `Find Conversation` actions arrived in **iOS 26**. On
iOS 18 there is no way to query your inbox.

The only iOS 18 route is a Personal Automation triggered by a keyword
(`Message Contains: "…"`), which is push-only — it fires when a matching
message arrives, and can't look anything up. It's also historically unreliable
when the phone is locked. Not built in, because it would set expectations it
can't meet.

Upgrading to iOS 26 fixes this properly.

### Driving other apps

There's no generic "tap that button in that app." Shortcuts can only use the
actions an app chooses to expose. Spotify in particular exposes very little and
usually needs the app foregrounded — Apple Music works natively.

### Taking a photo unattended

Possible with the camera preview off, but still needs the device unlocked.

---

## Things that would be easy to add

Not included to keep the first version honest and testable, but each is a small
change:

- **More HomeKit branches** — just extend the Atlas Home companion.
- **Conversation memory across runs** — iOS 18 has no persistent storage
  action (`Storage` is iOS 27). The workable route is the free
  [Data Jar](https://datajar.app/) app, or a JSON file in iCloud Drive via
  `Save File` / `Get File`. The file route needs guarding, because iPhone
  storage management can offload files in the Shortcuts folder.
- **A second AI provider** — the request is one action; pointing it at a
  different endpoint is a contained change.
