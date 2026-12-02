import tkinter as tk
from typing import Callable

from ui.theme import CARD_BG, TEXT


class HoverTooltip:
  def __init__(self, widget, text_getter: Callable[[], str], delay_ms=650):
    self.widget = widget
    self.text_getter = text_getter
    self.delay_ms = delay_ms
    self._after_id = None
    self._window = None

    widget.bind("<Enter>", self._schedule, add="+")
    widget.bind("<Leave>", self._hide, add="+")
    widget.bind("<ButtonPress>", self._hide, add="+")
    widget.bind("<Destroy>", self._on_destroy, add="+")

  def _schedule(self, _event=None):
    self._cancel()
    self._after_id = self.widget.after(self.delay_ms, self._show)

  def _show(self):
    self._after_id = None
    if not self.widget.winfo_exists() or self._window is not None:
      return

    text = self.text_getter()
    if not text:
      return

    window = tk.Toplevel(self.widget)
    window.withdraw()
    window.wm_overrideredirect(True)
    window.attributes("-topmost", True)
    window.configure(bg=CARD_BG)
    tk.Label(
        window,
        text=text,
        bg=CARD_BG,
        fg=TEXT,
        font=("Segoe UI", 9),
        justify="left",
        wraplength=480,
        padx=8,
        pady=4,
        relief="solid",
        borderwidth=1,
        highlightbackground="#5B5B5B",
    ).pack()
    window.update_idletasks()

    x = self.widget.winfo_pointerx() + 12
    y = self.widget.winfo_pointery() + 18
    width = window.winfo_reqwidth()
    height = window.winfo_reqheight()
    if x + width > self.widget.winfo_screenwidth():
      x = self.widget.winfo_pointerx() - width - 12
    if y + height > self.widget.winfo_screenheight():
      y = self.widget.winfo_pointery() - height - 12
    window.geometry(f"+{max(0, x)}+{max(0, y)}")
    window.deiconify()
    self._window = window

  def _hide(self, _event=None):
    self._cancel()
    self._hide_window()

  def _cancel(self):
    if self._after_id is not None:
      self.widget.after_cancel(self._after_id)
      self._after_id = None

  def _hide_window(self):
    if self._window is not None:
      self._window.destroy()
      self._window = None

  def _on_destroy(self, event):
    if event.widget is self.widget:
      self._cancel()
      self._hide_window()
