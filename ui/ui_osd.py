import tkinter as tk
import traceback
from logger import append_log
from ui.theme import CARD_BG, WINDOW_BG


class OsdiToast:

  def __init__(self, root):
    self.root = root
    self.win = None
    self.after_id = None

  def show(self, title_text: str, subtitle_text: str = ""):
    try:
      if self.after_id:
        self.root.after_cancel(self.after_id)
        self.after_id = None
      if self.win and tk.Toplevel.winfo_exists(self.win):
        self.win.destroy()

      osd = tk.Toplevel(self.root)
      osd.overrideredirect(True)
      osd.attributes("-topmost", True)
      osd.attributes("-alpha", 0.94)
      osd.configure(bg=WINDOW_BG)

      inner = tk.Frame(
          osd,
          bg=CARD_BG,
          padx=14,
          pady=10,
          highlightbackground="#414141",
          highlightthickness=1,
      )
      inner.pack(fill="both", expand=True)

      tk.Label(
          inner,
          text=title_text,
          bg=CARD_BG,
          fg="#FFFFFF",
          font=("Segoe UI Semibold", 10),
          anchor="w",
      ).pack(fill="x")

      if subtitle_text:
        tk.Label(
            inner,
            text=subtitle_text,
            bg=CARD_BG,
            fg="#A8A8A8",
            font=("Segoe UI", 8),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

      osd.update_idletasks()
      w = max(240, osd.winfo_reqwidth())
      h = osd.winfo_reqheight()
      sw = osd.winfo_screenwidth()
      sh = osd.winfo_screenheight()
      osd.geometry(f"{w}x{h}+{sw - w - 20}+{sh - h - 64}")

      self.win = osd
      self.after_id = self.root.after(1800, self._close)
    except Exception:
      append_log(f"OSD error:\n{traceback.format_exc()}")

  def _close(self):
    self.after_id = None
    if self.win and tk.Toplevel.winfo_exists(self.win):
      self.win.destroy()
      self.win = None