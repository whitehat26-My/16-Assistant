# Building Atlas by hand

Use this if importing `Atlas.shortcut` didn't work. It's also worth skimming
even if the import *did* work, because Part 3 (the **Atlas Home** companion
shortcut) is needed either way for HomeKit.

## Read this first

The compiled Shortcut is 225 actions. **Do not try to reproduce all of it by
hand** — that's hours of tapping and you'd make mistakes.

Instead, Part 1 builds the **core loop** in about 12 actions. That alone gives
you a genuinely working AI assistant: you talk to it, Gemini answers, it speaks
back. Everything in Part 2 is optional and additive — add the intents you
actually want, skip the rest, come back later.

Realistic time:

| Part | Actions | Time | Gives you |
| --- | --- | --- | --- |
| 1 — Core loop | ~12 | 15 min | A talking assistant that answers anything |
| 2 — Each device intent | 3–8 each | 3–5 min each | Timers, reminders, messages, etc. |
| 3 — Atlas Home | 3 | 5 min | HomeKit control |

---

## Before you start

1. Get a free Gemini API key at <https://aistudio.google.com/apikey> — Google
   account, no credit card.
2. Open the **Shortcuts** app → **+** to create a new shortcut.
3. Rename it to exactly **Atlas** (tap the name at the top). The name *is* the
   Siri phrase, so this matters.

Throughout: "add X" means tap **+**, search for X, tap it. To insert a
variable into a field, tap the field, then pick the variable from the bar above
the keyboard.

---

## Part 1 — The core loop

### 1. Text — your API key

Add **Text**. Put your Gemini API key in it, nothing else.

Rename its output: tap the action → the variable it produces → rename to
`geminiKey`. (If renaming is fiddly, skip it and just refer to this action's
output as "Text" below.)

### 2. Ask for Input

Add **Ask for Input**.

- **Prompt**: `What can I do for you?`
- **Input Type**: Text

> When you trigger the shortcut with Siri, this speaks the prompt and listens.
> When you tap it, it shows a text box. Same action — iOS picks the surface.

### 3. Text — the request body

Add another **Text** action. Paste the entire contents of
[`../prompts/request_body.template.json`](../prompts/request_body.template.json)
into it.

Then find this line inside what you pasted:

```json
"text": "REPLACE_WITH_ASKED_INPUT"
```

Delete the words `REPLACE_WITH_ASKED_INPUT` (keep the surrounding quotes) and
insert the **Provided Input** variable from step 2 in its place.

> This is the one shortcut this guide takes. Building that nested JSON with
> Shortcuts' dictionary editor would be dozens of taps and very easy to get
> wrong. A Text action holding raw JSON is equivalent and far more reliable.

### 4. Get Contents of URL

Add **Get Contents of URL**.

- **URL**:
  ```
  https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent
  ```
- Tap **Show More**.
- **Method**: `POST`
- **Headers** — add two:
  | Key | Value |
  | --- | --- |
  | `x-goog-api-key` | the `geminiKey` variable from step 1 |
  | `Content-Type` | `application/json` |
- **Request Body**: **File**
- For the body input, select the **Text** variable from step 3.

> Request Body = **File** (not JSON) is deliberate. It sends the text you built
> in step 3 as the raw body, which is exactly what we want. Setting it to JSON
> would make Shortcuts try to rebuild the structure itself.

### 5. Get Dictionary Value — the model's reply

Add **Get Dictionary Value**.

- **Get**: `Value`
- **Key**: `candidates.0.content.parts.0.text`
- **From**: Contents of URL

> Dotted paths work in this field. This digs the reply text out of Gemini's
> envelope in one action instead of five.

### 6. Get Dictionary from Input

Add **Get Dictionary from Input**, with the output of step 5 as its input.

> Step 5 hands back a *string* that happens to contain JSON. This turns it into
> a dictionary you can read keys from. Because we sent a `responseSchema`,
> that string is always bare JSON — there's no markdown fence to strip.

### 7. Three Get Dictionary Value actions

Add three more **Get Dictionary Value** actions, each reading from the
dictionary produced in step 6:

| Key | Rename output to |
| --- | --- |
| `intent` | `intent` |
| `speak` | `speakText` |
| `args` | `args` |

### 8. Speak Text

Add **Speak Text**, with `speakText` as its input.

**You now have a working assistant.** Run it and ask it something. If it talks
back, the hard part is done — everything below is just adding hands.

---

## Part 2 — Adding intents

Each intent is an **If** action checking `intent`, with the work inside it.

Add them as a **flat list** — one `If` after another, not nested. iOS 18 has no
"Otherwise If", and nesting fifteen levels deep is unmanageable in the editor.

The pattern is always:

```
If  [intent]  is  "<name>"
    Speak Text  [speakText]
    <the action that does the thing>
End If
```

Pick the ones you want:

### timer

```
If intent is "timer"
    Speak Text [speakText]
    Get Dictionary Value  args → "number"    (rename: timerAmount)
    Start Timer  for [timerAmount] minutes
End If
```

### alarm

```
If intent is "alarm"
    Speak Text [speakText]
    Get Dictionary Value  args → "name"   (rename: alarmName)
    Get Dictionary Value  args → "time"   (rename: alarmTime)
    Create Alarm  named [alarmName] at [alarmTime]
End If
```

### reminder

```
If intent is "reminder"
    Speak Text [speakText]
    Get Dictionary Value  args → "title"  (rename: reminderTitle)
    Add New Reminder  [reminderTitle]
End If
```

### calendar_add

```
If intent is "calendar_add"
    Speak Text [speakText]
    Get Dictionary Value  args → "title"  (rename: eventTitle)
    Get Dictionary Value  args → "start"  (rename: eventStartText)
    Date  [eventStartText]                (rename: eventStart)
    Add New Event  titled [eventTitle] starting [eventStart]
End If
```

### note

```
If intent is "note"
    Speak Text [speakText]
    Get Dictionary Value  args → "title"  (rename: noteTitle)
    Get Dictionary Value  args → "text"   (rename: noteBody)
    Append to Note  [noteBody] to [noteTitle]
End If
```

### message — read the note under this one

```
If intent is "message"
    Get Dictionary Value  args → "text"   (rename: messageBody)
    Select Contact                        (rename: messageTo)
    Show Alert   "Send this message?" + [messageBody]     ← Cancel must be ON
    Send Message  [messageBody] to [messageTo]            ← Show When Run OFF
    Speak Text   "Sent."
End If
```

> ⚠️ **Two toggles here decide whether this is safe and whether it works
> hands-free.**
>
> - On **Show Alert**, leave **Show Cancel Button** ON. That's what makes the
>   confirmation real — Cancel stops the whole shortcut. Without it the alert
>   is decoration.
> - On **Send Message**, tap the ⌄ chevron and turn **Show When Run** OFF.
>   With it on, you must tap Send manually every time, which defeats
>   hands-free use. With it off it sends the moment you confirm.
>
> The recipient is picked with **Select Contact** rather than matched from a
> name the model heard. Voice recognition mishears names; this makes texting
> the wrong person structurally impossible.

### call

```
If intent is "call"
    Select Contact                       (rename: callTo)
    Show Alert  "Place this call?"       ← Cancel must be ON
    Call  [callTo]
End If
```

### music

```
If intent is "music"
    Speak Text [speakText]
    Get Dictionary Value  args → "command"   (rename: musicCommand)
    If musicCommand is "play"      → Play
    If musicCommand is "pause"     → Pause
    If musicCommand is "toggle"    → Play/Pause
    If musicCommand is "next"      → Skip Forward
    If musicCommand is "previous"  → Skip Back
End If
```

### device

```
If intent is "device"
    Speak Text [speakText]
    Get Dictionary Value  args → "setting"  (rename: deviceSetting)
    Get Dictionary Value  args → "state"    (rename: deviceState)

    If deviceSetting is "wifi"
        If deviceState is "off"  → Set Wi-Fi   off
        If deviceState is not "off" → Set Wi-Fi on
    If deviceSetting is "bluetooth"     → same shape, Set Bluetooth
    If deviceSetting is "flashlight"    → same shape, Set Flashlight
    If deviceSetting is "dnd"           → same shape, Set Do Not Disturb
    If deviceSetting is "darkmode"      → same shape, Set Appearance
    If deviceSetting is "brightness"
        Get Dictionary Value args → "level"   (rename: brightnessLevel)
        Set Brightness [brightnessLevel]
End If
```

### weather

```
If intent is "weather"
    Get Current Weather
    Get Details of Weather → Temperature   (rename: weatherTemp)
    Get Details of Weather → Condition     (rename: weatherCond)
    Speak Text  "It is [weatherTemp] and [weatherCond]."
End If
```

### location

```
If intent is "location"
    Get Current Location
    Speak Text [speakText]
    Show Result [Current Location]
End If
```

### websearch

```
If intent is "websearch"
    Speak Text [speakText]
    Get Dictionary Value  args → "query"   (rename: searchQuery)
    Search Web for [searchQuery]
End If
```

> This opens Safari, so it's the one intent that can't finish hands-free from
> a locked phone.

### home

```
If intent is "home"
    Speak Text [speakText]
    Get Dictionary Value  args → "text"   (rename: homePhrase)
    Run Shortcut  "Atlas Home"  with input [homePhrase]
End If
```

Needs Part 3.

---

## Part 3 — The Atlas Home companion shortcut

**Everyone needs this one**, whether or not the main import worked.

HomeKit scenes and accessories only exist inside *your* home. Their names can't
be known from outside it, so no file shipped in this repo can contain them. You
wire them up once here, and Atlas calls into it.

1. New shortcut, named exactly **Atlas Home**.
2. Add **If** on **Shortcut Input**:

```
If Shortcut Input contains "movie"
    Control <Your Home>  → run your Movie scene
End If

If Shortcut Input contains "bed"
    Control <Your Home>  → run your Goodnight scene
End If

If Shortcut Input contains "light"
    Control <Your Home>  → toggle your lights
End If
```

The **Control ⟨Home⟩** action is named after your home (e.g. "Control My
Home"). Inside it, tap **Scenes and Accessories** to pick what it touches.

Add a branch per scene you care about. Keep the keywords distinctive — Atlas
passes through roughly what you said, so "movie", "bed", "lights", "away" work
well.

---

## Finishing up

### Put it on the Action Button

**Settings → Action Button** → swipe to **Shortcut** → tap the control beneath
→ choose **Atlas**. Long-press the button to run it.

### Check the name

The shortcut must be named exactly **Atlas** for "Hey Siri, Atlas" to work.

### Then run the checklist

Go through the on-device checklist in [`../README.md`](../README.md). It walks
through granting the Calendar / Reminders / Notes / Location permissions, which
have to be done once from an unlocked phone before anything works hands-free.
