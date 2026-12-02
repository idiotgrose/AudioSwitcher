import socket
import threading
import traceback
from config_store import APP_NAME, resource_path
from logger import append_log
from PIL import Image
import pystray

IPC_PORT = 49731


def signal_existing_instance():
  try:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    s.connect(("127.0.0.1", IPC_PORT))
    s.sendall(b"SHOW")
    s.close()
  except Exception:
    pass


def start_ipc_listener(on_show_callback):
  def listen():
    try:
      srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
      srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
      srv.bind(("127.0.0.1", IPC_PORT))
      srv.listen(2)
      while True:
        conn, _ = srv.accept()
        data = conn.recv(64)
        conn.close()
        if data == b"SHOW":
          append_log("Second launch detected -> bringing window to front")
          on_show_callback()
    except Exception:
      pass

  threading.Thread(target=listen, daemon=True).start()


def create_tray_icon(menu_builder):
  try:
    icon_image = Image.open(resource_path("headphones.ico"))
    icon = pystray.Icon(APP_NAME, icon_image, "Audio Switcher", menu_builder())
    threading.Thread(target=icon.run, daemon=True).start()
    return icon
  except Exception:
    append_log(f"Tray icon error:\n{traceback.format_exc()}")
    return None