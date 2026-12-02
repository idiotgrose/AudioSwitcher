import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

from ui.theme import BUTTON_BG, BUTTON_HOVER_BG, TEXT, WINDOW_BG


class RoundedButton(tk.Canvas):
  def __init__(self, master, **options):
    self._button_options = {
        "text": "",
        "command": None,
        "width": None,
        "bg": BUTTON_BG,
        "fg": TEXT,
        "activebackground": BUTTON_HOVER_BG,
        "activeforeground": TEXT,
        "font": ("Segoe UI", 9),
        "padx": 6,
        "pady": 3,
        "state": tk.NORMAL,
        "bordercolor": None,
        "borderwidth": 0,
    }
    for key in tuple(options):
      if key in self._button_options:
        self._button_options[key] = options.pop(key)
      elif key in ("relief", "bd"):
        options.pop(key)

    try:
      canvas_bg = master.cget("background")
    except tk.TclError:
      canvas_bg = ttk.Style(master).lookup("TFrame", "background") or WINDOW_BG

    super().__init__(
        master,
        background=canvas_bg,
        borderwidth=0,
        highlightthickness=0,
        takefocus=True,
        cursor="hand2",
        **options,
    )
    self._hovered = False
    self._pressed = False
    self.bind("<Configure>", self._redraw)
    self.bind("<Enter>", self._on_enter)
    self.bind("<Leave>", self._on_leave)
    self.bind("<ButtonPress-1>", self._on_press)
    self.bind("<ButtonRelease-1>", self._on_release)
    self.bind("<Return>", self._on_key_press)
    self.bind("<space>", self._on_key_press)
    self._update_size()

  def configure(self, cnf=None, **options):
    if cnf is None and not options:
      return super().configure()
    if isinstance(cnf, dict):
      options = {**cnf, **options}

    redraw = False
    canvas_options = {}
    aliases = {"background": "bg", "foreground": "fg"}
    for key, value in options.items():
      key = aliases.get(key, key)
      if key in self._button_options:
        self._button_options[key] = value
        redraw = True
      elif key in ("relief", "bd"):
        continue
      else:
        canvas_options[key] = value

    if canvas_options:
      super().configure(**canvas_options)
    if redraw:
      self._update_size()

  config = configure

  def cget(self, key):
    key = {"background": "bg", "foreground": "fg"}.get(key, key)
    if key in self._button_options:
      return self._button_options[key]
    return super().cget(key)

  def invoke(self):
    if self._button_options["state"] != tk.DISABLED:
      command = self._button_options["command"]
      if command:
        return command()

  def _update_size(self):
    font = tkfont.Font(self, font=self._button_options["font"])
    text_width = font.measure(self._button_options["text"])
    requested_width = self._button_options["width"]
    if requested_width:
      text_width = max(text_width, font.measure("0") * requested_width)
    width = text_width + 2 * self._button_options["padx"] + 4
    height = font.metrics("linespace") + 2 * self._button_options["pady"] + 2
    super().configure(width=width, height=height)
    self._redraw()

  def _redraw(self, _event=None):
    self.delete("all")
    width = max(self.winfo_width(), self.winfo_reqwidth())
    height = max(self.winfo_height(), self.winfo_reqheight())

    hovered = self._hovered or self._pressed
    enabled = self._button_options["state"] != tk.DISABLED
    fill = (
        self._button_options["activebackground"]
        if hovered and enabled
        else self._button_options["bg"]
    )
    foreground = (
        self._button_options["activeforeground"]
        if hovered and enabled
        else self._button_options["fg"]
    )
    scale = 4
    image = Image.new("RGBA", (width * scale, height * scale), (0, 0, 0, 0))
    radius = min(4, width / 2, height / 2)
    draw = ImageDraw.Draw(image)
    bounds = (0, 0, width * scale - 1, height * scale - 1)
    scaled_radius = int(radius * scale)
    bordercolor = self._button_options["bordercolor"]
    borderwidth = int(self._button_options["borderwidth"] * scale)
    if bordercolor and borderwidth:
      draw.rounded_rectangle(
          bounds, radius=scaled_radius, fill=bordercolor
      )
      inset = borderwidth
      draw.rounded_rectangle(
          (
              inset,
              inset,
              width * scale - 1 - inset,
              height * scale - 1 - inset,
          ),
          radius=max(0, scaled_radius - inset),
          fill=fill,
      )
    else:
      draw.rounded_rectangle(bounds, radius=scaled_radius, fill=fill)
    self._shape_image = ImageTk.PhotoImage(
        image.resize((width, height), Image.Resampling.LANCZOS), master=self
    )
    self.create_image(0, 0, image=self._shape_image, anchor="nw")
    self.create_text(
        width / 2 - 1.5,
        height / 2 - 2,
        text=self._button_options["text"],
        fill=foreground,
        font=self._button_options["font"],
    )

  def _on_enter(self, _event):
    self._hovered = True
    self._redraw()

  def _on_leave(self, _event):
    self._hovered = False
    self._pressed = False
    self._redraw()

  def _on_press(self, _event):
    if self._button_options["state"] == tk.DISABLED:
      return
    self._pressed = True
    self.focus_set()
    self._redraw()

  def _on_release(self, event):
    if self._button_options["state"] == tk.DISABLED:
      return
    was_pressed = self._pressed
    self._pressed = False
    self._redraw()
    inside = (
        0 <= event.x < self.winfo_width()
        and 0 <= event.y < self.winfo_height()
    )
    if was_pressed and inside:
      self.invoke()

  def _on_key_press(self, _event):
    self.invoke()
    return "break"
