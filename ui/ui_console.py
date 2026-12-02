import ctypes
import os
import tkinter as tk
from config_store import resource_path
from logger import append_log, clear_logs_buffer, get_logs_text
from ui.rounded_button import RoundedButton
from ui.theme import BUTTON_BG, BUTTON_HOVER_BG, CARD_BG, TEXT, WINDOW_BG

DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_USE_IMMERSIVE_DARK_MODE_OLD = 19
DWMWA_BORDER_COLOR = 34
DWMWA_CAPTION_COLOR = 35
DWMWA_TEXT_COLOR = 36


def apply_dark_titlebar(window):
  def set_dark_titlebar():
    if not window.winfo_exists():
      return

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    get_parent = user32.GetParent
    get_parent.argtypes = [ctypes.c_void_p]
    get_parent.restype = ctypes.c_void_p
    hwnd = get_parent(window.winfo_id())

    dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
    set_attribute = dwmapi.DwmSetWindowAttribute
    set_attribute.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint,
        ctypes.c_void_p,
        ctypes.c_uint,
    ]
    set_attribute.restype = ctypes.c_long

    failures = []

    def apply_attribute(attribute, value):
      return set_attribute(
          hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
      )

    dark_result = apply_attribute(
        DWMWA_USE_IMMERSIVE_DARK_MODE, ctypes.c_int(1)
    )
    if dark_result != 0:
      old_dark_result = apply_attribute(
          DWMWA_USE_IMMERSIVE_DARK_MODE_OLD, ctypes.c_int(1)
      )
      if old_dark_result != 0:
        failures.extend(
            (
                f"{DWMWA_USE_IMMERSIVE_DARK_MODE} "
                f"(HRESULT 0x{dark_result & 0xFFFFFFFF:08X})",
                f"{DWMWA_USE_IMMERSIVE_DARK_MODE_OLD} "
                f"(HRESULT 0x{old_dark_result & 0xFFFFFFFF:08X})",
            )
        )

    for attribute, color in (
        (DWMWA_CAPTION_COLOR, 0x00202020),
        (DWMWA_TEXT_COLOR, 0x00FFFFFF),
        (DWMWA_BORDER_COLOR, 0x00202020),
    ):
      result = apply_attribute(attribute, ctypes.c_uint(color))
      if result != 0:
        failures.append(
            f"{attribute} (HRESULT 0x{result & 0xFFFFFFFF:08X})"
        )

    if failures:
      append_log(
          "Windows rejected title bar settings: " + ", ".join(failures)
      )

  if window.winfo_ismapped():
    set_dark_titlebar()
  else:
    window.bind("<Map>", lambda _event: set_dark_titlebar(), add="+")


class ConsoleWindow:

  def __init__(self, root):
    self.root = root
    self.win = None
    self.text_widget = None

  def open(self):
    if self.win and tk.Toplevel.winfo_exists(self.win):
      self.refresh()
      self.win.deiconify()
      self.win.lift()
      return

    self.win = tk.Toplevel(self.root)
    self.win.title("Activity & Error Console")
    self.win.geometry("600x360")
    self.win.configure(bg=WINDOW_BG)
    apply_dark_titlebar(self.win)

    ico_file = resource_path("headphones.ico")
    if os.path.exists(ico_file):
      self.win.iconbitmap(ico_file)

    top_bar = tk.Frame(self.win, bg=WINDOW_BG, padx=10, pady=8)
    top_bar.pack(fill="x")

    tk.Label(
        top_bar,
        text="Action, Event & Error Logs",
        bg=WINDOW_BG,
        fg="#FFFFFF",
        font=("Segoe UI Semibold", 10),
    ).pack(side="left")

    copy_status = tk.Label(
        top_bar,
        text="",
        bg=WINDOW_BG,
        fg="#4CC2FF",
        font=("Segoe UI", 8),
    )
    copy_status.pack(side="left", padx=10)

    def copy_logs():
      append_log("Pressed: Console -> Copy All")
      self.root.clipboard_clear()
      self.root.clipboard_append(get_logs_text())
      copy_status.configure(text="Copied to clipboard!")
      self.win.after(2000, lambda: copy_status.configure(text=""))

    def clear_logs():
      clear_logs_buffer()
      append_log("Pressed: Console -> Clear")
      self.refresh()

    def manual_refresh():
      append_log("Pressed: Console -> Refresh")
      self.refresh()

    RoundedButton(
        top_bar,
        text="Clear",
        bg=BUTTON_BG,
        fg="#EAEAEA",
        activebackground=BUTTON_HOVER_BG,
        activeforeground=TEXT,
        relief="flat",
        font=("Segoe UI", 8),
        padx=10,
        pady=3,
        command=clear_logs,
    ).pack(side="right")

    RoundedButton(
        top_bar,
        text="Refresh",
        bg=BUTTON_BG,
        fg="#EAEAEA",
        activebackground=BUTTON_HOVER_BG,
        activeforeground=TEXT,
        relief="flat",
        font=("Segoe UI", 8),
        padx=10,
        pady=3,
        command=manual_refresh,
    ).pack(side="right", padx=(0, 6))

    RoundedButton(
        top_bar,
        text="Copy All",
        bg=BUTTON_BG,
        fg=TEXT,
        activebackground=BUTTON_HOVER_BG,
        activeforeground=TEXT,
        relief="flat",
        font=("Segoe UI", 8),
        padx=10,
        pady=3,
        command=copy_logs,
    ).pack(side="right", padx=(0, 6))

    text_frame = tk.Frame(self.win, bg=WINDOW_BG, padx=10, pady=4)
    text_frame.pack(fill="both", expand=True)

    scrollbar = tk.Scrollbar(
        text_frame,
        bg=BUTTON_BG,
        troughcolor=WINDOW_BG,
        activebackground=BUTTON_HOVER_BG,
        highlightthickness=0,
        relief="flat",
        bd=0,
    )
    scrollbar.pack(side="right", fill="y")

    self.text_widget = tk.Text(
        text_frame,
        bg="#202020",
        fg="#E0E0E0",
        insertbackground="#FFFFFF",
        relief="flat",
        font=("Consolas", 9),
        wrap="word",
        yscrollcommand=scrollbar.set,
    )
    self.text_widget.pack(fill="both", expand=True)
    scrollbar.config(command=self.text_widget.yview)
    self.refresh()

  def refresh(self):
    if not self.text_widget or not tk.Text.winfo_exists(self.text_widget):
      return
    content = get_logs_text()
    self.text_widget.configure(state="normal")
    self.text_widget.delete("1.0", "end")
    self.text_widget.insert("1.0", content)
    self.text_widget.see("end")
    self.text_widget.configure(state="disabled")