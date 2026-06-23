"""
Animal Identification Game — Tkinter Edition
Run with: python3 animal_game.py
Requires: pip install pillow requests
"""

import tkinter as tk
from tkinter import font as tkfont
import random
import urllib.request
import io
import threading

try:
    from PIL import Image, ImageTk, ImageDraw, ImageFilter, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("Install Pillow for best experience: pip install pillow")

# ── Colour palette ──────────────────────────────────────────────
BG         = "#0F1117"
CARD_BG    = "#1A1D27"
CARD2_BG   = "#222537"
ACCENT     = "#6C63FF"
ACCENT2    = "#A78BFA"
GREEN      = "#22C55E"
GREEN_DIM  = "#16A34A"
RED        = "#EF4444"
RED_DIM    = "#B91C1C"
TEXT_PRI   = "#F1F5F9"
TEXT_SEC   = "#94A3B8"
TEXT_MUT   = "#475569"
GOLD       = "#F59E0B"
BORDER     = "#2E3248"

# ── Animals data ────────────────────────────────────────────────
ANIMALS = [
    {"name": "Lion",       "emoji": "🦁", "habitat": "Savanna",    "fact": "Called 'King of the Jungle' but lives in grasslands."},
    {"name": "Elephant",   "emoji": "🐘", "habitat": "Grasslands", "fact": "Largest land animal on Earth."},
    {"name": "Penguin",    "emoji": "🐧", "habitat": "Antarctica", "fact": "Flightless bird that 'flies' underwater."},
    {"name": "Dolphin",    "emoji": "🐬", "habitat": "Ocean",      "fact": "One of the most intelligent animals."},
    {"name": "Giraffe",    "emoji": "🦒", "habitat": "Savanna",    "fact": "Has the longest neck of any living animal."},
    {"name": "Panda",      "emoji": "🐼", "habitat": "Mountains",  "fact": "Spends up to 16 hours eating bamboo daily."},
    {"name": "Shark",      "emoji": "🦈", "habitat": "Ocean",      "fact": "Has been around longer than trees."},
    {"name": "Eagle",      "emoji": "🦅", "habitat": "Mountains",  "fact": "Can spot prey from over 3 km away."},
    {"name": "Crocodile",  "emoji": "🐊", "habitat": "Rivers",     "fact": "Has barely changed in 200 million years."},
    {"name": "Zebra",      "emoji": "🦓", "habitat": "Savanna",    "fact": "Every zebra's stripes are unique."},
    {"name": "Octopus",    "emoji": "🐙", "habitat": "Ocean",      "fact": "Has three hearts and blue blood."},
    {"name": "Kangaroo",   "emoji": "🦘", "habitat": "Australia",  "fact": "Newborns are the size of a grape."},
    {"name": "Leopard",    "emoji": "🐆", "habitat": "Rainforest", "fact": "Can carry prey heavier than itself up a tree."},
    {"name": "Fox",        "emoji": "🦊", "habitat": "Forest",     "fact": "Uses Earth's magnetic field to hunt."},
    {"name": "Butterfly",  "emoji": "🦋", "habitat": "Meadows",    "fact": "Tastes with its feet."},
    {"name": "Gorilla",    "emoji": "🦍", "habitat": "Jungle",     "fact": "Shares 98.3% of DNA with humans."},
    {"name": "Flamingo",   "emoji": "🦩", "habitat": "Wetlands",   "fact": "Pink colour comes from the food it eats."},
    {"name": "Camel",      "emoji": "🐪", "habitat": "Desert",     "fact": "Stores fat (not water) in its humps."},
    {"name": "Koala",      "emoji": "🐨", "habitat": "Australia",  "fact": "Sleeps up to 22 hours a day."},
    {"name": "Wolf",       "emoji": "🐺", "habitat": "Forest",     "fact": "Can howl loud enough to be heard 10 km away."},
]

TOTAL_ROUNDS = 10

# ── Emoji renderer (fallback images using PIL) ───────────────────
EMOJI_IMAGES = {}   # cache: name → PhotoImage

def make_emoji_image(emoji_char, size=140):
    """Create a colourful placeholder image when emoji rendering isn't available."""
    if not PIL_AVAILABLE:
        return None
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    colors = ["#6C63FF","#22C55E","#F59E0B","#EF4444","#06B6D4","#EC4899","#8B5CF6"]
    color = random.choice(colors)
    draw.ellipse([8, 8, size-8, size-8], fill=color, outline="#FFFFFF22", width=2)
    # Draw emoji text in the centre — works on most systems
    try:
        fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size=60)
    except Exception:
        fnt = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), emoji_char, font=fnt)
    w, h = bbox[2]-bbox[0], bbox[3]-bbox[1]
    draw.text(((size-w)//2, (size-h)//2 - 4), emoji_char, font=fnt, fill="white")
    return ImageTk.PhotoImage(img)


# ══════════════════════════════════════════════════════════════════
class AnimalGame(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🐾 Animal ID Game")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.geometry("620x740")

        # Game state
        self.score       = 0
        self.round       = 0
        self.answered    = False
        self.questions   = []
        self.streak      = 0
        self.best_streak = 0

        self._build_fonts()
        self._build_ui()
        self.start_game()

    # ── fonts ──────────────────────────────────────────────────
    def _build_fonts(self):
        self.f_title  = tkfont.Font(family="Helvetica", size=22, weight="bold")
        self.f_h2     = tkfont.Font(family="Helvetica", size=16, weight="bold")
        self.f_body   = tkfont.Font(family="Helvetica", size=13)
        self.f_small  = tkfont.Font(family="Helvetica", size=11)
        self.f_emoji  = tkfont.Font(family="Helvetica", size=90)
        self.f_btn    = tkfont.Font(family="Helvetica", size=13, weight="bold")
        self.f_score  = tkfont.Font(family="Helvetica", size=28, weight="bold")
        self.f_fact   = tkfont.Font(family="Helvetica", size=11, slant="italic")

    # ── UI skeleton ────────────────────────────────────────────
    def _build_ui(self):
        # ─ Top bar ─
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=24, pady=(20, 0))

        self.lbl_title = tk.Label(top, text="🐾  Animal ID", font=self.f_h2,
                                  bg=BG, fg=TEXT_PRI)
        self.lbl_title.pack(side="left")

        score_frame = tk.Frame(top, bg=BG)
        score_frame.pack(side="right")

        self.lbl_score = tk.Label(score_frame, text="Score: 0", font=self.f_body,
                                  bg=BG, fg=ACCENT2)
        self.lbl_score.pack(side="left", padx=(0, 12))

        self.lbl_round = tk.Label(score_frame, text="Round 1 / 10", font=self.f_small,
                                  bg=BG, fg=TEXT_SEC)
        self.lbl_round.pack(side="left")

        # ─ Progress bar ─
        pb_frame = tk.Frame(self, bg=BG)
        pb_frame.pack(fill="x", padx=24, pady=(10, 0))

        self.pb_bg = tk.Canvas(pb_frame, height=6, bg=BORDER,
                               highlightthickness=0, bd=0)
        self.pb_bg.pack(fill="x")
        self.pb_fill = self.pb_bg.create_rectangle(0, 0, 0, 6, fill=ACCENT, outline="")

        # ─ Animal card ─
        card = tk.Frame(self, bg=CARD_BG, bd=0, highlightthickness=1,
                        highlightbackground=BORDER)
        card.pack(fill="x", padx=24, pady=16)

        self.lbl_emoji = tk.Label(card, text="", font=self.f_emoji,
                                  bg=CARD_BG, fg=TEXT_PRI, height=2)
        self.lbl_emoji.pack(pady=(20, 0))

        self.lbl_habitat = tk.Label(card, text="", font=self.f_small,
                                    bg=CARD_BG, fg=TEXT_MUT)
        self.lbl_habitat.pack(pady=(2, 16))

        # ─ Question label ─
        self.lbl_question = tk.Label(self, text="Which animal is this?",
                                     font=self.f_body, bg=BG, fg=TEXT_SEC)
        self.lbl_question.pack()

        # ─ Choice buttons (2 × 2 grid) ─
        btn_outer = tk.Frame(self, bg=BG)
        btn_outer.pack(padx=24, pady=12, fill="x")

        self.choice_btns = []
        for row in range(2):
            btn_outer.rowconfigure(row, weight=1)
            for col in range(2):
                btn_outer.columnconfigure(col, weight=1)
                btn = tk.Button(btn_outer, text="", font=self.f_btn,
                                bg=CARD2_BG, fg=TEXT_PRI,
                                activebackground=ACCENT, activeforeground="white",
                                relief="flat", bd=0, cursor="hand2",
                                pady=14, padx=10, wraplength=230,
                                highlightthickness=1,
                                highlightbackground=BORDER,
                                command=lambda i=len(self.choice_btns): self._answer(i))
                btn.grid(row=row, column=col, padx=6, pady=6, sticky="nsew")
                self.choice_btns.append(btn)

        # ─ Feedback label ─
        self.lbl_feedback = tk.Label(self, text="", font=self.f_body,
                                     bg=BG, fg=TEXT_PRI, wraplength=560)
        self.lbl_feedback.pack(pady=(0, 6))

        # ─ Fact label ─
        self.lbl_fact = tk.Label(self, text="", font=self.f_fact,
                                 bg=BG, fg=TEXT_MUT, wraplength=560)
        self.lbl_fact.pack(pady=(0, 10))

        # ─ Bottom buttons ─
        bottom = tk.Frame(self, bg=BG)
        bottom.pack(pady=8)

        self.btn_hint = tk.Button(bottom, text="💡 Hint", font=self.f_body,
                                  bg=CARD2_BG, fg=TEXT_SEC, relief="flat", bd=0,
                                  highlightthickness=1, highlightbackground=BORDER,
                                  padx=18, pady=8, cursor="hand2",
                                  command=self._show_hint)
        self.btn_hint.pack(side="left", padx=(0, 12))

        self.btn_next = tk.Button(bottom, text="Next  →", font=self.f_btn,
                                  bg=ACCENT, fg="white", relief="flat", bd=0,
                                  padx=28, pady=8, cursor="hand2",
                                  state="disabled", command=self._next_round)
        self.btn_next.pack(side="left")

        # ─ Streak label ─
        self.lbl_streak = tk.Label(self, text="", font=self.f_small,
                                   bg=BG, fg=GOLD)
        self.lbl_streak.pack()

    # ── game logic ──────────────────────────────────────────────
    def start_game(self):
        self.score       = 0
        self.round       = 0
        self.streak      = 0
        self.best_streak = 0
        self.questions   = random.sample(ANIMALS, TOTAL_ROUNDS)
        self._load_round()

    def _load_round(self):
        self.answered = False
        q = self.questions[self.round]

        # Update labels
        self.lbl_round.config(text=f"Round {self.round+1} / {TOTAL_ROUNDS}")
        self.lbl_score.config(text=f"Score: {self.score}")
        self.lbl_emoji.config(text=q["emoji"])
        self.lbl_habitat.config(text=f"Habitat: {q['habitat']}")
        self.lbl_feedback.config(text="", fg=TEXT_PRI)
        self.lbl_fact.config(text="")
        self.lbl_streak.config(text="")
        self.btn_hint.config(state="normal", text="💡 Hint", fg=TEXT_SEC)
        self.btn_next.config(state="disabled",
                             text="Next  →" if self.round < TOTAL_ROUNDS-1 else "See Results  →")

        # Progress bar
        self.pb_bg.update_idletasks()
        total_w = self.pb_bg.winfo_width()
        fill_w  = int(total_w * self.round / TOTAL_ROUNDS)
        self.pb_bg.coords(self.pb_fill, 0, 0, fill_w, 6)

        # Build choices
        wrong = random.sample([a for a in ANIMALS if a["name"] != q["name"]], 3)
        self.choices = random.sample([q] + wrong, 4)

        for i, btn in enumerate(self.choice_btns):
            btn.config(text=self.choices[i]["name"],
                       bg=CARD2_BG, fg=TEXT_PRI,
                       highlightbackground=BORDER,
                       state="normal")

        self.correct_idx = next(i for i, c in enumerate(self.choices)
                                if c["name"] == q["name"])

    def _answer(self, idx):
        if self.answered:
            return
        self.answered = True
        correct = self.correct_idx
        q = self.questions[self.round]

        for i, btn in enumerate(self.choice_btns):
            btn.config(state="disabled")
            if i == correct:
                btn.config(bg=GREEN_DIM, fg="white", highlightbackground=GREEN)
            elif i == idx and idx != correct:
                btn.config(bg=RED_DIM, fg="white", highlightbackground=RED)

        if idx == correct:
            self.score  += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            self.lbl_feedback.config(text=f"✅  Correct! It's a {q['name']}!", fg=GREEN)
            if self.streak >= 3:
                self.lbl_streak.config(text=f"🔥 {self.streak}-answer streak!")
        else:
            self.streak = 0
            self.lbl_feedback.config(
                text=f"❌  Not quite! That's a {q['name']}.", fg=RED)

        self.lbl_fact.config(text=f"💬 {q['fact']}")
        self.lbl_score.config(text=f"Score: {self.score}")
        self.btn_hint.config(state="disabled")
        self.btn_next.config(state="normal")

    def _show_hint(self):
        q = self.questions[self.round]
        self.lbl_feedback.config(
            text=f"🔎  Hint: lives in {q['habitat']}", fg=ACCENT2)
        self.btn_hint.config(state="disabled", text="Hint used", fg=TEXT_MUT)

    def _next_round(self):
        self.round += 1
        if self.round >= TOTAL_ROUNDS:
            self._show_results()
        else:
            self._load_round()

    # ── result screen ──────────────────────────────────────────
    def _show_results(self):
        # Hide main widgets
        for widget in self.winfo_children():
            widget.pack_forget()

        pct = int(self.score / TOTAL_ROUNDS * 100)
        if pct == 100: trophy, grade = "🏆", "Perfect score!"
        elif pct >= 80: trophy, grade = "🥇", "Wildlife expert!"
        elif pct >= 60: trophy, grade = "🥈", "Nature lover!"
        elif pct >= 40: trophy, grade = "🥉", "Keep exploring!"
        else:           trophy, grade = "🌱", "Keep practising!"

        wrap = tk.Frame(self, bg=BG)
        wrap.pack(expand=True, fill="both", padx=24, pady=24)

        tk.Label(wrap, text=trophy, font=tkfont.Font(size=72),
                 bg=BG).pack(pady=(30, 0))

        tk.Label(wrap, text=grade, font=self.f_title,
                 bg=BG, fg=TEXT_PRI).pack(pady=(8, 4))

        tk.Label(wrap, text=f"{self.score} / {TOTAL_ROUNDS}  correct",
                 font=self.f_score, bg=BG, fg=ACCENT2).pack(pady=4)

        tk.Label(wrap, text=f"Accuracy: {pct}%",
                 font=self.f_body, bg=BG, fg=TEXT_SEC).pack()

        if self.best_streak >= 3:
            tk.Label(wrap, text=f"🔥 Best streak: {self.best_streak}",
                     font=self.f_body, bg=BG, fg=GOLD).pack(pady=(6, 0))

        # Stats cards
        stats_row = tk.Frame(wrap, bg=BG)
        stats_row.pack(pady=24)

        for label, val in [("Correct ✅", self.score),
                           ("Wrong ❌",   TOTAL_ROUNDS - self.score),
                           ("Best 🔥",    self.best_streak)]:
            card = tk.Frame(stats_row, bg=CARD_BG, highlightthickness=1,
                            highlightbackground=BORDER)
            card.pack(side="left", padx=10, ipadx=16, ipady=10)
            tk.Label(card, text=str(val), font=self.f_score,
                     bg=CARD_BG, fg=TEXT_PRI).pack()
            tk.Label(card, text=label, font=self.f_small,
                     bg=CARD_BG, fg=TEXT_SEC).pack()

        tk.Button(wrap, text="🔄  Play Again", font=self.f_btn,
                  bg=ACCENT, fg="white", relief="flat", bd=0,
                  padx=32, pady=12, cursor="hand2",
                  command=self._restart).pack(pady=(10, 0))

        tk.Button(wrap, text="Quit", font=self.f_small,
                  bg=BG, fg=TEXT_MUT, relief="flat", bd=0,
                  cursor="hand2", command=self.destroy).pack(pady=(8, 0))

    def _restart(self):
        for widget in self.winfo_children():
            widget.destroy()
        self._build_fonts()
        self._build_ui()
        self.start_game()


# ── entry point ─────────────────────────────────────────────────
if __name__ == "__main__":
    app = AnimalGame()
    app.mainloop()
