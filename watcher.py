"""Watch for new screenshots and turn each one into a Google Calendar event.

Usage:
    python watcher.py

Images saved to Images/ are processed. Screenshots saved to the system's screenshot
folder (Windows: Pictures/Screenshots, macOS: the Desktop or the folder chosen in the
Screenshot app) are copied into Images/ first, so the original is left untouched.
Successful images move to Images/processed/, failed ones to Images/failed/.
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from extractor import NotAnEventError, extract_event
from google_calendar import create_event
from utils import is_image

BASE_DIR = Path(__file__).resolve().parent
IMAGES_FOLDER = BASE_DIR / "Images"
PROCESSED_FOLDER = IMAGES_FOLDER / "processed"
FAILED_FOLDER = IMAGES_FOLDER / "failed"

# Seconds to wait after a file appears so the program saving it can finish writing.
WRITE_SETTLE_SECONDS = 1

SCREENSHOT_SHORTCUT = "Cmd+Shift+4" if sys.platform == "darwin" else "Win+Shift+S"


def find_screenshots_folder() -> Path:
    """Return the folder the system saves screenshots to.

    SCREENSHOTS_FOLDER in .env overrides this.
    Windows: the Pictures folder is often moved (for example into OneDrive), so ask
    Windows where it is instead of assuming ~/Pictures.
    macOS: use the location set in the Screenshot app (Cmd+Shift+5 > Options),
    which is the Desktop unless it was changed.
    """
    if override := os.getenv("SCREENSHOTS_FOLDER"):
        return Path(override).expanduser()

    candidates = []
    if sys.platform == "win32":
        import winreg  # pylint: disable=import-error  # Windows-only module

        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            ) as key:
                pictures = winreg.QueryValueEx(key, "My Pictures")[0]
            candidates.append(
                Path(os.path.expandvars(pictures)) / "Screenshots")
        except OSError:
            pass
        candidates.append(Path.home() / "Pictures" / "Screenshots")
    elif sys.platform == "darwin":
        try:
            location = subprocess.run(
                ["defaults", "read", "com.apple.screencapture", "location"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            if location:
                candidates.append(Path(location).expanduser())
        except (OSError, subprocess.CalledProcessError):
            pass  # Not set: macOS saves to the Desktop
        candidates.append(Path.home() / "Desktop")
    else:
        candidates.append(Path.home() / "Pictures" / "Screenshots")

    return next((path for path in candidates if path.exists()), candidates[0])


def move_into(file_path: Path, folder: Path) -> Path:
    """Move a file into a folder (creating it if needed) and return the new path."""
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / file_path.name
    shutil.move(str(file_path), str(destination))
    return destination


class NewImageHandler(FileSystemEventHandler):
    """Calls handle_image() for each new image that appears directly in one folder.

    An image can appear in two ways: saved straight into the folder (a "created"
    event), or renamed or moved into it (a "moved" event). macOS screenshots arrive
    the second way: they are written as a hidden temporary file, then renamed.
    """

    def __init__(self, folder: Path):
        self.folder = folder.resolve()

    def on_created(self, event):
        if not event.is_directory:
            self._on_new_file(Path(event.src_path))

    def on_moved(self, event):
        if not event.is_directory:
            self._on_new_file(Path(event.dest_path))

    def _on_new_file(self, file_path: Path) -> None:
        if file_path.name.startswith(".") or not is_image(file_path):
            return  # Hidden temporary file, or not an image
        if file_path.parent.resolve() != self.folder:
            return  # Moved into a subfolder, such as Images/processed/

        time.sleep(WRITE_SETTLE_SECONDS)
        if file_path.exists():  # It may have been moved or deleted meanwhile
            self.handle_image(file_path)

    def handle_image(self, file_path: Path) -> None:
        raise NotImplementedError


class CopyToImagesHandler(NewImageHandler):
    """Copies new screenshots from another folder into Images/ for processing."""

    def handle_image(self, file_path: Path) -> None:
        shutil.copy2(file_path, IMAGES_FOLDER / file_path.name)


class ScreenshotHandler(NewImageHandler):
    """Processes new images in Images/: extract the event, create it, file the image."""

    def __init__(self, folder: Path):
        super().__init__(folder)
        self.client = OpenAI()

    def handle_image(self, file_path: Path) -> None:
        print(f"\nNew screenshot detected: {file_path.name}")
        try:
            print("  Analyzing image with AI...")
            event = extract_event(file_path, client=self.client)
            print(f"  Extracted event: {event.name}")

            created = create_event(event)
            print(f"  Event created: {created.get('htmlLink')}")

            print(f"  Moved to: {move_into(file_path, PROCESSED_FOLDER)}")
            return
        except NotAnEventError:
            print("  Skipped: no event found in this image")
        except Exception as error:  # Keep the watcher alive whatever goes wrong
            print(f"  Error processing {file_path.name}: {error}")

        # Not an event, or something failed: set the image aside in failed/
        if file_path.exists():
            try:
                print(f"  Moved to: {move_into(file_path, FAILED_FOLDER)}")
            except OSError as move_error:
                print(
                    f"  Could not move to {FAILED_FOLDER.name}/: {move_error}")


def start_watcher(watch_screenshots_folder: bool = True) -> None:
    """Watch the folders until Ctrl+C is pressed."""
    IMAGES_FOLDER.mkdir(exist_ok=True)

    observer = Observer()
    observer.schedule(ScreenshotHandler(IMAGES_FOLDER),
                      str(IMAGES_FOLDER), recursive=False)
    print(f"Watching: {IMAGES_FOLDER}")

    if watch_screenshots_folder:
        screenshots = find_screenshots_folder()
        if screenshots.exists():
            observer.schedule(CopyToImagesHandler(screenshots),
                              str(screenshots), recursive=False)
            print(f"Watching: {screenshots}")
        else:
            print(f"Warning: screenshots folder not found ({screenshots}).")
            print("  Set SCREENSHOTS_FOLDER in .env to watch it.")

    observer.start()
    print("\nScreenshot watcher is running.")
    print(f"  - Press {SCREENSHOT_SHORTCUT} to take a screenshot")
    print("  - Or save an image into the Images folder")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping watcher...")
    finally:
        observer.stop()
        observer.join()


if __name__ == "__main__":
    load_dotenv()
    start_watcher()
