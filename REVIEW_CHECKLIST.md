# Code Review Checklist: screenshot-event

A step-by-step checklist for reviewing the whole codebase (about 390 lines across 6 Python files).
Tick each box (`[ ]` → `[x]`) as you go.

**How to use it**

- Go in order: each file builds on the one before it.
- For each file: **Read** the code, **Understand** the listed points, **Try it** (small experiments), then **Check yourself** by answering the questions out loud, without looking.
- If you can't answer a question, re-read that section or ask Claude to walk you through it.
- Estimated time: 2.5–3 hours in total.

Run every "Try it" command from the project folder with the virtual environment active:

```
cd D:\Projects\screenshot-event
.venv\Scripts\Activate.ps1
```

---

## 0. Big picture (10 min)

- [x] Read `README.md`
- [x] I can describe the 4 stages: **notice → understand → save → tidy up**
- [x] I know which file handles each stage:
    - Notice: `watcher.py`
    - Understand: `extractor.py` (plus `schemas.py`, `utils.py`)
    - Save: `google_calendar.py`
    - Tidy up: `watcher.py`
- [x] I know the two ways to run it: `python watcher.py` (always on) and `python main.py image.png` (one image)

**Check yourself**

- [x] What problem does this project solve, in one sentence?
- [x] Which two outside services does it depend on? O

---

## 1. `schemas.py`: the shape of an event (10 min)

**Understand**

- [x] `BaseModel` is Pydantic's base class; `DateInfo` and `CalendarEvent` inherit its methods (line 5, 15)
- [x] `name: type` declares a field, and Pydantic enforces the type when an object is created
- [x] `= Field(description=...)` adds a note, not a default, so every field is still **required**
- [x] The descriptions are sent to OpenAI as part of the schema (hints for the AI)
- [x] `date: DateInfo` nests one model inside another (line 19)
- [ ] `location: str | None` means text or `None` (null) (line 20)
- [ ] `is_event` is listed first on purpose, so the AI decides "is this an event?" before filling in details (lines 16-17)

**Try it** (in `python`)

```python
from schemas import DateInfo
d = dict(start_hour="18", end_hour=21, start_minute=30, end_minute=30,
         start_date="2027-01-28", end_date="2027-01-28", time_zone="America/New_York")
DateInfo(**d)                         # works: "18" is converted to 18
DateInfo(**{**d, "start_hour": "abc"})  # ValidationError
DateInfo(**{**d, "start_hour": 99})     # works! Types are checked, ranges are not
DateInfo.model_json_schema()          # the schema that gets sent to OpenAI
```

- [x] Ran the experiments above

**Check yourself**

- [x] What does Pydantic check, and what does it _not_ check?
      Pydantic checks the objects property type, to the hinted property type in the schema. It doesn't check if value is valid for what its supposed to hold
- [x] Is `location` required? What values can it hold?
      Location is not required. it can hold a str or None.
- [x] Where else in the project is this class used? (Hint: `extractor.
py` and `google_calendar.py`)

---

## 2. `utils.py`: preparing images (10 min)

**Understand**

- [x] `IMAGE_MIME_TYPES` maps file extensions to MIME types (labels that say what kind of file it is) (line 5)
- [x] `is_image()` decides by file **extension** only, not by the file's contents (line 15)
- [x] `encode_image()` reads the file's bytes, converts them to base64 text, and wraps them in a data URL: `data:image/png;base64,...` (line 20)
- [x] Unknown extensions fall back to `image/png` (line 23)

**Try it**

```python
import base64
from pathlib import Path
from utils import is_image, encode_image

# is_image() only looks at the extension
print(is_image("flyer.PNG"), is_image("notes.txt"), is_image("notes.png"))

# The raw PNG bytes: binary, not text
raw = Path("Images/test1.png").read_bytes()
print(raw[:8])           # b'\x89PNG\r\n\x1a\n' (the PNG header)
print(list(raw[:3]))     # [137, 80, 78]

# Base64 builds NEW bytes that use only safe characters
enc = base64.b64encode(raw)
print(type(enc), enc[:4], list(enc[:4]))   # bytes, b'iVBO', [105, 86, 66, 79]

# .decode() relabels them as a str
print(type(enc.decode("utf-8")))

# The final data URL, and the ~33% size increase
url = encode_image("Images/test1.png")
print(url[:60])
print(len(raw), "bytes ->", len(url), "characters")

# The round trip is lossless
print(base64.b64decode(enc) == raw)   # True
```

- [x] Ran the experiments above

**Check yourself**

- [x] Why do we turn the image into base64 instead of sending the file as it is?
- [x] What would happen if you renamed `notes.txt` to `notes.png`?

---

## 3. `extractor.py`: asking OpenAI (25 min)

**Understand**

- [x] `DEFAULT_MODEL` is a pinned snapshot; `OPENAI_MODEL` in `.env` overrides it (line 12, 51)
- [x] Why pin a model: results don't change silently (and the original model was retired)
- [x] `PROMPT` holds the instructions; `{today}` is filled in with today's date (lines 14-34, 48)
- [x] The prompt's rules: is_event, missing years, 24-hour time, IANA time zones, location format, default end time
- [x] `NotAnEventError` is a custom error type based on `ValueError` (line 37)
- [x] `client = client or OpenAI()` reuses a client if one is given (the watcher passes one), otherwise creates one. `OpenAI()` reads `OPENAI_API_KEY` from the environment (line 47)
- [x] `client.responses.parse(...)` sends the prompt and the image in one request (lines 50-63)
- [x] `text_format=CalendarEvent` does two jobs: sends the schema to OpenAI, and turns the reply into a `CalendarEvent` object
- [x] `response.output_parsed` is already a `CalendarEvent` object, not text or a dictionary (line 65)
- [x] Two failure cases: no output (the model refused) → `ValueError`; not an event → `NotAnEventError` (lines 66-69)

**Try it** (uses one small OpenAI call; creates no calendar event)

```
python main.py "Images\processed\springticipation.png" --dry-run
```

- [ ] Ran it and compared the output with the image
- [ ] Ran it a second time and noticed whether anything changed (the AI's answers can vary)

**Check yourself**

- [ ] What exactly is sent to OpenAI in one request?
- [ ] What does Structured Outputs guarantee, and what doesn't it guarantee?
- [ ] Why does the prompt include today's date?
- [ ] What happens if you screenshot a meme?
- [ ] Where does the API key come from, and who pays for each call?

---

## 4. `google_calendar.py`: login and saving the event (30 min)

**Understand: setup (lines 12-17)**

- [ ] `BASE_DIR` makes file paths relative to the project folder, so the app works no matter where you run it from
- [ ] `credentials.json` = the app's ID card with Google; `token.json` = your saved login
- [ ] `SCOPES` = permission to manage calendar events only (least privilege)

**Understand: `_load_credentials()` (lines 20-47)**. Trace the 4 paths:

- [ ] Saved login still valid → use it (lines 26-27)
- [ ] Expired but has a refresh token → refresh quietly (lines 29-31)
- [ ] Refresh fails (revoked, or the 7-day testing limit) → log in again (lines 32-33)
- [ ] No saved login → browser login through `run_local_server` (lines 37-44)
- [ ] The new login is saved back to `token.json` (line 46)
- [ ] The leading `_` in `_load_credentials` means "internal: only used inside this file"

**Understand: the browser login (inside `run_local_server`)**

- [ ] It starts a tiny web server on `localhost` on a random port
- [ ] The library opens the browser with Python's `webbrowser` module
- [ ] Google sends the browser back to `localhost` with a code, which is how the program knows you logged in
- [ ] The program swaps the code for tokens

**Understand: `create_event()` (lines 55-72)**

- [ ] It turns the `CalendarEvent` **object** into a plain **dictionary** in Google's format
- [ ] Google calls the title `summary`
- [ ] `{date.start_hour:02d}` pads to 2 digits, so 9 becomes `09` (line 61)
- [ ] Location is only added if there is one (lines 69-70)
- [ ] `calendarId="primary"` = the main calendar of the logged-in Google account
- [ ] `.insert(...).execute()` sends the request; Google's reply includes `htmlLink`
- [ ] It always creates a **new** event: there's no duplicate check

**Try it**

- [ ] Opened `.venv\Lib\site-packages\google_auth_oauthlib\flow.py` around line 445 and found the `webbrowser` call
- [ ] Found your app under Google Account → Security → third-party access (that's where you could revoke it)

**Check yourself**

- [ ] Why does Google need a login, while OpenAI only needs an API key?
- [ ] What's the difference between an access token and a refresh token?
- [ ] Walk through what happens when `token.json` doesn't exist
- [ ] Why does the login sometimes come back after about a week?
- [ ] What would happen if you screenshotted the same flyer twice?

---

## 5. `watcher.py`: the always-on app (40 min)

**Understand: setup (lines 25-31)**

- [ ] The folder paths: `Images/`, `Images/processed/`, `Images/failed/`
- [ ] `WRITE_SETTLE_SECONDS`: wait 1 second so the file can finish being saved

**Understand: `find_screenshots_folder()` (lines 34-58)**

- [ ] `SCREENSHOTS_FOLDER` in `.env` wins if it's set (lines 40-41)
- [ ] Otherwise it asks the Windows registry where Pictures really is (OneDrive support) (lines 44-55)
- [ ] It falls back to `~/Pictures/Screenshots` (line 56)
- [ ] `next(...)` returns the first folder in the list that exists (line 58)
- [ ] Why this exists: the original hard-coded path didn't exist on your PC

**Understand: `move_into()` (lines 61-66)**

- [ ] It creates the folder if needed (`exist_ok=True`), then moves the file

**Understand: the two handlers**

- [ ] `CopyToImagesHandler` (line 69): Screenshots folder → **copies** into `Images/`; the original is untouched
- [ ] `ScreenshotHandler` (line 82): `Images/` → **processes** each image
- [ ] Handlers inherit from watchdog's `FileSystemEventHandler`; watchdog calls `on_created()` when a file appears
- [ ] Both skip folders and non-images, wait 1 second, and check the file still exists
- [ ] Only one handler processes images, so no image is handled twice

**Understand: `process_screenshot()` (lines 97-119)**. This ties everything together:

- [ ] extract (`extractor.py`) → create (`google_calendar.py`) → move to `processed/` → `return`
- [ ] `except NotAnEventError` → "Skipped" message (line 109)
- [ ] `except Exception` → catches **any** other error, so the watcher never crashes (line 111)
- [ ] After a skip or an error, the image moves to `failed/`, inside its own try/except (lines 114-119)

**Understand: `start_watcher()` (lines 122-152)**

- [ ] Creates an `Observer` and attaches (`schedule`s) each handler to a folder
- [ ] `recursive=False` means subfolders like `processed/` are not watched
- [ ] The `while True: time.sleep(1)` loop only keeps the program alive; it doesn't check folders (lines 145-147)
- [ ] Ctrl+C raises `KeyboardInterrupt`; `finally` stops the observer cleanly (lines 148-152)
- [ ] `if __name__ == "__main__":` only runs when you start this file directly, not when it's imported (line 155)

**Try it**

- [ ] Ran `python watcher.py` and took a Win+Shift+S screenshot of an event (this creates a real event, so delete it afterwards)
- [ ] Took a screenshot of something that isn't an event and saw "Skipped"
- [ ] Looked in `Images/processed/` and `Images/failed/`
- [ ] Stopped the watcher with Ctrl+C

**Check yourself**

- [ ] Why does the Screenshots folder get a "copy only" handler?
- [ ] Event-driven vs. polling: which does this app use, and what's the tradeoff?
- [ ] What happens to screenshots taken while the watcher is off?
- [ ] Why catch every `Exception` here? What's the downside?
- [ ] Follow one screenshot from Win+Shift+S to the calendar, naming each function

---

## 6. `main.py`: the one-image tool (10 min)

**Understand**

- [ ] `argparse` reads command-line arguments: the image path and the `--dry-run` flag (lines 17-24)
- [ ] It checks the file exists before doing anything (lines 26-27)
- [ ] `load_dotenv()` loads `.env` before OpenAI is used (line 29)
- [ ] `NotAnEventError` gives a clean message instead of a crash (lines 31-34)
- [ ] `--dry-run` stops before Google Calendar (lines 39-40)

**Try it**

```
python main.py --help
python main.py nope.png
```

- [ ] Ran both

**Check yourself**

- [ ] How is `main.py` different from `watcher.py`?
- [ ] When would you use `--dry-run`?

---

## 7. Project files and setup (15 min)

- [ ] `requirements.txt`: pinned package versions (`==`), installed with `pip install -r requirements.txt`
- [ ] `.env.example`: a template showing which settings exist, with no real secrets
- [ ] `.gitignore`: keeps secrets (`.env`, `*.json`), screenshots and personal notes out of git
- [ ] I know which secret files exist and what each is for (without opening them):
    - [ ] `.env`: the OpenAI API key
    - [ ] `credentials.json`: the Google OAuth client (the app's ID)
    - [ ] `token.json`: my saved Google login
- [ ] Ran `git log --oneline` and read the commit history, including the cleanup commits

**Check yourself**

- [ ] Why does `*.json` in `.gitignore` matter?
- [ ] What would someone need to set up to run this on their own PC?

---

## 8. Critical review: think like an engineer (20 min)

For each weak spot, check that you can explain **why it matters** and **how you'd fix it**:

- [ ] No automated tests
- [ ] No confirmation before an event is created (AI mistakes go straight into the calendar)
- [ ] No duplicate detection
- [ ] Error handling only prints: no log file, and retries are done by hand
- [ ] One image at a time, and a 1-second wait is a guess at when a file is finished saving
- [ ] Every screenshot is sent to OpenAI (privacy and cost)
- [ ] Windows-only folder detection; files added while the watcher was off are missed
- [ ] The schema checks types but not ranges (`start_hour = 99` passes)
- [ ] `token.json` is stored unencrypted

Look for anything else you'd improve:

- [ ] Is there anything confusing that a comment would help with?
- [ ] Is any function doing too much?
- [ ] Is anything I don't understand still left over? (Note it below and ask.)

---

## 9. Final self-test

Without looking at the code, can you:

- [ ] Explain the project in 2 sentences?
- [ ] Draw the flow: screenshot → watcher → extractor → OpenAI → CalendarEvent → google_calendar → Google → processed/
- [ ] Explain one design decision and its tradeoff (OCR → vision AI, Structured Outputs, event-driven watching, OAuth)?
- [ ] Name 3 things you'd improve next?
- [ ] Explain the bugs found in the review (retired model, OneDrive path, missing year, `.gitignore` ignoring itself)?

---

## Notes and questions

_Write down anything unclear here to ask about later._

-
