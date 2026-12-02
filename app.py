import ctypes
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk
import traceback
from datetime import date
import audio_win

from config_store import (
    APP_NAME,
    is_autostart_enabled,
    load_config,
    resource_path,
    save_config,
    set_autostart,
)
import keyboard
from logger import append_log, install_exception_hooks, set_app_ref
import pystray
from tray_ipc import create_tray_icon, signal_existing_instance, start_ipc_listener
from ui.ui_console import ConsoleWindow, apply_dark_titlebar
from ui.ui_osd import OsdiToast
from ui.rounded_button import RoundedButton
from ui.tooltip import HoverTooltip
from ui.theme import (
    BUTTON_BG,
    BUTTON_HOVER_BG,
    CARD_BG,
    IN_USE_BG,
    IN_USE_BORDER,
    IN_USE_HOVER_BG,
    PRIMARY_BG,
    PRIMARY_BORDER,
    TEXT,
    WINDOW_BG,
)

MUTEX_NAME = "Global\\HeadphoneAudioSwitcher_SingleInstance_Mutex"


class AudioSwitcherApp:

  def __init__(self):
    self.root = tk.Tk()
    self.root.title("Audio Switcher")
    self.root.resizable(False, False)
    self.root.configure(bg=WINDOW_BG)
    self.root.report_callback_exception = self.handle_tk_error
    apply_dark_titlebar(self.root)

    ico_file = resource_path("headphones.ico")
    if os.path.exists(ico_file):
      self.root.iconbitmap(ico_file)

    self.root.protocol("WM_DELETE_WINDOW", self.on_titlebar_close_click)

    self.main_frame = None
    self.console_ui = ConsoleWindow(self.root)
    self.osd_ui = OsdiToast(self.root)
    self.hotkey_handles = []
    self.active_slot_idx = -1
    self.tray_icon = None

    self.playback_devices, self.recording_devices = audio_win.get_audio_devices()
    self.config = load_config()

    self.autostart_var = tk.BooleanVar(value=is_autostart_enabled())
    self.start_minimized_var = tk.BooleanVar(
        value=self.config.get("start_minimized", False)
    )
    self.cycle_hotkey_var = tk.StringVar(
        value=self.config.get("cycle_hotkey", "")
    )
    self.status_var = tk.StringVar(value="Ready")

    self.slots_data = []
    self._init_slot_vars_from_config()
    self.detect_active_slot()
    self.build_ui()
    self.register_all_hotkeys()
    self.tray_icon = create_tray_icon(self.build_tray_menu)
    start_ipc_listener(self.show_window)

    if self.start_minimized_var.get():
      self.root.withdraw()
      append_log("Started minimized to tray.")

    append_log("Audio Switcher started.")

  def refresh_console_text(self):
    self.console_ui.refresh()

  def _init_slot_vars_from_config(self):
    self.slots_data = []
    for slot_cfg in self.config.get("slots", []):
      self.slots_data.append({
          "device_var": tk.StringVar(value=slot_cfg.get("device_name", "")),
          "device_id": slot_cfg.get("device_id", ""),
          "mic_var": tk.StringVar(
              value=slot_cfg.get("mic_name", "(Keep current mic)")
          ),
          "mic_id": slot_cfg.get("mic_id", ""),
          "hotkey_var": tk.StringVar(value=slot_cfg.get("hotkey", "")),
          "hotkey_btn": None,
          "use_btn": None,
      })

  def handle_tk_error(self, exc_type, exc_value, exc_tb):
    tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    append_log(f"UI CALLBACK ERROR:\n{tb_text}")
    self.status_var.set("Error occurred — click Console to view")

  def detect_active_slot(self):
    current_id = audio_win.get_default_playback_id()
    self.active_slot_idx = -1
    if current_id:
      for i, s in enumerate(self.slots_data):
        name = s["device_var"].get()
        dev_id = self.playback_devices.get(name) or s.get("device_id", "")
        if dev_id and dev_id == current_id:
          self.active_slot_idx = i
          break
    self.update_use_buttons()

  def update_use_buttons(self):
    for i, slot in enumerate(self.slots_data):
      button = slot.get("use_btn")
      if not button:
        continue
      in_use = i == self.active_slot_idx
      button.configure(
          text="In Use" if in_use else "Use",
          bg=IN_USE_BG if in_use else BUTTON_BG,
          fg=TEXT,
          activebackground=IN_USE_HOVER_BG if in_use else BUTTON_HOVER_BG,
          activeforeground=TEXT,
          bordercolor=IN_USE_BORDER if in_use else PRIMARY_BORDER,
          borderwidth=1,
      )

  def persist_state(self):
    self.config["start_minimized"] = self.start_minimized_var.get()
    self.config["cycle_hotkey"] = self.cycle_hotkey_var.get()
    serialized = []
    for s in self.slots_data:
      name = s["device_var"].get()
      dev_id = self.playback_devices.get(name, s.get("device_id", ""))
      mic_name = s["mic_var"].get()
      mic_id = (
          ""
          if mic_name == "(Keep current mic)"
          else self.recording_devices.get(mic_name, s.get("mic_id", ""))
      )
      s["device_id"] = dev_id
      s["mic_id"] = mic_id
      serialized.append({
          "device_name": name,
          "device_id": dev_id,
          "mic_name": mic_name,
          "mic_id": mic_id,
          "hotkey": s["hotkey_var"].get(),
      })
    self.config["slots"] = serialized
    save_config(self.config)
    self.register_all_hotkeys()
    self.update_tray_menu()

  def rebuild_ui(self):
    self.persist_state()
    if self.main_frame and tk.Widget.winfo_exists(self.main_frame):
      self.main_frame.destroy()
    self.build_ui()
    self.console_ui.refresh()

  def build_ui(self):
    style = ttk.Style()
    style.theme_use("clam")
    self.root.option_add("*Listbox.background", "#323232")
    self.root.option_add("*Listbox.foreground", TEXT)
    self.root.option_add("*Listbox.selectBackground", PRIMARY_BG)
    self.root.option_add("*Listbox.selectForeground", TEXT)
    self.root.option_add("*Listbox.font", ("Segoe UI", 9))
    self.root.option_add("*Listbox.borderWidth", 0)
    self.root.option_add("*Listbox.highlightThickness", 0)
    for name, bg, fg, font in [
        ("TFrame", WINDOW_BG, TEXT, ("Segoe UI", 9)),
        ("TLabel", WINDOW_BG, TEXT, ("Segoe UI", 9)),
        ("Header.TLabel", WINDOW_BG, TEXT, ("Segoe UI Semibold", 12)),
        ("Status.TLabel", WINDOW_BG, "#9A9A9A", ("Segoe UI", 8)),
        ("TCheckbutton", WINDOW_BG, "#EAEAEA", ("Segoe UI", 9)),
    ]:
      style.configure(name, background=bg, foreground=fg, font=font)
    style.map("TCheckbutton", background=[("active", WINDOW_BG)])
    style.configure("ComboboxPopdownFrame", background="#323232")
    style.configure(
        "TCombobox",
        fieldbackground="#323232",
        background="#323232",
        foreground="#FFFFFF",
        arrowcolor="#A0A0A0",
        bordercolor="#3D3D3D",
        lightcolor="#323232",
        darkcolor="#323232",
    )
    style.map(
        "TCombobox",
        background=[
            ("pressed", "#3D3D3D"),
            ("active", "#3D3D3D"),
        ],
        fieldbackground=[("readonly", "#323232")],
        foreground=[("readonly", "#FFFFFF")],
    )
    style.configure(
        "Vertical.TScrollbar",
        background="#414141",
        troughcolor="#242424",
        bordercolor="#242424",
        darkcolor="#414141",
        lightcolor="#414141",
        arrowcolor="#A0A0A0",
        width=14,
    )
    style.map(
        "Vertical.TScrollbar",
        background=[
            ("pressed", "#5A5A5A"),
            ("active", "#505050"),
        ],
        arrowcolor=[("active", "#C0C0C0")],
    )

    self.main_frame = ttk.Frame(self.root, padding=14)
    self.main_frame.pack(fill="both", expand=True)

    top_row = ttk.Frame(self.main_frame)
    top_row.pack(fill="x", pady=(0, 8))
    ttk.Label(
        top_row, text="Audio Output Switcher", style="Header.TLabel"
    ).pack(side="left")
    RoundedButton(
        top_row,
        text="↻ Refresh",
        bg=BUTTON_BG,
        fg="#EAEAEA",
        activebackground=BUTTON_HOVER_BG,
        activeforeground=TEXT,
        relief="flat",
        font=("Segoe UI", 8),
        padx=8,
        pady=2,
        command=self.on_refresh_click,
    ).pack(side="right")

    slots_outer = ttk.Frame(self.main_frame)
    slots_outer.pack(fill="both", expand=True)
    canvas = tk.Canvas(
        slots_outer,
        bg=WINDOW_BG,
        highlightthickness=0,
        bd=0,
        width=510,
        height=min(max(len(self.slots_data), 1) * 72, 288),
    )
    scrollbar = ttk.Scrollbar(
        slots_outer,
        orient="vertical",
        command=canvas.yview,
        style="Vertical.TScrollbar",
    )
    scrollable = ttk.Frame(canvas)
    scrollable.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
    )
    scrollable_window = canvas.create_window(
        (0, 0), window=scrollable, anchor="nw"
    )
    canvas.bind(
        "<Configure>",
        lambda e: canvas.itemconfigure(scrollable_window, width=e.width),
    )
    wheel_remainder = 0

    def scroll_device_list(event):
      nonlocal wheel_remainder
      wheel_remainder -= event.delta
      units = int(wheel_remainder / 120)
      if units:
        canvas.yview_scroll(units, "units")
        wheel_remainder -= units * 120
      return "break"

    canvas.bind("<MouseWheel>", scroll_device_list, add="+")

    def bind_scroll_wheel(widget):
      widget.bind("<MouseWheel>", scroll_device_list, add="+")
      for child in widget.winfo_children():
        bind_scroll_wheel(child)

    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    if len(self.slots_data) > 4:
      scrollbar.pack(side="right", fill="y")

    pb_names = list(self.playback_devices.keys())
    mic_names = ["(Keep current mic)"] + list(self.recording_devices.keys())

    for i, slot in enumerate(self.slots_data):
      card = tk.Frame(
          scrollable,
          bg=CARD_BG,
          highlightbackground="#343434",
          highlightthickness=1,
          padx=10,
          pady=7,
      )
      card.pack(fill="x", pady=3)
      r1 = tk.Frame(card, bg=CARD_BG)
      r1.pack(fill="x")

      tk.Label(
          r1,
          text=f"Device {i+1}:",
          width=9,
          anchor="w",
          bg=CARD_BG,
          fg="#EAEAEA",
          font=("Segoe UI", 9),
      ).pack(side="left")
      combo = ttk.Combobox(
          r1,
          textvariable=slot["device_var"],
          values=pb_names,
          state="readonly",
          width=29,
      )
      combo.pack(side="left", fill="x", expand=True, padx=(0, 6))
      combo.bind(
          "<<ComboboxSelected>>", lambda e, idx=i: self.on_slot_change(idx)
      )
      HoverTooltip(combo, combo.get)

      hk_btn = RoundedButton(
          r1,
          text=slot["hotkey_var"].get() or "Set Hotkey",
          width=11,
          bg=BUTTON_BG,
          fg="#FFFFFF",
          activebackground=BUTTON_HOVER_BG,
          activeforeground="#FFFFFF",
          relief="flat",
          font=("Segoe UI", 8),
          pady=2,
          command=lambda idx=i: self.start_hotkey_capture(idx),
      )
      hk_btn.pack(side="left", padx=(0, 3))
      slot["hotkey_btn"] = hk_btn

      RoundedButton(
          r1,
          text="✕",
          width=2,
          bg=BUTTON_BG,
          fg="#AAAAAA",
          activebackground=BUTTON_HOVER_BG,
          activeforeground="#FFFFFF",
          relief="flat",
          font=("Segoe UI", 8),
          pady=2,
          command=lambda idx=i: self.clear_hotkey(idx),
      ).pack(side="left", padx=(0, 3))
      use_btn = RoundedButton(
          r1,
          text="Use",
          width=6,
          bg=BUTTON_BG,
          fg=TEXT,
          activebackground=BUTTON_HOVER_BG,
          activeforeground=TEXT,
          bordercolor=PRIMARY_BORDER,
          borderwidth=1,
          relief="flat",
          font=("Segoe UI", 8),
          pady=2,
          command=lambda idx=i: self.on_use_click(idx),
      )
      slot["use_btn"] = use_btn
      use_btn.pack(side="left", padx=(0, 5))
      RoundedButton(
          r1,
          text="✕",
          width=2,
          bg=CARD_BG,
          fg="#9E9E9E",
          activebackground="#8A251B",
          activeforeground="#FFFFFF",
          relief="flat",
          font=("Segoe UI", 8),
          pady=2,
          command=lambda idx=i: self.remove_slot(idx),
      ).pack(side="right")

      r2 = tk.Frame(card, bg=CARD_BG)
      r2.pack(fill="x", pady=(5, 0))
      tk.Label(
          r2,
          text="Mic:",
          width=9,
          anchor="w",
          bg=CARD_BG,
          fg="#A0A0A0",
          font=("Segoe UI", 9),
      ).pack(side="left")
      mic_combo = ttk.Combobox(
          r2,
          textvariable=slot["mic_var"],
          values=mic_names,
          state="readonly",
          width=29,
      )
      mic_combo.pack(side="left", fill="x", expand=True)
      mic_combo.bind(
          "<<ComboboxSelected>>", lambda e, idx=i: self.on_mic_change(idx)
      )
      HoverTooltip(mic_combo, mic_combo.get)

    bind_scroll_wheel(scrollable)

    add_row = ttk.Frame(self.main_frame)
    add_row.pack(fill="x", pady=(6, 2))
    RoundedButton(
        add_row,
        text="+  Add Device",
        bg=BUTTON_BG,
        fg="#D8D8D8",
        activebackground=BUTTON_HOVER_BG,
        activeforeground=TEXT,
        relief="flat",
        font=("Segoe UI", 8, "bold"),
        padx=12,
        pady=4,
        command=self.add_slot,
    ).pack(anchor="w")

    cycle_row = ttk.Frame(self.main_frame)
    cycle_row.pack(fill="x", pady=(8, 4))
    ttk.Label(cycle_row, text="Cycle Devices Hotkey:").pack(
        side="left", padx=(0, 8)
    )
    self.cycle_btn = RoundedButton(
        cycle_row,
        text=self.cycle_hotkey_var.get() or "Set Cycle Key",
        width=14,
        bg=BUTTON_BG,
        fg="#FFFFFF",
        activebackground=BUTTON_HOVER_BG,
        activeforeground="#FFFFFF",
        relief="flat",
        font=("Segoe UI", 8),
        pady=3,
        command=self.start_cycle_hotkey_capture,
    )
    self.cycle_btn.pack(side="left", padx=(0, 4))
    RoundedButton(
        cycle_row,
        text="✕",
        width=2,
        bg=BUTTON_BG,
        fg="#AAAAAA",
        activebackground=BUTTON_HOVER_BG,
        activeforeground="#FFFFFF",
        relief="flat",
        font=("Segoe UI", 8),
        pady=3,
        command=self.clear_cycle_hotkey,
    ).pack(side="left", padx=(0, 8))
    RoundedButton(
        cycle_row,
        text="Cycle Now",
        bg=BUTTON_BG,
        fg="#EAEAEA",
        activebackground=BUTTON_HOVER_BG,
        activeforeground=TEXT,
        relief="flat",
        font=("Segoe UI", 8),
        padx=8,
        pady=3,
        command=self.on_cycle_now_click,
    ).pack(side="left")

    chk_row = ttk.Frame(self.main_frame)
    chk_row.pack(fill="x", pady=(6, 4))
    ttk.Checkbutton(
        chk_row,
        text="Start with Windows",
        variable=self.autostart_var,
        command=self.on_autostart_toggle,
    ).pack(side="left", padx=(0, 16))
    ttk.Checkbutton(
        chk_row,
        text="Start minimized to tray",
        variable=self.start_minimized_var,
        command=self.on_start_minimized_toggle,
    ).pack(side="left")

    ttk.Label(
        self.main_frame, textvariable=self.status_var, style="Status.TLabel"
    ).pack(anchor="w", pady=(2, 6))

    try:
      with open(resource_path("build_number.txt"), "r", encoding="ascii") as f:
        build_number = int(f.read().strip())
      build_label = f"Build {build_number:04d}"
    except FileNotFoundError:
      build_label = "Source build"

    btn_frame = ttk.Frame(self.main_frame)
    btn_frame.pack(fill="x", side="bottom")
    RoundedButton(
        btn_frame,
        text="Hide to Tray",
        bg=BUTTON_BG,
        fg="#FFFFFF",
        activebackground=BUTTON_HOVER_BG,
        activeforeground=TEXT,
        relief="flat",
        font=("Segoe UI", 9),
        padx=12,
        pady=4,
        command=self.on_hide_to_tray_click,
    ).pack(side="left")
    RoundedButton(
        btn_frame,
        text="Console",
        bg=BUTTON_BG,
        fg="#CCCCCC",
        activebackground=BUTTON_HOVER_BG,
        activeforeground=TEXT,
        relief="flat",
        font=("Segoe UI", 9),
        padx=10,
        pady=4,
        command=self.on_console_button_click,
    ).pack(side="left", padx=(6, 0))
    tk.Label(
        btn_frame,
        text=f"miki // {date.today().year} // {build_label}",
        bg=WINDOW_BG,
        fg="#777777",
        font=("Segoe UI", 7),
    ).pack(side="right")

    self.update_use_buttons()
    self.root.update_idletasks()
    width = max(545, self.root.winfo_reqwidth())
    self.root.geometry(f"{width}x{self.root.winfo_reqheight()}")

  def on_refresh_click(self):
    append_log("Pressed: Refresh devices")
    self.refresh_devices()

  def on_use_click(self, idx):
    name = self.slots_data[idx]["device_var"].get() or "(unassigned)"
    append_log(f"Pressed: Use on Device {idx+1} ({name})")
    self.activate_slot(idx, show_osd=False)

  def on_cycle_now_click(self):
    append_log("Pressed: Cycle Now")
    self.cycle_next_slot(show_osd=False)

  def on_autostart_toggle(self):
    state = self.autostart_var.get()
    append_log(f"Pressed: Start with Windows -> {'ON' if state else 'OFF'}")
    set_autostart(state)

  def on_start_minimized_toggle(self):
    state = self.start_minimized_var.get()
    append_log(
        f"Pressed: Start minimized to tray -> {'ON' if state else 'OFF'}"
    )
    self.persist_state()

  def on_hide_to_tray_click(self):
    append_log("Pressed: Hide to Tray")
    self.hide_window()

  def on_titlebar_close_click(self):
    append_log("Pressed: Window X (hide to tray)")
    self.hide_window()

  def on_console_button_click(self):
    append_log("Pressed: Console")
    self.console_ui.open()

  def add_slot(self):
    self.slots_data.append({
        "device_var": tk.StringVar(value=""),
        "device_id": "",
        "mic_var": tk.StringVar(value="(Keep current mic)"),
        "mic_id": "",
        "hotkey_var": tk.StringVar(value=""),
        "hotkey_btn": None,
        "use_btn": None,
    })
    append_log(f"Pressed: + Add Device (total slots: {len(self.slots_data)})")
    self.rebuild_ui()
    self.status_var.set(f"Added Device {len(self.slots_data)}")

  def remove_slot(self, idx):
    if 0 <= idx < len(self.slots_data):
      removed_name = self.slots_data[idx]["device_var"].get() or "(empty)"
      removed_num = idx + 1
      self.slots_data.pop(idx)
      append_log(f"Pressed: Remove Device {removed_num} ({removed_name})")
      self.rebuild_ui()
      self.detect_active_slot()
      self.update_tray_menu()
      self.status_var.set(f"Removed Device {removed_num}")

  def on_slot_change(self, idx):
    name = self.slots_data[idx]["device_var"].get()
    append_log(f"Selected Device {idx+1} output: '{name}'")
    self.persist_state()
    self.detect_active_slot()
    self.status_var.set(f"Saved Device {idx+1}")

  def on_mic_change(self, idx):
    mic = self.slots_data[idx]["mic_var"].get()
    append_log(f"Selected Device {idx+1} mic: '{mic}'")
    self.persist_state()
    self.status_var.set(f"Saved Device {idx+1} mic")

  def refresh_devices(self):
    self.playback_devices, self.recording_devices = audio_win.get_audio_devices()
    pb_names = list(self.playback_devices.keys())
    mic_names = ["(Keep current mic)"] + list(self.recording_devices.keys())
    pb_var_ids = {str(s["device_var"]) for s in self.slots_data}
    for widget in self._walk_widgets(self.main_frame):
      if isinstance(widget, ttk.Combobox):
        widget["values"] = (
            pb_names if widget.cget("textvariable") in pb_var_ids else mic_names
        )
    self.detect_active_slot()
    self.update_tray_menu()
    msg = f"Found {len(pb_names)} outputs, {len(self.recording_devices)} mics"
    append_log(msg)
    self.status_var.set(msg)

  def _walk_widgets(self, parent):
    if not parent:
      return
    for child in parent.winfo_children():
      yield child
      yield from self._walk_widgets(child)

  def clear_hotkey_handles(self):
    for handle in self.hotkey_handles:
      try:
        keyboard.remove_hotkey(handle)
      except Exception:
        pass
    self.hotkey_handles.clear()

  def start_hotkey_capture(self, idx):
    append_log(f"Pressed: Set Hotkey for Device {idx+1}")
    btn = self.slots_data[idx]["hotkey_btn"]
    if btn:
      btn.configure(text="Press keys...", bg=PRIMARY_BG)
    self.status_var.set(
        f"Press desired hotkey for Device {idx+1} (Esc to cancel)..."
    )

    def capture_thread():
      try:
        self.clear_hotkey_handles()
        combo = keyboard.read_hotkey(suppress=False)
        self.root.after(0, lambda: self.finish_hotkey_capture(idx, combo))
      except Exception:
        append_log(f"Hotkey capture error:\n{traceback.format_exc()}")
        self.root.after(0, lambda: self.finish_hotkey_capture(idx, ""))

    threading.Thread(target=capture_thread, daemon=True).start()

  def finish_hotkey_capture(self, idx, combo):
    if idx >= len(self.slots_data):
      return
    slot = self.slots_data[idx]
    btn = slot["hotkey_btn"]
    if combo and combo != "esc":
      slot["hotkey_var"].set(combo)
      if btn:
        btn.configure(text=combo, bg=BUTTON_BG)
      append_log(f"Captured hotkey for Device {idx+1}: '{combo}'")
      self.status_var.set(f"Device {idx+1} hotkey set to: {combo}")
    else:
      prev = slot["hotkey_var"].get() or "Set Hotkey"
      if btn:
        btn.configure(text=prev, bg=BUTTON_BG)
      append_log(f"Cancelled hotkey capture for Device {idx+1}")
      self.status_var.set("Hotkey cancelled")
    self.persist_state()

  def clear_hotkey(self, idx):
    if idx >= len(self.slots_data):
      return
    slot = self.slots_data[idx]
    old_hk = slot["hotkey_var"].get()
    slot["hotkey_var"].set("")
    if slot["hotkey_btn"]:
      slot["hotkey_btn"].configure(text="Set Hotkey", bg=BUTTON_BG)
    append_log(f"Pressed: Clear hotkey on Device {idx+1} (was '{old_hk}')")
    self.persist_state()
    self.status_var.set(f"Cleared Device {idx+1} hotkey")

  def start_cycle_hotkey_capture(self):
    append_log("Pressed: Set Cycle Key")
    self.cycle_btn.configure(text="Press keys...", bg=PRIMARY_BG)
    self.status_var.set("Press desired Cycle hotkey (Esc to cancel)...")

    def capture_thread():
      try:
        self.clear_hotkey_handles()
        combo = keyboard.read_hotkey(suppress=False)
        self.root.after(0, lambda: self.finish_cycle_hotkey_capture(combo))
      except Exception:
        append_log(f"Cycle hotkey capture error:\n{traceback.format_exc()}")
        self.root.after(0, lambda: self.finish_cycle_hotkey_capture(""))

    threading.Thread(target=capture_thread, daemon=True).start()

  def finish_cycle_hotkey_capture(self, combo):
    if combo and combo != "esc":
      self.cycle_hotkey_var.set(combo)
      self.cycle_btn.configure(text=combo, bg=BUTTON_BG)
      append_log(f"Captured Cycle hotkey: '{combo}'")
      self.status_var.set(f"Cycle hotkey set to: {combo}")
    else:
      prev = self.cycle_hotkey_var.get() or "Set Cycle Key"
      self.cycle_btn.configure(text=prev, bg=BUTTON_BG)
      append_log("Cancelled Cycle hotkey capture")
      self.status_var.set("Cycle hotkey cancelled")
    self.persist_state()

  def clear_cycle_hotkey(self):
    old_hk = self.cycle_hotkey_var.get()
    self.cycle_hotkey_var.set("")
    self.cycle_btn.configure(text="Set Cycle Key", bg=BUTTON_BG)
    append_log(f"Pressed: Clear Cycle hotkey (was '{old_hk}')")
    self.persist_state()
    self.status_var.set("Cleared cycle hotkey")

  def register_all_hotkeys(self):
    self.clear_hotkey_handles()
    for i, slot in enumerate(self.slots_data):
      hk = slot["hotkey_var"].get().strip()
      if hk:
        try:
          self.hotkey_handles.append(
              keyboard.add_hotkey(
                  hk, lambda idx=i, key=hk: self._on_hotkey_triggered(idx, key)
              )
          )
        except Exception as e:
          append_log(f"Hotkey error for '{hk}':\n{traceback.format_exc()}")
          self.status_var.set(f"Hotkey error: {e}")
    cycle_hk = self.cycle_hotkey_var.get().strip()
    if cycle_hk:
      try:
        self.hotkey_handles.append(
            keyboard.add_hotkey(
                cycle_hk,
                lambda key=cycle_hk: self._on_cycle_hotkey_triggered(key),
            )
        )
      except Exception as e:
        append_log(
            f"Cycle hotkey error for '{cycle_hk}':\n{traceback.format_exc()}"
        )
        self.status_var.set(f"Cycle hotkey error: {e}")

  def _on_hotkey_triggered(self, idx, key):
    append_log(f"Hotkey pressed: '{key}' -> Device {idx+1}")
    self.activate_slot(idx, show_osd=True)

  def _on_cycle_hotkey_triggered(self, key):
    append_log(f"Cycle hotkey pressed: '{key}'")
    self.cycle_next_slot(show_osd=True)

  def cycle_next_slot(self, show_osd=True):
    configured = [
        i for i, s in enumerate(self.slots_data) if s["device_var"].get().strip()
    ]
    if not configured:
      append_log("Cycle skipped: no devices configured")
      self.root.after(
          0, lambda: self.status_var.set("No devices configured to cycle")
      )
      return
    next_idx = (
        configured[(configured.index(self.active_slot_idx) + 1) % len(configured)]
        if self.active_slot_idx in configured
        else configured[0]
    )
    self.activate_slot(next_idx, show_osd=show_osd)

  def activate_slot(self, idx, show_osd=True):
    if idx < 0 or idx >= len(self.slots_data):
      return
    slot = self.slots_data[idx]
    name = slot["device_var"].get()
    dev_id = self.playback_devices.get(name) or slot.get("device_id", "")
    if not dev_id:
      append_log(f"Device {idx+1} not configured")
      self.root.after(
          0, lambda: self.status_var.set(f"Device {idx+1} is not configured")
      )
      return
    if not audio_win.switch_to_device(dev_id):
      self.root.after(
          0, lambda: self.status_var.set(f"Failed to switch to: {name}")
      )
      return
    self.active_slot_idx = idx
    subtitle = ""
    mic_name = slot["mic_var"].get()
    if mic_name and mic_name != "(Keep current mic)":
      mic_id = self.recording_devices.get(mic_name) or slot.get("mic_id", "")
      if mic_id and audio_win.switch_to_device(mic_id):
        subtitle = f"Mic: {mic_name}"
    append_log(f"Switched to: {name}" + (f" ({subtitle})" if subtitle else ""))

    def ui_feedback():
      self.status_var.set(f"Active: {name}")
      self.update_use_buttons()
      self.update_tray_menu()
      if show_osd:
        self.osd_ui.show(f"🎧 {name}", subtitle)

    self.root.after(0, ui_feedback)

  def _make_slot_action(self, idx):
    def action(icon):
      name = self.slots_data[idx]["device_var"].get() or f"Device {idx+1}"
      append_log(f"Tray menu clicked: {name}")
      self.activate_slot(idx, show_osd=True)

    return action

  def _make_slot_checked(self, idx):
    return lambda item: self.active_slot_idx == idx

  def _on_tray_open_settings(self, icon=None, item=None):
    append_log("Tray menu clicked: Open Settings")
    self.show_window()

  def _on_tray_quit(self, icon=None, item=None):
    append_log("Tray menu clicked: Quit")
    self.quit_app()

  def build_tray_menu(self):
    items = []
    for i, slot in enumerate(self.slots_data):
      name = slot["device_var"].get()
      hk = slot["hotkey_var"].get()
      if name:
        label = f"{name} ({hk})" if hk else name
        items.append(
            pystray.MenuItem(
                label,
                self._make_slot_action(i),
                checked=self._make_slot_checked(i),
            )
        )
    if items:
      items.append(pystray.Menu.SEPARATOR)
    items.append(
        pystray.MenuItem(
            "Open Settings", self._on_tray_open_settings, default=True
        )
    )
    items.append(pystray.Menu.SEPARATOR)
    items.append(pystray.MenuItem("Quit", self._on_tray_quit))
    return pystray.Menu(*items)

  def update_tray_menu(self):
    if self.tray_icon:
      self.tray_icon.menu = self.build_tray_menu()

  def show_window(self, icon=None, item=None):
    self.root.after(0, self._reveal)

  def _reveal(self):
    self.refresh_devices()
    self.root.deiconify()
    self.root.lift()
    self.root.focus_force()

  def hide_window(self):
    self.root.withdraw()

  def quit_app(self, icon=None, item=None):
    self.clear_hotkey_handles()
    if self.tray_icon:
      self.tray_icon.stop()
    self.root.after(0, self.root.destroy)

  def run(self):
    self.root.mainloop()


if __name__ == "__main__":
  install_exception_hooks()
  kernel32 = ctypes.windll.kernel32
  mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
  if kernel32.GetLastError() == 183:
    signal_existing_instance()
    sys.exit(0)
  try:
    app = AudioSwitcherApp()
    set_app_ref(app)
    app.run()
  except Exception:
    traceback.print_exc()