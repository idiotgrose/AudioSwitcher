import json
import os
import sys
import traceback
import winreg
import logger

APP_NAME = "HeadphoneAudioSwitcher"
REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
CONFIG_DIR = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), APP_NAME
)
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")


def resource_path(relative_path):
  base_path = getattr(
      sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))
  )
  return os.path.join(base_path, relative_path)


def get_exe_path():
  if getattr(sys, "frozen", False):
    return f'"{sys.executable}"'
  app_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
  return f'"{sys.executable}" "{app_path}"'


def is_autostart_enabled():
  try:
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ
    ) as key:
      winreg.QueryValueEx(key, APP_NAME)
      return True
  except FileNotFoundError:
    return False


def set_autostart(enabled: bool):
  try:
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_SET_VALUE
    ) as key:
      if enabled:
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, get_exe_path())
      else:
        try:
          winreg.DeleteValue(key, APP_NAME)
        except FileNotFoundError:
          pass
  except Exception:
    logger.append_log(f"Registry error:\n{traceback.format_exc()}")


def make_empty_slot():
  return {
      "device_name": "",
      "device_id": "",
      "mic_name": "(Keep current mic)",
      "mic_id": "",
      "hotkey": "",
  }


def load_config():
  default_cfg = {
      "start_minimized": False,
      "cycle_hotkey": "",
      "slots": [make_empty_slot() for _ in range(3)],
  }
  if os.path.exists(CONFIG_FILE):
    try:
      with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("slots"), list):
          for s in data["slots"]:
            s.setdefault("device_name", "")
            s.setdefault("device_id", "")
            s.setdefault("mic_name", "(Keep current mic)")
            s.setdefault("mic_id", "")
            s.setdefault("hotkey", "")
          data.setdefault("start_minimized", False)
          data.setdefault("cycle_hotkey", "")
          return data
    except Exception:
      logger.append_log(f"Config load error:\n{traceback.format_exc()}")
  return default_cfg


def save_config(cfg: dict):
  os.makedirs(CONFIG_DIR, exist_ok=True)
  with open(CONFIG_FILE, "w", encoding="utf-8") as f:
    json.dump(cfg, f, indent=2)