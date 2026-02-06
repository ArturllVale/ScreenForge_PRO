import json
import os

SETTINGS_FILE = "user_settings.json"

def load_settings():
    if not os.path.exists(SETTINGS_FILE):
        return {}
    try:
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_settings(settings):
    try:
        current = load_settings()
        current.update(settings)
        with open(SETTINGS_FILE, "w") as f:
            json.dump(current, f, indent=4)
    except Exception as e:
        print(f"Error saving settings: {e}")

def get_last_region():
    settings = load_settings()
    return settings.get("last_region", None)

def save_last_region(x, y, w, h):
    save_settings({"last_region": {"x": x, "y": y, "w": w, "h": h}})
