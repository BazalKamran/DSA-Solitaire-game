"""
ui.py - Studio-Grade Tkinter GUI for Klondike Solitaire (CSC200 Phase 4)
Dark mahogany wood & stitched leather aesthetic, warm spotlight lighting,
court/Ace medallions, hover/lift drag physics, smooth card flight animations,
floating score popups, bouncing victory cascade, career stats, and live DSA inspector.
"""

import json
import os
import random
import time
import tkinter as tk
from tkinter import messagebox

from game_logic import (
    FOUNDATION_IDS, SUIT_SYMBOLS, SUITS, STOCK_ID, TABLEAU_IDS, WASTE_ID,
    KlondikeGame, rank_label,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.path.join(BASE_DIR, "savegame.json")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")

# ---------------------------------------------------------
# Theme Palette (Dark Wood, Stitched Leather & Warm Gold)
# ---------------------------------------------------------
TABLE_DARK = "#160c08"
TABLE_PLANK = "#21130d"
TABLE_LIGHT = "#2a1911"
TABLE_SEAM = "#0f0704"
TABLE_GRAIN = "#2f1c13"
BEZEL_DARK = "#0d0705"
BEZEL_EDGE = "#3b2517"
BEZEL_STITCH = "#543927"
BRASS_GOLD = "#b98932"
BRASS_SHINE = "#efd081"

BAR_BG = "#120b08"
BAR_TOP_LINE = "#2d1c12"
BAR_BORDER = "#3f2718"
BAR_FG = "#efe0cf"
BAR_MUTED = "#9d836e"

ACCENT_GOLD = "#e2b046"
GOLD_GLOW = "#ffd45c"
HOVER_GOLD = "#b88933"
DROP_VALID = "#5ce08a"
STATUS_OK = "#7cdb93"
STATUS_WARN = "#f28b82"

BTN_BG = "#261811"
BTN_BORDER = "#533725"
BTN_HOVER = "#3a251a"
BTN_ACTIVE = "#4f3323"
BTN_FG = "#f4e8db"

CARD_FACE = "#fcfaf4"
CARD_BEVEL = "#e5dccb"
CARD_EDGE = "#2b1d15"
CARD_INNER = "#d6c8b0"
CARD_SHADOW = "#0a0503"
INK_RED = "#c81922"
INK_BLACK = "#181818"

BACK_BASE = "#171211"
BACK_BORDER = "#997438"
BACK_INNER = "#100c0b"
BACK_PATTERN = "#5a411e"

SLOT_FILL = "#130a07"
SLOT_LINE = "#4b301f"
SLOT_WATERMARK = "#714b31"
FONT_MAIN = "Segoe UI"

PIP_COORDS = {
    2: ((0.5, 0.25), (0.5, 0.75)),
    3: ((0.5, 0.23), (0.5, 0.50), (0.5, 0.77)),
    4: ((0.35, 0.25), (0.65, 0.25), (0.35, 0.75), (0.65, 0.75)),
    5: ((0.35, 0.25), (0.65, 0.25), (0.5, 0.50), (0.35, 0.75), (0.65, 0.75)),
    6: ((0.35, 0.23), (0.65, 0.23), (0.35, 0.50), (0.65, 0.50), (0.35, 0.77), (0.65, 0.77)),
    7: ((0.35, 0.23), (0.65, 0.23), (0.5, 0.365), (0.35, 0.50), (0.65, 0.50), (0.35, 0.77), (0.65, 0.77)),
    8: ((0.35, 0.23), (0.65, 0.23), (0.5, 0.365), (0.35, 0.50), (0.65, 0.50), (0.5, 0.635), (0.35, 0.77), (0.65, 0.77)),
    9: ((0.35, 0.21), (0.65, 0.21), (0.35, 0.40), (0.65, 0.40), (0.5, 0.50), (0.35, 0.60), (0.65, 0.60), (0.35, 0.79), (0.65, 0.79)),
    10: ((0.35, 0.21), (0.65, 0.21), (0.5, 0.305), (0.35, 0.40), (0.65, 0.40), (0.35, 0.60), (0.65, 0.60), (0.5, 0.695), (0.35, 0.79), (0.65, 0.79)),
}


def load_settings():
    defaults = {
        "draw_count": 1,
        "animations": True,
        "stats": {"played": 0, "won": 0, "best_score": 0, "best_time": None},
    }
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("draw_count") in (1, 3):
            defaults["draw_count"] = data["draw_count"]
        if isinstance(data.get("animations"), bool):
            defaults["animations"] = data["animations"]
        st = data.get("stats", {})
        if isinstance(st, dict):
            defaults["stats"]["played"] = max(0, int(st.get("played", 0)))
            defaults["stats"]["won"] = max(0, int(st.get("won", 0)))
            defaults["stats"]["best_score"] = max(0, int(st.get("best_score", 0)))
            bt = st.get("best_time")
            defaults["stats"]["best_time"] = int(bt) if isinstance(bt, (int, float)) and bt >= 0 else None
    except Exception:
        pass
    return defaults


def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f)
    except OSError:
        pass


def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def rounded_rect(c, x1, y1, x2, y2, r, **opts):
    r = min(r, abs(x2 - x1) * 0.25, abs(y2 - y1) * 0.25)
    pts = [
        x1 + r, y1, x2 - r, y1, x2, y1 + r, x2, y2 - r,
        x2 - r, y2, x1 + r, y2, x1, y2 - r, x1, y1 + r,
    ]
    return c.create_polygon(pts, **opts)


def draw_table_bg(c, w, h):
    """Draws cached luxury wood planks, warm spotlight glow, leather rail, brass rivets, and corner emblem."""
    plank_h = max(48, h // 8)
    for idx, y in enumerate(range(0, h + plank_h, plank_h)):
        shade = TABLE_PLANK if idx % 2 == 0 else TABLE_DARK
        c.create_rectangle(0, y, w, y + plank_h, fill=shade, outline="", tags=("bg",))
        c.create_line(0, y + plank_h // 2, w, y + plank_h // 2, fill=TABLE_GRAIN, width=1, tags=("bg",))
        c.create_line(0, y, w, y, fill=TABLE_SEAM, width=1, tags=("bg",))

    # Warm overhead desk spotlight glow
    c.create_oval(w * 0.14, h * 0.04, w * 0.86, h * 0.88, fill="", outline=TABLE_LIGHT, width=32, tags=("bg",))
    c.create_oval(w * 0.24, h * 0.12, w * 0.76, h * 0.76, fill="", outline=TABLE_GRAIN, width=18, tags=("bg",))

    # Stitched leather outer bezel
    b = 10
    c.create_rectangle(0, 0, w, b, fill=BEZEL_DARK, outline="", tags=("bg",))
    c.create_rectangle(0, h - b, w, h, fill=BEZEL_DARK, outline="", tags=("bg",))
    c.create_rectangle(0, 0, b, h, fill=BEZEL_DARK, outline="", tags=("bg",))
    c.create_rectangle(w - b, 0, w, h, fill=BEZEL_DARK, outline="", tags=("bg",))
    c.create_rectangle(b, b, w - b, h - b, fill="", outline=BEZEL_EDGE, width=2, tags=("bg",))
    c.create_rectangle(4, 4, w - 4, h - 4, fill="", outline=BEZEL_STITCH, dash=(6, 4), width=1, tags=("bg",))

    # Brass corner rivets
    for rx, ry in ((16, 16), (w - 16, 16), (16, h - 16), (w - 16, h - 16)):
        c.create_oval(rx - 6, ry - 6, rx + 6, ry + 6, fill=CARD_SHADOW, outline="", tags=("bg",))
        c.create_oval(rx - 5, ry - 5, rx + 5, ry + 5, fill=BRASS_GOLD, outline=BEZEL_DARK, width=1, tags=("bg",))
        c.create_oval(rx - 2, ry - 2, rx + 1, ry + 1, fill=BRASS_SHINE, outline="", tags=("bg",))

    # Subtle gold-trimmed tabletop medallion in bottom-right corner
    if w >= 880 and h >= 540:
        mx, my = w - 64, h - 56
        c.create_oval(mx - 34, my - 34, mx + 34, my + 34, fill=BAR_BG, outline=BACK_BORDER, width=2, tags=("bg",))
        c.create_oval(mx - 28, my - 28, mx + 28, my + 28, fill="", outline=BACK_PATTERN, dash=(3, 2), width=1, tags=("bg",))
        c.create_text(mx, my - 7, text="♠ ♥ ♦ ♣", fill=BACK_BORDER, font=(FONT_MAIN, 8, "bold"), tags=("bg",))
        c.create_text(mx, my + 8, text="KLONDIKE", fill=BAR_MUTED, font=(FONT_MAIN, 6, "bold"), tags=("bg",))


def draw_card(c, card, x, y, w, h, tags=(), shadow=True, lift=False):
    """Draws a crisp studio-style card with bevel, court frames, Ace medallion, or gold filigree back."""
    r = max(4, w * 0.08)
    if shadow:
        sx, sy = (5, 7) if lift else (2, 3)
        rounded_rect(c, x + sx, y + sy, x + w + sx, y + h + sy, r, fill=CARD_SHADOW, outline="", tags=tags)

    if not card.face_up:
        rounded_rect(c, x, y, x + w, y + h, r, fill=BACK_BASE, outline=BACK_BORDER, width=1, tags=tags)
        pad = max(3, int(w * 0.07))
        rounded_rect(c, x + pad, y + pad, x + w - pad, y + h - pad, r * 0.65,
                     fill=BACK_INNER, outline=BACK_BORDER, width=1, tags=tags)
        cx, cy = x + w / 2, y + h / 2
        c.create_polygon([cx, cy - h * 0.25, cx + w * 0.27, cy, cx, cy + h * 0.25, cx - w * 0.27, cy],
                         fill="", outline=BACK_PATTERN, width=1, tags=tags)
        c.create_text(cx, cy, text="♦", fill=BACK_BORDER, font=(FONT_MAIN, -int(w * 0.25)), tags=tags)
        return

    ink = INK_RED if card.color == "red" else INK_BLACK
    sym, txt = SUIT_SYMBOLS[card.suit], rank_label(card.rank)
    rounded_rect(c, x, y, x + w, y + h, r, fill=CARD_FACE, outline=CARD_EDGE, width=1, tags=tags)
    c.create_line(x + r, y + h - 1, x + w - r, y + h - 1, fill=CARD_BEVEL, width=1, tags=tags)

    f_corner = (FONT_MAIN, -max(9, int(w * 0.19)), "bold")
    f_mini = (FONT_MAIN, -max(8, int(w * 0.17)))
    c.create_text(x + w * 0.08, y + h * 0.02, text=txt, anchor="nw", fill=ink, font=f_corner, tags=tags)
    c.create_text(x + w * 0.08, y + h * 0.18, text=sym, anchor="nw", fill=ink, font=f_mini, tags=tags)
    c.create_text(x + w * 0.92, y + h * 0.97, text=txt, anchor="se", fill=ink, font=f_corner, tags=tags)
    c.create_text(x + w * 0.92, y + h * 0.78, text=sym, anchor="se", fill=ink, font=f_mini, tags=tags)

    if card.rank == 1:
        if card.suit == "S":
            c.create_oval(x + w * 0.26, y + h * 0.30, x + w * 0.74, y + h * 0.70,
                          fill="", outline=CARD_INNER, width=1, tags=tags)
        c.create_text(x + w / 2, y + h * 0.50, text=sym, fill=ink,
                      font=(FONT_MAIN, -int(w * 0.50), "bold"), tags=tags)
    elif card.rank >= 11:
        c.create_rectangle(x + w * 0.21, y + h * 0.17, x + w * 0.79, y + h * 0.83,
                           fill="", outline=CARD_INNER, width=1, tags=tags)
        c.create_rectangle(x + w * 0.25, y + h * 0.21, x + w * 0.75, y + h * 0.79,
                           fill="", outline=ACCENT_GOLD, width=1, tags=tags)
        crown = {11: "⚔", 12: "♛", 13: "♚"}[card.rank]
        c.create_text(x + w / 2, y + h * 0.38, text=crown, fill=ACCENT_GOLD,
                      font=(FONT_MAIN, -int(w * 0.24)), tags=tags)
        c.create_text(x + w / 2, y + h * 0.60, text=f"{txt}{sym}", fill=ink,
                      font=(FONT_MAIN, -int(w * 0.25), "bold"), tags=tags)
    else:
        pip_font = (FONT_MAIN, -max(8, int(w * 0.21)))
        for px, py in PIP_COORDS[card.rank]:
            c.create_text(x + w * px, y + h * py, text=sym, fill=ink, font=pip_font, tags=tags)


def make_btn(parent, text, cmd, width=None, big=False, accent=False):
    """Creates a tactile leather pill button with gold accent hover."""
    fg = ACCENT_GOLD if accent else BTN_FG
    btn = tk.Button(
        parent, text=text, command=cmd, relief="flat", bd=1,
        highlightbackground=BTN_BORDER, highlightthickness=1,
        bg=BTN_BG, fg=fg, activebackground=BTN_ACTIVE, activeforeground="white",
        cursor="hand2", font=(FONT_MAIN, 12 if big else 9, "bold"),
        padx=12 if big else 7, pady=4 if big else 2,
    )
    if width:
        btn.config(width=width)
    btn.bind("<Enter>", lambda e: btn.config(bg=BTN_HOVER) if str(btn["state"]) != "disabled" else None)
    btn.bind("<Leave>", lambda e: btn.config(bg=BTN_BG))
    return btn


# ---------------------------------------------------------
# SolitaireApp GUI Class
# ---------------------------------------------------------
class SolitaireApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Klondike Solitaire - Studio Wood Edition")
        self.root.configure(bg=TABLE_DARK)
        self.root.geometry("1140x720")
        self.root.minsize(860, 560)

        self.settings = load_settings()
        self.game = None
        self.screen, self.paused, self.won = "menu", False, False
        self.press = self.selection = None
        self.skip_release = self.animating = self._counted_game = self._new_best = False

        self.L, self.pile_rects, self.slot_rects, self.card_positions = {}, {}, {}, {}
        self._bg_size = self._hover_dest = self._hover_card = None
        self._resize_job = self._save_job = self._drag_job = self._cascade_job = self._flight_job = None
        self._drag_dx = self._drag_dy = 0
        self._last_drag_t = 0.0
        self._win_widgets, self._cascade_cards, self._float_jobs = [], [], []
        self._flight_state = None

        self._build_menu()
        self._build_game()
        self._bind_keys()
        self.root.protocol("WM_DELETE_WINDOW", self.exit_app)
        self.show_menu()
        self.root.after(1000, self._tick)

    def _bind_keys(self):
        bindings = [
            ("<Control-z>", self.undo), ("<Control-y>", self.redo), ("<h>", self.show_hint),
            ("<p>", self.toggle_pause), ("<d>", self.draw_from_stock), ("<F2>", self.new_game),
            ("<Control-i>", self.show_dsa_inspector),
            ("<Escape>", lambda: self.show_menu() if self.screen == "game" else None),
        ]
        for k, cmd in bindings:
            self.root.bind(k, lambda e, c=cmd: c())

    # ---------------------------------------------------------
    # Rich Main Menu
    # ---------------------------------------------------------
    def _build_menu(self):
        self.menu_frame = tk.Frame(self.root, bg=TABLE_DARK)
        self.menu_bg = tk.Canvas(self.menu_frame, bg=TABLE_DARK, highlightthickness=0)
        self.menu_bg.pack(fill="both", expand=True)
        self.menu_bg.bind("<Configure>", self._draw_menu_backdrop)

        box = tk.Frame(self.menu_frame, bg=BAR_BG, bd=2, highlightbackground=ACCENT_GOLD,
                       highlightthickness=1, padx=44, pady=28)
        box.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(box, text="♠   ♥   ♦   ♣", font=(FONT_MAIN, 14), fg=ACCENT_GOLD, bg=BAR_BG).pack()
        tk.Label(box, text="SOLITAIRE", font=(FONT_MAIN, 38, "bold"), fg=ACCENT_GOLD, bg=BAR_BG).pack()
        tk.Label(box, text="KLONDIKE  •  STUDIO WOOD EDITION",
                 font=(FONT_MAIN, 10, "bold"), fg=BAR_MUTED, bg=BAR_BG).pack(pady=(0, 18))

        self.menu_btns = {}
        items = [
            ("New Game", self.new_game, True),
            ("Resume Game", self.resume_game, False),
            ("How to Play", self.show_how_to_play, False),
            ("Settings", self.show_settings, False),
            ("Exit", self.exit_app, False),
        ]
        for txt, cmd, acc in items:
            b = make_btn(box, txt, cmd, width=19, big=True, accent=acc)
            b.pack(pady=4)
            self.menu_btns[txt] = b

        self.stats_lbl = tk.Label(box, text="", font=(FONT_MAIN, 9, "bold"), fg=GOLD_GLOW, bg=BAR_BG)
        self.stats_lbl.pack(pady=(14, 2))
        self.menu_note = tk.Label(box, text="", font=(FONT_MAIN, 9), fg=BAR_MUTED, bg=BAR_BG)
        self.menu_note.pack()

    def _draw_menu_backdrop(self, event):
        c = self.menu_bg
        w, h = max(event.width, 400), max(event.height, 400)
        c.delete("all")
        draw_table_bg(c, w, h)
        # Decorative fanned cards flanking the menu card
        cw, ch = 88, 125
        for side, angle_x in ((-1, w * 0.14), (1, w * 0.86 - cw)):
            for i in range(3):
                ox = angle_x + side * i * 18
                oy = h * 0.5 - ch * 0.5 + (i - 1) * 14
                rounded_rect(c, ox + 3, oy + 4, ox + cw + 3, oy + ch + 4, 8, fill=CARD_SHADOW, outline="")
                rounded_rect(c, ox, oy, ox + cw, oy + ch, 8, fill=BACK_BASE, outline=BACK_BORDER, width=1)
                rounded_rect(c, ox + 6, oy + 6, ox + cw - 6, oy + ch - 6, 5, fill=BACK_INNER, outline=BACK_PATTERN, width=1)

    def show_menu(self):
        self._stop_animations()
        if self.screen == "game":
            self.cancel_drag()
            self.autosave()
        self.screen = "menu"
        self.game_frame.pack_forget()
        self.menu_frame.pack(fill="both", expand=True)
        can_res = (self.game and not self.won) or os.path.exists(SAVE_FILE)
        self.menu_btns["Resume Game"].config(state="normal" if can_res else "disabled")
        st = self.settings["stats"]
        rate = int(round(100 * st["won"] / st["played"])) if st["played"] else 0
        best_t = format_time(st["best_time"]) if st["best_time"] is not None else "--:--"
        self.stats_lbl.config(
            text=f"Played: {st['played']}   •   Wins: {st['won']} ({rate}%)   •   Best: {st['best_score']} / {best_t}"
        )
        self.menu_note.config(
            text=f"Draw Mode: Draw {self.settings['draw_count']}  |  "
                 f"{'Saved game ready to resume.' if can_res else 'No active saved game.'}"
        )

    # ---------------------------------------------------------
    # Game HUD & Canvas
    # ---------------------------------------------------------
    def _build_game(self):
        self.game_frame = tk.Frame(self.root, bg=TABLE_DARK)

        top = tk.Frame(self.game_frame, bg=BAR_BG, height=46, highlightbackground=BAR_BORDER, highlightthickness=1)
        top.pack(side="top", fill="x")

        make_btn(top, "☰ MENU", self.show_menu).pack(side="left", padx=(10, 5), pady=7)
        self.top_btns = {}
        left_cmds = [
            ("New Game", self.new_game, False),
            ("Restart", self.restart_game, False),
            ("Undo", self.undo, False),
            ("Redo", self.redo, False),
            ("Hint", self.show_hint, False),
            ("Draw Mode", self.show_settings, False),
            ("Auto Complete", self.start_auto_complete, True),
            ("Pause", self.toggle_pause, False),
        ]
        for name, cmd, acc in left_cmds:
            label = f"DRAW {self.settings['draw_count']}" if name == "Draw Mode" else name.upper()
            b = make_btn(top, label, cmd, accent=acc)
            b.pack(side="left", padx=3, pady=7)
            self.top_btns[name] = b

        # Gold Score & Time Badges
        self.score_lbl = tk.Label(top, text="SCORE: 0", font=(FONT_MAIN, 11, "bold"),
                                  fg=GOLD_GLOW, bg=BTN_BG, bd=1, relief="flat",
                                  highlightbackground=BTN_BORDER, highlightthickness=1, padx=10, pady=2)
        self.score_lbl.pack(side="right", padx=(4, 12), pady=6)
        self.timer_lbl = tk.Label(top, text="TIME: 00:00", font=(FONT_MAIN, 11, "bold"),
                                  fg=ACCENT_GOLD, bg=BTN_BG, bd=1, relief="flat",
                                  highlightbackground=BTN_BORDER, highlightthickness=1, padx=10, pady=2)
        self.timer_lbl.pack(side="right", padx=4, pady=6)

        # Footer Status Bar
        bottom = tk.Frame(self.game_frame, bg=BAR_BG, height=30, highlightbackground=BAR_BORDER, highlightthickness=1)
        bottom.pack(side="bottom", fill="x")
        self.moves_lbl = tk.Label(bottom, text="Moves: 0", font=(FONT_MAIN, 9, "bold"), fg=BAR_FG, bg=BAR_BG)
        self.moves_lbl.pack(side="left", padx=12, pady=3)
        self.stock_lbl = tk.Label(bottom, text="Stock: 24  Waste: 0  Foundations: 0/52",
                                  font=(FONT_MAIN, 9), fg=BAR_MUTED, bg=BAR_BG)
        self.stock_lbl.pack(side="left", padx=8)
        make_btn(bottom, "DSA INSPECTOR", self.show_dsa_inspector).pack(side="right", padx=(4, 10), pady=3)
        self.status_lbl = tk.Label(bottom, text="Drag, click-to-move, or double/right-click to send to foundation.",
                                   font=(FONT_MAIN, 9), fg=BAR_FG, bg=BAR_BG, anchor="e")
        self.status_lbl.pack(side="right", fill="x", expand=True, padx=8)

        self.canvas = tk.Canvas(self.game_frame, bg=TABLE_DARK, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_motion)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Double-Button-1>", self.on_double_click)
        self.canvas.bind("<ButtonPress-3>", self.on_right_click)
        self.canvas.bind("<Motion>", self.on_hover)
        self.canvas.bind("<Leave>", lambda e: self._set_hover_card(None))
        self.canvas.bind("<Configure>", self._on_configure)

    def show_game(self):
        self.screen = "game"
        self.menu_frame.pack_forget()
        self.game_frame.pack(fill="both", expand=True)
        self.render()
        self.update_labels()

    def _record_game_started(self):
        if not self._counted_game:
            self._counted_game = True
            self.settings["stats"]["played"] += 1
            save_settings(self.settings)

    def _record_game_won(self):
        st = self.settings["stats"]
        if not self._counted_game:
            st["played"] += 1
            self._counted_game = True
        st["won"] += 1
        new_best = self.game.score > st["best_score"]
        st["best_score"] = max(st["best_score"], self.game.score)
        t = int(self.game.elapsed_seconds)
        if st["best_time"] is None or t < st["best_time"]:
            st["best_time"] = t
        save_settings(self.settings)
        return new_best

    def new_game(self):
        if self.game and not self.won and self.game.moves > 0:
            if not messagebox.askyesno("New Game", "Start new game? Current progress will be lost."):
                return
        self._stop_animations()
        self.game = KlondikeGame(draw_count=self.settings["draw_count"])
        self.won = self.paused = self._counted_game = self._new_best = False
        self.selection = self.press = self._hover_card = None
        self.top_btns["Pause"].config(text="PAUSE")
        self.show_game()
        self.autosave()
        self.set_status("New game dealt. Good luck!", STATUS_OK)

    def restart_game(self):
        if not self.game:
            return
        if messagebox.askyesno("Restart", "Restart this deal from the beginning?"):
            self._stop_animations()
            self.game.restart()
            self.won = self.paused = self._new_best = False
            self.selection = self.press = self._hover_card = None
            self.top_btns["Pause"].config(text="PAUSE")
            self.render()
            self.update_labels()
            self.autosave()
            self.set_status("Restarted current deal.", STATUS_OK)

    def resume_game(self):
        if self.game and not self.won:
            self.paused = False
            self.show_game()
            return
        try:
            self.game = KlondikeGame.load_from_file(SAVE_FILE)
            self.won = self.paused = self._new_best = False
            self._counted_game = self.game.moves > 0
            self.show_game()
            self.set_status("Saved game loaded.", STATUS_OK)
        except Exception as e:
            messagebox.showerror("Resume Game", f"Could not load save game: {e}")
            self.show_menu()

    def autosave(self):
        if self._save_job is not None:
            self.root.after_cancel(self._save_job)
            self._save_job = None
        if self.game and not self.won:
            try:
                self.game.save_to_file(SAVE_FILE)
            except OSError:
                pass

    def schedule_autosave(self):
        if self._save_job is not None:
            self.root.after_cancel(self._save_job)
        self._save_job = self.root.after(600, self.autosave)

    def _on_configure(self, event):
        size = (event.width, event.height)
        if size == self._bg_size:
            return
        if self._resize_job is not None:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(20, self._do_resize)

    def _do_resize(self):
        self._resize_job = None
        if self.screen == "game":
            self.render()

    def exit_app(self):
        self._stop_animations()
        self.autosave()
        self.root.destroy()

    def _tick(self):
        if self.screen == "game" and self.game and not self.paused and not self.won:
            self.game.elapsed_seconds += 1
            self.timer_lbl.config(text=f"TIME: {format_time(self.game.elapsed_seconds)}")
        self.root.after(1000, self._tick)

    def toggle_pause(self):
        if self.screen != "game" or not self.game or self.won or self.animating:
            return
        self.cancel_drag()
        self.paused = not self.paused
        self.top_btns["Pause"].config(text="RESUME" if self.paused else "PAUSE")
        self.render()

    def set_status(self, text, color=BAR_FG):
        self.status_lbl.config(text=text, fg=color)

    def can_auto_complete(self):
        if not self.game or self.won or self.paused or self.animating:
            return False
        g = self.game
        return (g.stock.is_empty() and g.waste.size() <= 1 and
                all(c.face_up for t in g.tableau for c in t.to_list()))

    def update_labels(self):
        if not self.game:
            return
        g = self.game
        found_total = sum(f.size() for f in g.foundations)
        self.timer_lbl.config(text=f"TIME: {format_time(g.elapsed_seconds)}")
        self.score_lbl.config(text=f"SCORE: {g.score}")
        self.moves_lbl.config(text=f"Moves: {g.moves}")
        self.stock_lbl.config(text=f"Stock: {g.stock.size()}  Waste: {g.waste.size()}  Foundations: {found_total}/52")
        self.top_btns["Draw Mode"].config(text=f"DRAW {g.draw_count}")
        self.top_btns["Undo"].config(state="normal" if g.can_undo() and not self.animating else "disabled")
        self.top_btns["Redo"].config(state="normal" if g.can_redo() and not self.animating else "disabled")
        auto_ok = self.can_auto_complete()
        self.top_btns["Auto Complete"].config(
            state="normal" if auto_ok else "disabled",
            fg=GOLD_GLOW if auto_ok else BAR_MUTED,
        )

    # ---------------------------------------------------------
    # Layout & Rendering
    # ---------------------------------------------------------
    def compute_layout(self):
        W, H = max(self.canvas.winfo_width(), 300), max(self.canvas.winfo_height(), 300)
        margin = max(24, H * 0.036)
        card_w = max(44, min((W - 2 * margin) / 8.8, (H - 2 * margin) / 5.7, 114))
        card_h = card_w * 1.42
        gap = card_w * 0.22
        cols = [(W - (7 * card_w + 6 * gap)) / 2 + i * (card_w + gap) for i in range(7)]
        self.L = {
            "W": W, "H": H, "w": card_w, "h": card_h, "margin": margin,
            "cols": cols, "top_y": margin, "tab_y": margin + card_h * 1.24,
            "fan_down": card_h * 0.12, "fan_up": card_h * 0.24, "waste_fan": card_w * 0.28,
        }

    def pile_origin(self, pid):
        L = self.L
        if pid == STOCK_ID:
            return L["cols"][0], L["top_y"]
        if pid == WASTE_ID:
            return L["cols"][1], L["top_y"]
        if pid in FOUNDATION_IDS:
            return L["cols"][3 + FOUNDATION_IDS.index(pid)], L["top_y"]
        return L["cols"][TABLEAU_IDS.index(pid)], L["tab_y"]

    def render(self, skip_ids=()):
        c = self.canvas
        for w_btn in self._win_widgets:
            w_btn.destroy()
        self._win_widgets.clear()
        if not self.game:
            c.delete("all")
            self._bg_size = None
            return

        self.compute_layout()
        L, g = self.L, self.game
        w, h = L["w"], L["h"]
        size = (L["W"], L["H"])

        if self._bg_size != size:
            c.delete("all")
            self._bg_size = size
            self.slot_rects = {}
            draw_table_bg(c, L["W"], L["H"])
            slots = [(STOCK_ID, ""), (WASTE_ID, "")]
            slots += [(fid, f"A\n{SUIT_SYMBOLS[SUITS[i]]}") for i, fid in enumerate(FOUNDATION_IDS)]
            slots += [(tid, "K") for tid in TABLEAU_IDS]
            for pid, label in slots:
                x, y = self.pile_origin(pid)
                r = w * 0.08
                rounded_rect(c, x, y, x + w, y + h, r, fill=SLOT_FILL, outline=SLOT_LINE, width=2, tags=("bg",))
                rounded_rect(c, x + 3, y + 3, x + w - 3, y + h - 3, r * 0.7, fill="", outline=TABLE_SEAM, width=1, tags=("bg",))
                if label:
                    f_sz = -int(w * (0.24 if "\n" in label else 0.34))
                    c.create_text(x + w / 2, y + h / 2, text=label, fill=SLOT_WATERMARK,
                                  justify="center", font=(FONT_MAIN, f_sz, "bold"), tags=("bg",))
                self.slot_rects[pid] = (x, y, x + w, y + h)
        else:
            c.delete("fg")

        self.pile_rects, self.card_positions = {}, {}

        def place(card, x, y, shadow=None):
            self.card_positions[card.card_id] = (x, y)
            if card.card_id in skip_ids:
                return
            draw_card(c, card, x, y, w, h, tags=("fg", "card", f"card_{card.card_id}"),
                      shadow=card.face_up if shadow is None else shadow)

        # Stock Pile (with 3D deck thickness)
        x, y = self.pile_origin(STOCK_ID)
        if not g.stock.is_empty():
            r = max(4, w * 0.08)
            depth = min(2, max(0, (g.stock.size() - 1) // 6))
            for d in range(depth, 0, -1):
                rounded_rect(c, x - d * 2, y + d * 2, x + w - d * 2, y + h + d * 2, r,
                             fill=BACK_INNER, outline=BACK_BORDER, width=1, tags=("fg",))
            draw_card(c, g.stock.front(), x, y, w, h, tags=("fg", "stockcard"), shadow=True)
        elif not g.waste.is_empty():
            c.create_text(x + w / 2, y + h / 2, text="↻", fill=ACCENT_GOLD,
                          font=(FONT_MAIN, -int(w * 0.36), "bold"), tags=("fg",))
        self.pile_rects[STOCK_ID] = (x, y, x + w, y + h)

        # Waste Pile
        x, y = self.pile_origin(WASTE_ID)
        waste = g.pile_cards(WASTE_ID)
        visible = waste[-3:] if g.draw_count == 3 else waste[-1:]
        for i, card in enumerate(visible):
            place(card, x + i * (L["waste_fan"] if g.draw_count == 3 else 0), y)
        self.pile_rects[WASTE_ID] = (x, y, x + w + 2 * L["waste_fan"], y + h)

        # Foundations
        for fid in FOUNDATION_IDS:
            x, y = self.pile_origin(fid)
            cards = g.pile_cards(fid)
            if cards:
                idx = -2 if (cards[-1].card_id in skip_ids and len(cards) > 1) else -1
                if cards[idx].card_id not in skip_ids:
                    place(cards[idx], x, y)
                else:
                    self.card_positions[cards[-1].card_id] = (x, y)
            self.pile_rects[fid] = (x, y, x + w, y + h)

        # Tableau Columns
        for tid in TABLEAU_IDS:
            x, y = self.pile_origin(tid)
            cards = g.pile_cards(tid)
            cur_y = y
            for card in cards:
                place(card, x, cur_y)
                cur_y += L["fan_up"] if card.face_up else L["fan_down"]
            self.pile_rects[tid] = (x, y, x + w, max(cur_y, y + h))

        self._draw_selection()

        if self.paused:
            c.create_rectangle(0, 0, L["W"], L["H"], fill=TABLE_DARK, outline="", stipple="gray50", tags=("fg",))
            cx, cy = L["W"] / 2, L["H"] / 2
            rounded_rect(c, cx - 150, cy - 64, cx + 150, cy + 64, 14, fill=BAR_BG, outline=ACCENT_GOLD, width=2, tags=("fg",))
            c.create_text(cx, cy - 10, text="PAUSED", fill=ACCENT_GOLD, font=(FONT_MAIN, 26, "bold"), tags=("fg",))
            c.create_text(cx, cy + 26, text="Press P or Resume to continue", fill=BAR_MUTED, font=(FONT_MAIN, 10), tags=("fg",))
        elif self.won:
            self._draw_win_box()

    def _draw_selection(self):
        self.canvas.delete("select")
        if not self.selection or not self.game:
            return
        w, h = self.L["w"], self.L["h"]
        cards, _ = self.game.get_movable_cards(*self.selection)
        if cards and cards[0].card_id in self.card_positions:
            px, py = self.card_positions[cards[0].card_id]
            rounded_rect(self.canvas, px - 2, py - 2, px + w + 2, py + h + 2, w * 0.1,
                         fill="", outline=GOLD_GLOW, width=3, tags=("fg", "select"))

    def _set_hover_card(self, card_id):
        if card_id == self._hover_card:
            return
        self._hover_card = card_id
        self.canvas.delete("hover")
        self.canvas.config(cursor="hand2" if card_id else "")
        if card_id and card_id in self.card_positions:
            px, py = self.card_positions[card_id]
            w, h = self.L["w"], self.L["h"]
            rounded_rect(self.canvas, px - 1, py - 1, px + w + 1, py + h + 1, w * 0.09,
                         fill="", outline=HOVER_GOLD, width=2, tags=("fg", "hover"))

    def on_hover(self, event):
        if self.paused or not self.game or self.won or self.animating or (self.press and self.press["dragging"]):
            self._set_hover_card(None)
            return
        pile, idx = self.hit_test(event.x, event.y)
        if pile == STOCK_ID and (not self.game.stock.is_empty() or not self.game.waste.is_empty()):
            self.canvas.config(cursor="hand2")
            self._hover_card = None
            self.canvas.delete("hover")
            return
        if pile and idx is not None:
            cards, _ = self.game.get_movable_cards(pile, idx)
            if cards:
                self._set_hover_card(cards[0].card_id)
                return
        self._set_hover_card(None)

    # ---------------------------------------------------------
    # Animations: Card Flight, Floating Score, Victory Cascade
    # ---------------------------------------------------------
    def _animate_flight(self, card, start_xy, dest_pid, on_done):
        if not self.settings.get("animations", True) or not start_xy:
            on_done()
            return
        self._finish_flight()
        end_xy = self.pile_origin(dest_pid)
        w, h = self.L["w"], self.L["h"]
        self.render(skip_ids={card.card_id})
        draw_card(self.canvas, card, start_xy[0], start_xy[1], w, h, tags=("fg", "flight"), shadow=True, lift=True)
        self._flight_state = {
            "sx": start_xy[0], "sy": start_xy[1],
            "dx": end_xy[0] - start_xy[0], "dy": end_xy[1] - start_xy[1],
            "step": 0, "steps": 7, "on_done": on_done,
        }
        self._step_flight()

    def _step_flight(self):
        st = self._flight_state
        if not st:
            return
        st["step"] += 1
        t = st["step"] / st["steps"]
        ease = 1 - (1 - t) * (1 - t)
        box = self.canvas.bbox("flight")
        if box:
            tx = st["sx"] + st["dx"] * ease
            ty = st["sy"] + st["dy"] * ease
            # Move relative to current card top-left (offset by shadow if needed -> track via cur_x/y)
            cx = st.get("cur_x", st["sx"])
            cy = st.get("cur_y", st["sy"])
            self.canvas.move("flight", tx - cx, ty - cy)
            st["cur_x"], st["cur_y"] = tx, ty
        if st["step"] < st["steps"]:
            self._flight_job = self.root.after(14, self._step_flight)
        else:
            self._finish_flight()

    def _finish_flight(self):
        if self._flight_job is not None:
            self.root.after_cancel(self._flight_job)
            self._flight_job = None
        if self._flight_state:
            cb = self._flight_state["on_done"]
            self._flight_state = None
            self.canvas.delete("flight")
            cb()

    def _spawn_float_text(self, pid, text, color=GOLD_GLOW):
        if not pid or pid not in self.pile_rects:
            return
        x, y = self.pile_origin(pid)
        cx = x + self.L["w"] / 2
        cy = y + self.L["h"] * 0.25
        tag = f"flt_{time.perf_counter_ns()}"
        self.canvas.create_text(cx + 1, cy + 1, text=text, fill=CARD_SHADOW,
                                font=(FONT_MAIN, 14, "bold"), tags=("fg", tag))
        self.canvas.create_text(cx, cy, text=text, fill=color,
                                font=(FONT_MAIN, 14, "bold"), tags=("fg", tag))
        self._step_float_text(tag, 0)

    def _step_float_text(self, tag, frame):
        if frame >= 15 or self.screen != "game":
            self.canvas.delete(tag)
            return
        self.canvas.move(tag, 0, -2.2)
        job = self.root.after(28, lambda: self._step_float_text(tag, frame + 1))
        self._float_jobs.append(job)

    def _draw_win_box(self):
        self._start_cascade()
        cx, cy = self.L["W"] / 2, self.L["H"] / 2
        rounded_rect(self.canvas, cx - 220, cy - 125, cx + 220, cy + 125, 16,
                     fill=BAR_BG, outline=ACCENT_GOLD, width=2, tags=("fg", "winbox"))
        rounded_rect(self.canvas, cx - 212, cy - 117, cx + 212, cy + 117, 12,
                     fill="", outline=BEZEL_STITCH, width=1, tags=("fg", "winbox"))
        self.canvas.create_text(cx, cy - 78, text="VICTORY!", fill=GOLD_GLOW, font=(FONT_MAIN, 28, "bold"), tags=("fg", "winbox"))
        self.canvas.create_text(
            cx, cy - 36,
            text=f"Score: {self.game.score}   •   Moves: {self.game.moves}   •   Time: {format_time(self.game.elapsed_seconds)}",
            fill=BAR_FG, font=(FONT_MAIN, 11, "bold"), tags=("fg", "winbox"),
        )
        rating = "Grandmaster" if self.game.moves <= 120 else ("Card Shark" if self.game.moves <= 170 else "Victorious")
        badge = f"Rank: {rating}" + ("   ★ NEW BEST SCORE!" if self._new_best else "")
        self.canvas.create_text(cx, cy - 4, text=badge, fill=STATUS_OK, font=(FONT_MAIN, 10, "bold"), tags=("fg", "winbox"))
        b1 = make_btn(self.canvas, "Play Again", self.new_game, width=12, accent=True)
        b2 = make_btn(self.canvas, "Main Menu", self.show_menu, width=12)
        b1.place(x=cx - 114, y=cy + 42)
        b2.place(x=cx + 12, y=cy + 42)
        self._win_widgets.extend([b1, b2])

    def _start_cascade(self):
        self._stop_cascade()
        rng = random.Random()
        self._cascade_cards = []
        for fid in FOUNDATION_IDS:
            fx, fy = self.pile_origin(fid)
            cards = self.game.pile_cards(fid)
            if cards:
                self._cascade_cards.append({
                    "card": cards[-1], "x": fx, "y": fy,
                    "vx": rng.choice((-1, 1)) * rng.uniform(2.5, 5.2),
                    "vy": rng.uniform(-6.0, -1.5),
                })
        self._tick_cascade()

    def _tick_cascade(self):
        if not self.won or self.screen != "game":
            self._stop_cascade()
            return
        self.canvas.delete("cascade")
        W, H = self.L["W"], self.L["H"]
        w, h = self.L["w"] * 0.72, self.L["h"] * 0.72
        floor = H - h - 12
        for item in self._cascade_cards:
            item["vy"] += 0.55
            item["x"] += item["vx"]
            item["y"] += item["vy"]
            if item["y"] >= floor:
                item["y"] = floor
                item["vy"] = -abs(item["vy"]) * 0.80
                if abs(item["vy"]) < 2.2:
                    item["vy"] = -7.5
            if item["x"] < -w or item["x"] > W:
                item["vx"] = -item["vx"]
            draw_card(self.canvas, item["card"], item["x"], item["y"], w, h, tags=("fg", "cascade"), shadow=False)
        self.canvas.tag_lower("cascade", "winbox")
        self._cascade_job = self.root.after(28, self._tick_cascade)

    def _stop_cascade(self):
        if self._cascade_job is not None:
            self.root.after_cancel(self._cascade_job)
            self._cascade_job = None
        self._cascade_cards.clear()

    def _stop_animations(self):
        self.animating = False
        self._finish_flight()
        self._stop_cascade()
        for job in self._float_jobs:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
        self._float_jobs.clear()

    def start_auto_complete(self):
        if not self.can_auto_complete():
            return
        self.cancel_drag(redraw=False)
        self.animating = True
        self.update_labels()
        self.set_status("Auto-completing foundations...", ACCENT_GOLD)
        self._step_auto_complete()

    def _step_auto_complete(self):
        if not self.animating or not self.game or self.won or self.paused:
            self.animating = False
            self.update_labels()
            return
        g = self.game
        candidates = []
        if not g.waste.is_empty():
            c = g.waste.peek()
            if g.can_place_on_foundation(c, g.foundation_index_for(c)):
                candidates.append((c.rank, WASTE_ID, g.waste.size() - 1, c))
        for col, pile in enumerate(g.tableau):
            c = pile.peek()
            if c and c.face_up and g.can_place_on_foundation(c, g.foundation_index_for(c)):
                candidates.append((c.rank, TABLEAU_IDS[col], pile.size() - 1, c))

        if not candidates:
            self.animating = False
            self.update_labels()
            return
        _, src, idx, card = min(candidates, key=lambda item: item[0])
        start_xy = self.card_positions.get(card.card_id)
        dest = g.foundation_id_for(card)
        prev_score = g.score
        ok, msg = g.auto_move_to_foundation(src, idx)
        if not ok:
            self.animating = False
            self.update_labels()
            return
        self._record_game_started()

        def after_step():
            if not self.animating:
                return
            self.render()
            self.update_labels()
            if g.score > prev_score:
                self._spawn_float_text(dest, f"+{g.score - prev_score}")
            if g.is_won():
                self.animating = False
                self.after_action("All 52 cards placed! You win!", prev_score=g.score)
            else:
                self.root.after(20, self._step_auto_complete)

        self._animate_flight(card, start_xy, dest, after_step)

    # ---------------------------------------------------------
    # Mouse & Drag-and-Drop
    # ---------------------------------------------------------
    def hit_test(self, x, y):
        for item in reversed(self.canvas.find_overlapping(x, y, x, y)):
            for tag in self.canvas.gettags(item):
                if tag.startswith("card_"):
                    return self.game.locate(tag[5:])
        for pid, (x1, y1, x2, y2) in self.pile_rects.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return pid, None
        return None, None

    def _is_legal_drop(self, src, idx, dest):
        cards, _ = self.game.get_movable_cards(src, idx)
        if not cards:
            return False
        if dest in FOUNDATION_IDS:
            return len(cards) == 1 and self.game.can_place_on_foundation(cards[0], self.game.foundation_index_for(cards[0]))
        if dest in TABLEAU_IDS:
            return self.game.can_place_on_tableau(cards[0], TABLEAU_IDS.index(dest))
        return False

    def _update_drop_highlight(self, dest, valid):
        if dest == self._hover_dest:
            return
        self._hover_dest = dest
        self.canvas.delete("drop_hi")
        if dest and valid and dest in self.pile_rects:
            x1, y1, x2, y2 = self.pile_rects[dest]
            rounded_rect(self.canvas, x1 - 3, y1 - 3, x2 + 3, y2 + 3, 10,
                         fill="", outline=DROP_VALID, width=2, dash=(6, 3), tags=("fg", "drop_hi"))
            self.canvas.tag_lower("drop_hi", "drag")

    def _flush_drag(self):
        if self._drag_job is not None:
            self.root.after_cancel(self._drag_job)
            self._drag_job = None
        if self._drag_dx or self._drag_dy:
            self.canvas.move("drag", self._drag_dx, self._drag_dy)
            self._drag_dx = self._drag_dy = 0
            self._last_drag_t = time.perf_counter()
            if self.press and self.press["dragging"]:
                box = self.canvas.bbox("drag")
                dest = self._find_drop(box, self.press["pile"]) if box else None
                valid = self._is_legal_drop(self.press["pile"], self.press["idx"], dest) if dest else False
                self._update_drop_highlight(dest if valid else None, valid)

    def on_press(self, event):
        if self.paused or not self.game or self.won or self.animating:
            return
        self._finish_flight()
        pile, idx = self.hit_test(event.x, event.y)
        if pile == STOCK_ID:
            self.draw_from_stock()
            return
        self.press = {"x": event.x, "y": event.y, "last_x": event.x, "last_y": event.y,
                      "pile": pile, "idx": idx, "dragging": False}

    def on_motion(self, event):
        p = self.press
        if not p or p["idx"] is None or self.paused or self.animating:
            return
        if not p["dragging"]:
            if abs(event.x - p["x"]) + abs(event.y - p["y"]) < 6:
                return
            cards, err = self.game.get_movable_cards(p["pile"], p["idx"])
            if not cards:
                self.set_status(err, STATUS_WARN)
                self.press = None
                return
            self.selection = None
            self.canvas.delete("select")
            self._set_hover_card(None)
            self.canvas.dtag("drag", "drag")
            for card in cards:
                self.canvas.addtag_withtag("drag", f"card_{card.card_id}")
            self.canvas.tag_raise("drag")
            # Visual lift off table on drag start
            self.canvas.move("drag", -2, -4)
            p["dragging"] = True
            self._drag_dx = self._drag_dy = 0
            self._hover_dest = None
            self._last_drag_t = time.perf_counter()

        self._drag_dx += event.x - p["last_x"]
        self._drag_dy += event.y - p["last_y"]
        p["last_x"], p["last_y"] = event.x, event.y
        if time.perf_counter() - self._last_drag_t >= 0.012:
            self._flush_drag()
        elif self._drag_job is None:
            self._drag_job = self.root.after(12, self._flush_drag)

    def on_release(self, event):
        if self.skip_release:
            self.skip_release = False
            self.press = None
            return
        p, self.press = self.press, None
        if not p or self.paused or self.animating:
            return
        if p["dragging"]:
            self._flush_drag()
            self._hover_dest = None
            self.canvas.delete("drop_hi")
            box = self.canvas.bbox("drag")
            dest = self._find_drop(box, p["pile"]) if box else None
            if dest:
                self.attempt_move(p["pile"], p["idx"], dest)
            else:
                self.render()
        else:
            self.handle_click(p["pile"], p["idx"])

    def _quick_to_foundation(self, pile, idx):
        cards, _ = self.game.get_movable_cards(pile, idx)
        card = cards[0] if cards and len(cards) == 1 else None
        start_xy = self.card_positions.get(card.card_id) if card else None
        prev_score = self.game.score
        ok, msg = self.game.auto_move_to_foundation(pile, idx)
        if not ok:
            self.set_status(msg, STATUS_WARN)
            return
        self._record_game_started()
        dest = self.game.foundation_id_for(card) if card else None
        if card and dest and start_xy:
            self._animate_flight(card, start_xy, dest, lambda: self.after_action(msg, dest, prev_score))
        else:
            self.after_action(msg, dest, prev_score)

    def on_double_click(self, event):
        if self.paused or not self.game or self.won or self.animating:
            return
        self.skip_release = True
        self.press = None
        pile, idx = self.hit_test(event.x, event.y)
        if pile == STOCK_ID:
            self.draw_from_stock()
            return
        if pile and idx is not None:
            self._quick_to_foundation(pile, idx)

    def on_right_click(self, event):
        if self.paused or not self.game or self.won or self.animating:
            return
        self._finish_flight()
        pile, idx = self.hit_test(event.x, event.y)
        if pile and idx is not None:
            self._quick_to_foundation(pile, idx)

    def handle_click(self, pile, idx):
        if self.selection:
            src, s_idx = self.selection
            self.selection = None
            if pile and pile != src and (pile in TABLEAU_IDS or pile in FOUNDATION_IDS):
                if self.attempt_move(src, s_idx, pile):
                    return
            self._draw_selection()
            return
        if pile and idx is not None:
            cards, _ = self.game.get_movable_cards(pile, idx)
            if cards:
                self.selection = (pile, idx)
                self._draw_selection()
                self.set_status(f"Selected {cards[0].label}. Click destination.")

    def _find_drop(self, box, src):
        bx1, by1, bx2, by2 = box
        best_pid, best_area = None, 0
        for pid in TABLEAU_IDS + FOUNDATION_IDS:
            if pid == src:
                continue
            px1, py1, px2, py2 = self.pile_rects[pid]
            ix = min(bx2, px2) - max(bx1, px1)
            iy = min(by2, py2) - max(by1, py1)
            if ix > 0 and iy > 0 and ix * iy > best_area:
                best_area = ix * iy
                best_pid = pid
        return best_pid

    def attempt_move(self, src, idx, dest):
        if dest in FOUNDATION_IDS:
            cards, _ = self.game.get_movable_cards(src, idx)
            if cards and len(cards) == 1:
                dest = self.game.foundation_id_for(cards[0])
        prev_score = self.game.score
        ok, msg = self.game.try_move(src, idx, dest)
        if ok:
            self._record_game_started()
            self.after_action(msg, dest, prev_score)
            return True
        self.set_status(msg, STATUS_WARN)
        self.render()
        return False

    def draw_from_stock(self):
        if not self.game or self.paused or self.animating:
            return
        self._finish_flight()
        self.selection = None
        prev_score = self.game.score
        ok, msg = self.game.draw_from_stock()
        if ok:
            self._record_game_started()
            self.after_action(msg, WASTE_ID, prev_score)
        else:
            self.set_status(msg, STATUS_WARN)

    def undo(self):
        if self.game and not self.paused and not self.animating:
            self._finish_flight()
            self.cancel_drag(redraw=False)
            ok, msg = self.game.undo()
            self.after_action(msg) if ok else (self.render(), self.set_status(msg, STATUS_WARN))

    def redo(self):
        if self.game and not self.paused and not self.animating:
            self._finish_flight()
            self.cancel_drag(redraw=False)
            ok, msg = self.game.redo()
            self.after_action(msg) if ok else (self.render(), self.set_status(msg, STATUS_WARN))

    def after_action(self, msg, dest_pid=None, prev_score=None):
        self.selection = None
        self.render()
        self.update_labels()
        self.set_status(msg, STATUS_OK)
        if dest_pid and prev_score is not None and self.game.score != prev_score:
            diff = self.game.score - prev_score
            self._spawn_float_text(dest_pid, f"+{diff}" if diff > 0 else str(diff),
                                   GOLD_GLOW if diff > 0 else STATUS_WARN)
        if self.game.is_won():
            self.won = True
            self._new_best = self._record_game_won()
            try:
                os.remove(SAVE_FILE)
            except OSError:
                pass
            self.render()
        else:
            self.schedule_autosave()

    def cancel_drag(self, redraw=True):
        if self._drag_job is not None:
            self.root.after_cancel(self._drag_job)
            self._drag_job = None
        self._drag_dx = self._drag_dy = 0
        self._hover_dest = self._hover_card = None
        self.press = self.selection = None
        if redraw:
            self.render()

    def show_hint(self):
        if not self.game or self.paused or self.won or self.animating:
            return
        hint = self.game.find_hint()
        if not hint:
            self.set_status("No moves found. Draw card or try undo.", STATUS_WARN)
            return
        self.canvas.delete("hint")
        self.set_status(hint["text"], ACCENT_GOLD)
        for key, col in (("src", GOLD_GLOW), ("dest", DROP_VALID)):
            pid = hint.get(key)
            if pid and pid in self.pile_rects:
                x1, y1, x2, y2 = self.pile_rects[pid]
                rounded_rect(self.canvas, x1 - 3, y1 - 3, x2 + 3, y2 + 3, 10,
                             fill="", outline=col, width=3, tags=("fg", "hint"))
        self.root.after(2000, lambda: self.canvas.delete("hint"))

    # ---------------------------------------------------------
    # Dialogs: DSA Inspector, How to Play, Settings
    # ---------------------------------------------------------
    def show_dsa_inspector(self):
        """Live inspection modal showing Queue, Stack, Doubly LinkedList, and Dict states."""
        if not self.game:
            messagebox.showinfo("DSA Inspector", "Start a game first to inspect live data structures.")
            return
        g = self.game
        win = tk.Toplevel(self.root)
        win.title("Live DSA Inspector (CSC200)")
        win.geometry("560x450")
        win.configure(bg=BAR_BG)
        txt = tk.Text(win, bg=BAR_BG, fg=BAR_FG, font=("Consolas", 10), relief="flat", padx=16, pady=12)
        txt.tag_configure("hdr", font=(FONT_MAIN, 12, "bold"), foreground=ACCENT_GOLD)
        txt.tag_configure("sub", font=("Consolas", 10, "bold"), foreground=GOLD_GLOW)

        txt.insert("end", "LIVE DATA STRUCTURES STATE\n\n", "hdr")
        front = g.stock.front().label if g.stock.front() else "Empty"
        waste_top = g.waste.peek().label if g.waste.peek() else "Empty"
        txt.insert("end", f"1. Queue (Stockpile, FIFO)      size={g.stock.size():2d}  front={front}\n", "sub")
        txt.insert("end", f"2. Stack (Waste Pile, LIFO)     size={g.waste.size():2d}  top={waste_top}\n\n", "sub")

        txt.insert("end", "3. Stack[4] (Foundations, LIFO)\n", "sub")
        for i, f in enumerate(g.foundations):
            top = f.peek().label if f.peek() else "Empty"
            txt.insert("end", f"   {SUIT_SYMBOLS[SUITS[i]]} Foundation: size={f.size():2d}  top={top}\n")

        txt.insert("end", "\n4. Doubly LinkedList[7] (Tableau Columns)\n", "sub")
        for i, t in enumerate(g.tableau):
            cards = " ".join(c.label if c.face_up else "[]" for c in t.to_list()) or "(empty)"
            txt.insert("end", f"   Col {i + 1} (len={t.size():2d}): {cards}\n")

        txt.insert("end", "\n5. Undo / Redo Stacks & O(1) Lookup Dictionaries\n", "sub")
        txt.insert("end", f"   undo_stack={g.undo_stack.size()}  redo_stack={g.redo_stack.size()}  "
                          f"card_location={len(g.card_location)} entries\n")
        txt.config(state="disabled")
        txt.pack(fill="both", expand=True)
        make_btn(win, "Close", win.destroy, width=10, accent=True).pack(pady=8)

    def show_how_to_play(self):
        win = tk.Toplevel(self.root)
        win.title("How to Play")
        win.geometry("520x420")
        win.configure(bg=BAR_BG)
        txt = tk.Text(win, bg=BAR_BG, fg=BAR_FG, font=(FONT_MAIN, 10), relief="flat", padx=16, pady=12)
        txt.insert("end", "KLONDIKE SOLITAIRE RULES\n\n", "title")
        txt.insert("end",
            "• Goal: Move all 52 cards to Foundations (Ace to King by suit).\n\n"
            "• Tableau: Build DOWN in ALTERNATING colors (e.g. Black 8 on Red 9).\n"
            "  Only a King can fill an empty column.\n\n"
            "• Stock & Waste: Draw cards to waste. When empty, click to recycle.\n\n"
            "• Controls:\n"
            "  - Drag & drop (valid drop targets glow green)\n"
            "  - Click a card, then click destination\n"
            "  - Double-click or Right-click: glide card to foundation\n"
            "  - Shortcuts: Undo (Ctrl+Z), Redo (Ctrl+Y), Hint (H), Draw (D),\n"
            "    Pause (P), DSA Inspector (Ctrl+I), New Game (F2)\n"
        )
        txt.tag_configure("title", font=(FONT_MAIN, 12, "bold"), foreground=ACCENT_GOLD)
        txt.config(state="disabled")
        txt.pack(fill="both", expand=True)
        make_btn(win, "Close", win.destroy, width=10, accent=True).pack(pady=8)

    def show_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Settings")
        win.geometry("340x240")
        win.configure(bg=BAR_BG)
        tk.Label(win, text="Game Settings", font=(FONT_MAIN, 13, "bold"), fg=ACCENT_GOLD, bg=BAR_BG).pack(pady=(14, 6))
        var = tk.IntVar(value=self.settings["draw_count"])
        for val, txt in [(1, "Draw 1 card (next game)"), (3, "Draw 3 cards (next game)")]:
            tk.Radiobutton(win, text=txt, variable=var, value=val, bg=BAR_BG, fg=BAR_FG,
                           selectcolor=BTN_BG, activebackground=BAR_BG, activeforeground=BAR_FG,
                           font=(FONT_MAIN, 10)).pack(anchor="w", padx=48, pady=2)

        anim_var = tk.BooleanVar(value=self.settings.get("animations", True))
        tk.Checkbutton(win, text="Enable smooth card animations", variable=anim_var,
                       bg=BAR_BG, fg=BAR_FG, selectcolor=BTN_BG, activebackground=BAR_BG,
                       activeforeground=BAR_FG, font=(FONT_MAIN, 10)).pack(anchor="w", padx=48, pady=(10, 4))

        def save():
            self.settings["draw_count"] = var.get()
            self.settings["animations"] = anim_var.get()
            save_settings(self.settings)
            win.destroy()
            if self.screen == "menu":
                self.show_menu()
            else:
                self.set_status(f"Saved Draw {self.settings['draw_count']} for next new game.", ACCENT_GOLD)
        make_btn(win, "Save", save, width=10, accent=True).pack(pady=12)


def main():
    root = tk.Tk()
    SolitaireApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
