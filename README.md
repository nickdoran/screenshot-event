# Screenshot Event

> Created by Nicklas Doran: https://github.com/nickdoran

Take a screenshot of an event (a flyer, an invite, a schedule) and it shows up in your Google Calendar.

A background watcher notices new screenshots, sends each one to OpenAI's vision model, which returns the event details as structured data, and creates the event through the Google Calendar API.

## How it works

1. `watcher.py` watches `Images/` and your screenshots folder, found automatically: on Windows `Pictures/Screenshots` (including when Pictures is in OneDrive), on macOS the Desktop or the folder chosen in the Screenshot app (`Cmd+Shift+5` > Options). New screenshots are copied into `Images/`.
2. `extractor.py` sends the image to OpenAI (`gpt-5.4-mini` by default, configurable with `OPENAI_MODEL`) using Structured Outputs, so the reply always matches the `CalendarEvent` model in `schemas.py`.
3. `google_calendar.py` logs in with Google OAuth and creates the event in your primary calendar.
4. The image moves to `Images/processed/`, or to `Images/failed/` if it isn't an event or something went wrong.

## Setup

Requires Python 3.10+.

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows (macOS/Linux: source .venv/bin/activate)
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and add your OpenAI API key.
3. Set up Google Calendar access:
   - In [Google Cloud Console](https://console.cloud.google.com/), create a project and enable the **Google Calendar API**.
   - Configure the OAuth consent screen and add your Google account as a test user.
   - Create an **OAuth client ID** of type **Desktop app**, download it, and save it as `credentials.json` in the project folder.
   - On the first run a browser window opens to log in. Your login is saved to `token.json`.

`.env`, `credentials.json` and `token.json` contain secrets and are ignored by git.

## Usage

Watch for screenshots continuously:

```bash
python watcher.py
```

Then press `Win+Shift+S` (macOS: `Cmd+Shift+4`) and capture an event, or save an image into `Images/`. Press `Ctrl+C` to stop.

Process a single image:

```bash
python main.py path/to/image.png            # create the event
python main.py path/to/image.png --dry-run  # only print what was extracted
```

To retry a failed image, move it from `Images/failed/` back into `Images/` while the watcher is running.
