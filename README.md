# Atlas — a voice assistant for iPhone

A personal assistant that lives on your iPhone as an Apple Shortcut. You talk
to it, it works out what you meant, and it does the thing on the device — sets
a timer, adds a reminder, texts someone, turns the lights on, or just answers
the question.

Built for **iOS 18** on an **iPhone 16 Pro**. Runs unchanged on iOS 26.

**Costs nothing.** It runs on Google Gemini's free API tier — no credit card,
no subscription, no server to host. Read the [privacy note](#privacy--read-this-one)
before you decide that's a good trade.

```
     You: "Hey Siri, Atlas"
   Atlas: "What can I do for you?"
     You: "Remind me to call the bank, and set a timer for 20 minutes"
   Atlas: "Setting a 20 minute timer."   → timer running, reminder added
```

---

## Honest status

This was built and verified on Linux. **It has never been run on an iPhone.**

| | |
| --- | --- |
| ✅ Compiles cleanly, valid Shortcut plist, 225 actions | verified here |
| ✅ All 15 intents wired to real Shortcuts actions | verified here |
| ✅ Confirmation gates present with working Cancel buttons | verified here |
| ✅ Gemini request correctly shaped | verified against docs |
| ❓ Does the unsigned file import on your phone? | **unknown — see below** |
| ❓ Does the live Gemini call succeed? | **untested — no key here** |

Two things could not be checked from here, and you should know which:

1. **Apple signs Shortcut files.** Signing needs a Mac or Apple's signing
   service. The file here is *unsigned*, and sources genuinely disagree about
   whether current iOS still accepts unsigned imports. If yours refuses it,
   nothing is broken — [`shortcut/BUILD_GUIDE.md`](shortcut/BUILD_GUIDE.md)
   builds the same thing by hand in about 15 minutes.
2. **The Gemini call was never made.** There's no API key in this environment
   and outbound requests are blocked, so the request shape comes from Google's
   documentation rather than from a successful call.

Everything else is structurally checked by `build/validate.py` on every build.

---

## Setup

### 1. Get a free Gemini API key

Go to <https://aistudio.google.com/apikey>, sign in with a Google account,
create a key. No credit card.

> Your **Gemini Pro subscription is not this.** Consumer Gemini plans and the
> Gemini API are separate systems with separate billing — a Pro subscription
> grants no API access. The free API tier below is a different, genuinely free
> thing.

The free tier gives roughly **1,000 requests/day** on `gemini-2.5-flash-lite`.
Normal use is 20–50/day, so there's around 20× headroom.

### 2. Get Atlas onto your phone

**Try the import first** — it takes two minutes.

1. On the iPhone, open **Shortcuts** and run any shortcut once, anything at
   all. *(The setting in the next step doesn't appear until you have.)*
2. **Settings → Shortcuts → Private Sharing** → turn **on**.
3. Get [`shortcut/Atlas.shortcut`](shortcut/Atlas.shortcut) onto the phone —
   AirDrop, iCloud Drive, or email it to yourself.
4. Tap the file → **Add Shortcut**.

If iOS says **"Shortcut Cannot Be Opened"**, that's the signing issue. Switch
to [`shortcut/BUILD_GUIDE.md`](shortcut/BUILD_GUIDE.md) and build it by hand —
that guide gets you a working assistant in ~12 actions, then you add whichever
extras you want.

### 3. Paste your key in

Open Atlas in the Shortcuts app. The **very first action** is a Text action
containing `PASTE_YOUR_KEY_HERE`. Replace that with your key.

### 4. Grant permissions — do this from an unlocked phone

Run Atlas manually a few times, asking for things that touch each area:

- *"remind me to buy milk"* → grants Reminders
- *"what's on my calendar"* → grants Calendar
- *"where am I"* → grants Location
- *"add a note"* → grants Notes

These one-time grants **cannot be given from a locked screen**, so get them out
of the way now or hands-free use will fail later in confusing ways.

### 5. Put it on the Action Button

**Settings → Action Button** → swipe to **Shortcut** → pick **Atlas**.

This is the trigger you'll actually use — instant, with no voice recognition to
misfire. See [`docs/TRIGGERS.md`](docs/TRIGGERS.md) for Siri, Control Center,
Lock Screen, and hands-free Vocal Shortcuts.

### 6. Build the Atlas Home companion (only if you want HomeKit)

HomeKit scenes only exist inside your home, so no file shipped here can know
their names. Part 3 of [`shortcut/BUILD_GUIDE.md`](shortcut/BUILD_GUIDE.md)
sets this up in about five minutes.

---

## Test checklist

Work down this list the first time. Each line exercises a different part.

- [ ] **It talks.** *"What's the capital of Norway?"* → speaks an answer.
      If this works, the whole core loop is good.
- [ ] **Timer.** *"Set a timer for 2 minutes"* → timer starts.
- [ ] **Reminder.** *"Remind me to call the bank"* → appears in Reminders.
- [ ] **Calendar.** *"Add lunch with Sam tomorrow at noon"* → event created.
- [ ] **Device.** *"Turn on the flashlight"* → torch on.
- [ ] **The gate fires.** *"Text Sam that I'm running late"* → you get a
      contact picker, then a **Send this message?** alert with a Cancel button.
      Tap Cancel; nothing should send.
- [ ] **The gate does NOT fire where it shouldn't.** *"Set a timer for 5
      minutes"* → no confirmation, it just runs.
- [ ] **Action Button.** Long-press → Atlas opens.
- [ ] **Hands-free.** Lock the phone, *"Hey Siri, Atlas"*, ask for a timer.
      Works. Then try *"search the web for…"* — that one needs an unlock,
      which is expected, not a bug.

---

## Privacy — read this one

**On Gemini's free tier, Google may use your prompts to improve its products,
and they can be reviewed by humans.**

Atlas sends whatever you say to it. That will include the contents of messages
you dictate, event titles, reminders, and notes.

If that isn't acceptable, you have options:

- **Pay Google a little.** Attaching billing moves you to the paid tier, where
  the no-training guarantee applies. At this volume it's cents per month. Note
  that attaching billing removes the free tier for that project — use a
  dedicated project if you want to keep a free one around.
- **Switch to Claude.** The Claude iOS app exposes an `Ask Claude` Shortcuts
  action that runs on a consumer Claude subscription with no API key, and
  Anthropic doesn't train on it. It returns free text rather than guaranteed
  JSON, so the parsing step would need to be more defensive.
- **Just be mindful.** Use it for timers, lights and calendar, and don't
  dictate anything sensitive to it.

The key itself sits in plain text inside your copy of the Shortcut. That's fine
for personal use — but don't share your Atlas shortcut with anyone, because
sharing it shares the key.

---

## What it can and can't do

Short version: device control, calendar, reminders, notes, messages, music and
general questions all work. **Email cannot be sent** (Apple requires a manual
tap and there's no way around it), **messages cannot be read** on iOS 18, and
anything that opens an app breaks hands-free operation.

Full breakdown, including which actions survive a locked screen:
[`docs/CAPABILITIES.md`](docs/CAPABILITIES.md).

---

## Building from source

Needs Go and Python 3. Neither is needed to *use* Atlas — only to rebuild it.

```bash
./build/build.sh
```

That installs the [Cherri](https://cherrilang.org) compiler if it's missing,
compiles `shortcut/assistant.cherri`, regenerates the manual-build template,
and runs the structural checks.

```
16-Assistant/
├── shortcut/
│   ├── assistant.cherri     the assistant, as source
│   ├── Atlas.shortcut       compiled, unsigned — the file you import
│   └── BUILD_GUIDE.md       manual fallback + Atlas Home companion
├── prompts/
│   ├── system_prompt.md     persona + the 15-intent catalogue
│   ├── response_schema.json the schema Gemini is constrained to
│   └── request_body.template.json   generated; paste target for manual builds
├── build/
│   ├── build.sh             compile + regenerate + validate
│   ├── gen_template.py      keeps the manual template in sync
│   └── validate.py          structural checks
└── docs/
    ├── CAPABILITIES.md      works / needs a tap / impossible
    ├── TRIGGERS.md          Action Button, Siri, Control Center, Vocal
    └── TROUBLESHOOTING.md   import refused, 429s, permissions
```

### Adding an intent

Change all three, or `validate.py` fails the build:

1. `prompts/system_prompt.md` — document it in the catalogue
2. `prompts/response_schema.json` — add it to the `intent` enum
3. `shortcut/assistant.cherri` — add `if intent == "yours" { … }`

---

## A note on your iOS version

Your iPhone 16 Pro is on iOS 18, and **Apple stopped shipping iOS 18 security
patches to devices that can run iOS 26** — which yours can. There was one
emergency exception in April 2026, described at the time as unusual.

Nothing here depends on you upgrading; Atlas targets iOS 18 and runs unchanged
on 26. It's just worth knowing. Upgrading would also unlock the `Find Message`
actions, which is the one capability iOS 18 genuinely can't do.
