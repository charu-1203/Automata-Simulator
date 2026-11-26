"""
Automata Lab  --  DFA / NFA String Processing Visualizer  (JFLAP-style, upgraded)
==================================================================================
Pure Python + tkinter (standard library). No installs needed.

Run:  python jflap_style_visualizer.py

Scope: build a DFA or an NFA on a canvas, then ANIMATE the state transitions /
computation path for an input string and SHOW ACCEPT / REJECT.

HOW TO BUILD YOUR OWN AUTOMATON (like JFLAP)
  0. Press "New blank DFA" or "New blank NFA" (or switch the Type)
  1. Add State tool      : click on the empty canvas to create states
  2. Set Initial tool    : click the start state (triangle)
  3. Toggle Final tool   : click each accepting state (double ring)
  4. Add Transition tool : press on a state, drag to another state (or the same
                           state for a self-loop), release -> type the symbols
                           (single characters, comma separated, e.g. a,b)
  Select / Move tool     : drag states around. Double-click an arrow to edit it.
  Delete tool            : click a state or an arrow to delete it
  Right-click            : state -> initial / final / rename / delete ; arrow -> edit / delete
  DFA mode refuses two moves on the same symbol from one state; NFA mode allows them.

HOW TO RUN A STRING
  Type a string (or click one in the Test strings list), press Load, then
  Step / Back / Play / Fast Run.   Keys:  Right = step,  Left = back,  Space = play/pause.

WHAT THE RIGHT-HAND PANEL SHOWS
  Verdict   : a big ACCEPTED / REJECTED card with the reason in plain words
  Branches  : every parallel computation thread (alive / died / accepted)
  Timeline  : which states were active after each symbol - the whole run at a glance
  Tests     : a list of strings with live accept/reject results; click one to animate it
"""

import math
import re
import tkinter as tk
import tkinter.font as tkfont
from collections import deque
from tkinter import ttk, messagebox, simpledialog

R = 28                       # state radius
UI = "Segoe UI"              # replaced at start-up by the best font installed on this machine
MONO = "Consolas"

# ---- palette (UI only) ---------------------------------------------------- #
NAVY, NAVY2, ACCENT = "#0f1b33", "#22345c", "#2563eb"
PANEL = "#f2f4f7"
SURFACE = "#ffffff"
BORDER = "#d0d5dd"
INK = "#1d2939"
MUTED = "#667085"
C_BG = "#ffffff"
C_STATE = "#f8fafc"
C_ACTIVE = "#ffe066"
C_ACCEPT = "#69db7c"
C_REJECT = "#ff8787"
C_EDGE = "#475467"
C_LABEL = "#1d4ed8"
C_HI = "#e8590c"
C_HI_OK = "#2b8a3e"
C_HI_BAD = "#c92a2a"
TINT_OK = "#f1fbf3"
TINT_BAD = "#fff5f5"
GRID = {None: "#eef1f5", "accept": "#dcefe0", "reject": "#f6dcdc"}

VERDICT = {   # kind -> (background, foreground)
    "idle": ("#e4e7ec", "#475467"),
    "run": ("#fff3bf", "#7a5c00"),
    "ok": ("#2b8a3e", "#ffffff"),
    "bad": ("#c92a2a", "#ffffff"),
}


# --------------------------------------------------------------------------- #
# Examples  (coordinates are for a 760 x 420 canvas)
# --------------------------------------------------------------------------- #
EXAMPLES = {
    "DFA - even number of a's": dict(
        states={"q0": (220, 210), "q1": (540, 210)},
        initial="q0", final=["q0"],
        trans=[("q0", "q1", "a"), ("q1", "q0", "a"), ("q0", "q0", "b"), ("q1", "q1", "b")],
        inputs=["abaab", "abab", "bbb", ""]),
    "DFA - contains substring ab": dict(
        states={"q0": (140, 210), "q1": (380, 210), "q2": (620, 210)},
        initial="q0", final=["q2"],
        trans=[("q0", "q1", "a"), ("q0", "q0", "b"), ("q1", "q1", "a"),
               ("q1", "q2", "b"), ("q2", "q2", "a,b")],
        inputs=["bbaab", "bbaa", "ba", "aab"]),
    "DFA - binary number divisible by 3": dict(
        states={"r0": (140, 210), "r1": (400, 90), "r2": (400, 330)},
        initial="r0", final=["r0"],
        trans=[("r0", "r0", "0"), ("r0", "r1", "1"), ("r1", "r0", "1"),
               ("r1", "r2", "0"), ("r2", "r1", "0"), ("r2", "r2", "1")],
        inputs=["110", "1001", "10101", "101", "111"]),
    "DFA - ends with 101": dict(
        states={"s0": (130, 120), "s1": (380, 120), "s2": (380, 320), "s3": (630, 320)},
        initial="s0", final=["s3"],
        trans=[("s0", "s0", "0"), ("s0", "s1", "1"), ("s1", "s1", "1"), ("s1", "s2", "0"),
               ("s2", "s0", "0"), ("s2", "s3", "1"), ("s3", "s2", "0"), ("s3", "s1", "1")],
        inputs=["11101", "101", "1010", "0"]),
    "NFA - ends with ab": dict(
        states={"q0": (140, 210), "q1": (380, 210), "q2": (620, 210)},
        initial="q0", final=["q2"],
        trans=[("q0", "q0", "a,b"), ("q0", "q1", "a"), ("q1", "q2", "b")],
        inputs=["bbaab", "ab", "abba", "b"]),
    "NFA - ends with 101": dict(
        states={"q0": (110, 210), "q1": (320, 210), "q2": (530, 210), "q3": (680, 210)},
        initial="q0", final=["q3"],
        trans=[("q0", "q0", "0,1"), ("q0", "q1", "1"), ("q1", "q2", "0"), ("q2", "q3", "1")],
        inputs=["11101", "101", "1010", "0"]),
    "NFA - third symbol from end is 1": dict(
        states={"q0": (110, 210), "q1": (310, 210), "q2": (510, 210), "q3": (680, 210)},
        initial="q0", final=["q3"],
        trans=[("q0", "q0", "0,1"), ("q0", "q1", "1"), ("q1", "q2", "0,1"), ("q2", "q3", "0,1")],
        inputs=["0100", "100", "0010", "11"]),
}

TOOLS = (("↖ Select / Move", "select"), ("◯ Add State", "state"),
         ("→ Add Transition", "trans"), ("▶ Set Initial", "initial"),
         ("◎ Toggle Final", "final"), ("✖ Delete", "delete"))
HINTS = {
    "select": "Select: drag states to move. Double-click an arrow to edit it. Right-click a state or arrow for more.",
    "state": "Add State: click empty space to create a state.",
    "trans": "Add Transition: press on a state, drag to another state (or the same one for a loop), release.",
    "initial": "Set Initial: click a state to make it the start state (triangle).",
    "final": "Toggle Final: click a state to make it a final / accepting state (double ring); click again to undo.",
    "delete": "Delete: click a state or an arrow to remove it.",
}
CURSORS = {"select": "arrow", "state": "plus", "trans": "hand2", "initial": "hand2",
           "final": "hand2", "delete": "X_cursor"}


# --------------------------------------------------------------------------- #
# Helpers / simulation model
# --------------------------------------------------------------------------- #
def parse_symbols(text):
    """'a,b' -> {'a','b'}. Every symbol must be a single character. Raises ValueError."""
    toks = [t for t in re.split(r"[,\s]+", text.strip()) if t]
    if not toks:
        raise ValueError("Enter at least one symbol, e.g.  a   or   a,b")
    out = set()
    for t in toks:
        if t in ("ε", "λ", "~"):
            raise ValueError("Empty (ε) moves are not supported.\nUse ordinary symbols such as  a  or  0,1.")
        if len(t) != 1:
            raise ValueError(f"'{t}' is not a single symbol.\nUse commas for several symbols, e.g.  a,b")
        out.add(t)
    return out


def classify(trans):
    """'DFA' if every (state, symbol) has at most one move, otherwise 'NFA'."""
    seen = set()
    for (s, d), syms in trans.items():
        for sym in syms:
            if (s, sym) in seen:
                return "NFA"
            seen.add((s, sym))
    return "DFA"


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def fmt(S):
    return "{" + ", ".join(sorted(S)) + "}"


class Tooltip:
    """Small hover tip so every toolbar button explains itself (UI only)."""

    def __init__(self, widget, text):
        self.w, self.text, self.tip, self.job = widget, text, None, None
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<ButtonPress>", self._leave, add="+")

    def _enter(self, _e=None):
        self._leave()
        self.job = self.w.after(450, self._show)

    def _show(self):
        if self.tip or not self.w.winfo_exists():
            return
        x = self.w.winfo_rootx() + 6
        y = self.w.winfo_rooty() + self.w.winfo_height() + 6
        self.tip = tk.Toplevel(self.w)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.text, bg=NAVY, fg="white", font=(UI, 9), padx=9, pady=5,
                 justify="left", wraplength=340).pack()

    def _leave(self, _e=None):
        if self.job:
            self.w.after_cancel(self.job)
            self.job = None
        if self.tip:
            self.tip.destroy()
            self.tip = None


class Sim:
    """Runs the automaton and pre-computes every animation frame."""

    def __init__(self, start, accept, trans):
        self.start, self.accept = start, set(accept)
        self.delta = {}
        for (s, d), syms in trans.items():
            for sym in syms:
                self.delta.setdefault((s, sym), set()).add(d)
        self.timeline = []      # timeline[j] = set of states active after j symbols

    def accepting_path(self, w):
        """BFS over (state, position); returns [(src, sym, dst), ...] or None."""
        n = len(w)
        start = (self.start, 0)
        parent = {start: None}
        q = deque([start])
        while q:
            cur = q.popleft()
            s, i = cur
            if i == n and s in self.accept:
                path = []
                while parent[cur] is not None:
                    prev, sym = parent[cur]
                    path.append((prev[0], sym, cur[0]))
                    cur = prev
                return path[::-1]
            if i < n:
                for d in self.delta.get((s, w[i]), ()):
                    nxt = (d, i + 1)
                    if nxt not in parent:
                        parent[nxt] = (cur, w[i])
                        q.append(nxt)
        return None

    def frames(self, w):
        """Returns (frames, accepting_path). Each frame is a dict:
           states  - states to highlight          alive - all live branches
           edges   - arrows just used              dead  - [(state, symbol)] branches that died now
           pos     - tape position                 col   - timeline column
           final   - None / 'accept' / 'reject'    reason, msg - text"""
        cur = {self.start}
        self.timeline = [set(cur)]
        fr = [dict(states=set(cur), alive=set(cur), edges=set(), dead=[], pos=0, col=0,
                   final=None, reason="", msg=f"Start in {fmt(cur)}")]
        for i, c in enumerate(w):
            moved, edges, dead = set(), set(), []
            for s in sorted(cur):
                targets = self.delta.get((s, c), ())
                if not targets:
                    dead.append((s, c))
                for d in targets:
                    moved.add(d)
                    edges.add((s, d))
            if not moved:
                fr.append(dict(
                    states=set(cur), alive=set(), edges=set(), dead=dead, pos=i, col=i + 1, final="reject",
                    reason=(f"Stuck on symbol {i + 1} ('{c}'): none of {fmt(cur)} has a move on '{c}', "
                            f"so every branch died before the input was finished."),
                    msg=f"Read '{c}': no transition from {fmt(cur)} -> every branch died, REJECT"))
                self.timeline.append(set())
                return fr, None
            note = ""
            if dead:
                note = "   (died: " + ", ".join(s for s, _ in dead) + ")"
            fr.append(dict(states=set(moved), alive=set(moved), edges=edges, dead=dead, pos=i + 1, col=i + 1,
                           final=None, reason="", msg=f"Read '{c}': {fmt(cur)} -> {fmt(moved)}{note}"))
            self.timeline.append(set(moved))
            cur = moved
        col = len(w)
        if cur & self.accept:
            path = self.accepting_path(w)
            pe = {(s, d) for s, _, d in path} if path else set()
            fin = cur & self.accept
            fr.append(dict(states=fin, alive=set(cur), edges=pe, dead=[], pos=len(w), col=col, final="accept",
                           reason=(f"The whole input was read and {fmt(fin)} "
                                   f"{'is a final state' if len(fin) == 1 else 'are final states'}."),
                           msg=f"End of input in {fmt(cur)} -> contains a final state: ACCEPT"))
            return fr, path
        fr.append(dict(states=set(cur), alive=set(cur), edges=set(), dead=[], pos=len(w), col=col,
                       final="reject",
                       reason=(f"The whole input was read, but the machine ended in {fmt(cur)} - "
                               f"none of these is a final state."),
                       msg=f"End of input in {fmt(cur)} -> no final state: REJECT"))
        return fr, None


# --------------------------------------------------------------------------- #
# GUI
# --------------------------------------------------------------------------- #
class App:
    W, H = 760, 380           # logical automaton canvas (model coordinates)
    RW = 410                  # nominal right-hand panel width

    def __init__(self, root):
        global UI, MONO
        self.root = root
        root.title("Automata Lab - DFA / NFA String Processing Visualizer")

        # pick the best fonts installed on this machine (UI only)
        have = set(tkfont.families(root))
        UI = next((f for f in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Ubuntu", "Noto Sans",
                               "DejaVu Sans", "Arial") if f in have), "Helvetica")
        MONO = next((f for f in ("Consolas", "SF Mono", "Menlo", "DejaVu Sans Mono", "Liberation Mono",
                                 "Courier New") if f in have), "Courier")

        # model
        self.states = {}      # name -> (x, y)
        self.initial = None
        self.final = set()
        self.trans = {}       # (src, dst) -> set of single-character symbols
        self.tests = []       # saved test strings

        # simulation state
        self.frames, self.path = [], None
        self.timeline = []
        self.idx, self.word = 0, ""
        self.started = False
        self.playing = False
        self.busy = False
        self.gen = 0
        self._refreshing = False

        # interaction state
        self.drag = None
        self.drag_off = (0, 0)
        self.link_src = None

        # view transform: model coordinates ('logical') -> screen pixels (scaled to the window)
        self.sc, self.lw, self.lh = 1.0, float(self.W), float(self.H)
        self.cw, self.ch = self.W, self.H
        self._auto_center = False
        self._fs = False

        self._build_ui()
        self.ex_var.set("NFA - ends with 101")
        self.load_example()

    # ---------------------------- UI construction ---------------------------- #
    def _toggle(self, parent, text, value, var, cmd):
        w = tk.Radiobutton(parent, text=text, value=value, variable=var, command=cmd, indicatoron=False,
                           bg=SURFACE, fg=INK, selectcolor="#dbe7ff", activebackground="#eef3ff",
                           activeforeground=INK, relief="flat", bd=0, padx=11, pady=6, highlightthickness=0,
                           font=(UI, 10, "bold"), cursor="hand2")
        w.pack(side="left", padx=2)
        return w

    def _flat(self, parent, text, cmd):
        return tk.Button(parent, text=text, command=cmd, bg=SURFACE, fg=INK, activebackground="#eef3ff",
                         activeforeground=INK, relief="flat", bd=0, padx=11, pady=6, highlightthickness=1,
                         highlightbackground=BORDER, font=(UI, 10), cursor="hand2")

    def _section(self, parent, text):
        lab = tk.Label(parent, text=text, font=(UI, 9, "bold"), fg=MUTED, bg=PANEL, anchor="w")
        lab.pack(fill="x", pady=(8, 2))
        return lab

    def _sep(self, parent, bg=BORDER):
        tk.Frame(parent, bg=bg, width=1).pack(side="left", fill="y", padx=8, pady=3)

    def _tool_text(self, text, wide):
        """'↖ Select / Move' -> '↖  Select' (wide window) or '↖' (small window)."""
        icon, rest = text.split(" ", 1)
        return f"{icon}  {rest.split(' /')[0]}" if wide else icon

    def _build_menu(self):
        mb = tk.Menu(self.root)
        m = tk.Menu(mb, tearoff=0)
        m.add_command(label="New blank DFA", command=lambda: self.new_automaton("DFA"))
        m.add_command(label="New blank NFA", command=lambda: self.new_automaton("NFA"))
        m.add_separator()
        m.add_command(label="Exit", command=self.root.destroy)
        mb.add_cascade(label="File", menu=m)

        m = tk.Menu(mb, tearoff=0)
        for text, val in TOOLS:
            m.add_radiobutton(label=text, value=val, variable=self.tool, command=self.on_tool)
        mb.add_cascade(label="Edit", menu=m)

        m = tk.Menu(mb, tearoff=0)
        m.add_command(label="Load string", command=self.load)
        m.add_command(label="Reset", command=self.reset)
        m.add_separator()
        m.add_command(label="Step        →", command=self.manual_step)
        m.add_command(label="Back        ←", command=self.back)
        m.add_command(label="Play / Pause   Space", command=self.toggle_play)
        m.add_command(label="Fast run", command=self.fast_run)
        mb.add_cascade(label="Input", menu=m)

        m = tk.Menu(mb, tearoff=0)
        for name in EXAMPLES:
            m.add_command(label=name, command=lambda n=name: (self.ex_var.set(n), self.load_example()))
        mb.add_cascade(label="Examples", menu=m)

        m = tk.Menu(mb, tearoff=0)
        m.add_command(label="Full screen   F11", command=self.toggle_fullscreen)
        mb.add_cascade(label="View", menu=m)

        m = tk.Menu(mb, tearoff=0)
        m.add_command(label="How to use", command=self.show_help)
        mb.add_cascade(label="Help", menu=m)
        self.root.config(menu=mb)

    def _build_ui(self):
        self.root.configure(bg=PANEL)
        self._wide = True
        st = ttk.Style(self.root)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("TButton", padding=(10, 5), font=(UI, 9), background=SURFACE, foreground=INK,
                     bordercolor=BORDER, lightcolor=SURFACE, darkcolor=SURFACE, focuscolor=SURFACE)
        st.map("TButton", background=[("active", "#eef3ff"), ("pressed", "#dbe7ff")])
        st.configure("Accent.TButton", background=ACCENT, foreground="white", bordercolor=ACCENT,
                     lightcolor=ACCENT, darkcolor=ACCENT, font=(UI, 9, "bold"))
        st.map("Accent.TButton", background=[("active", "#1d4ed8"), ("pressed", "#1e40af")],
               foreground=[("active", "white")])
        st.configure("Treeview", rowheight=26, font=(UI, 10), background=SURFACE, fieldbackground=SURFACE,
                     bordercolor=BORDER)
        st.configure("Treeview.Heading", font=(UI, 9, "bold"), background="#e4e7ec", foreground=INK,
                     relief="flat")
        st.configure("TNotebook", background=PANEL, borderwidth=0, tabmargins=(0, 2, 0, 0))
        st.configure("TNotebook.Tab", padding=(14, 6), font=(UI, 9, "bold"), background="#e4e7ec",
                     foreground=MUTED, borderwidth=0)
        st.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", ACCENT)])
        st.configure("TCombobox", padding=4)

        self._build_menu_later = True
        self.tool = tk.StringVar(value="select")
        self.mode = tk.StringVar(value="NFA")
        self._build_menu()

        # ---------------- top toolbar (two rows) ----------------
        bar = tk.Frame(self.root, bg=SURFACE)
        bar.pack(fill="x")
        row1 = tk.Frame(bar, bg=SURFACE)
        row1.pack(fill="x", padx=10, pady=(8, 4))
        tk.Label(row1, text="◈", bg=SURFACE, fg=ACCENT, font=(UI, 18, "bold")).pack(side="left")
        tk.Label(row1, text="Automata Lab", bg=SURFACE, fg=INK, font=(UI, 13, "bold")).pack(side="left", padx=(4, 12))
        self._sep(row1)
        self.tool_btns = []
        for text, val in TOOLS:
            b = self._toggle(row1, self._tool_text(text, True), val, self.tool, self.on_tool)
            Tooltip(b, HINTS[val])
            self.tool_btns.append((b, text))
        hb = self._flat(row1, "Help", self.show_help)
        hb.pack(side="right")
        Tooltip(hb, "How to build and run an automaton")
        self.fs_btn = self._flat(row1, "⛶ Full screen  F11", self.toggle_fullscreen)
        self.fs_btn.pack(side="right", padx=6)
        Tooltip(self.fs_btn, "Toggle full screen (F11). Press Esc to leave it.")

        row2 = tk.Frame(bar, bg="#f8f9fb", highlightthickness=1, highlightbackground=BORDER)
        row2.pack(fill="x")
        inner = tk.Frame(row2, bg="#f8f9fb")
        inner.pack(fill="x", padx=10, pady=5)
        tk.Label(inner, text="Type", bg="#f8f9fb", fg=MUTED, font=(UI, 9, "bold")).pack(side="left", padx=(0, 4))
        self._toggle(inner, "DFA", "DFA", self.mode, self.on_mode)
        self._toggle(inner, "NFA", "NFA", self.mode, self.on_mode)
        self._sep(inner)
        b1 = self._flat(inner, "＋ New blank DFA", lambda: self.new_automaton("DFA"))
        b1.pack(side="left", padx=3)
        b2 = self._flat(inner, "＋ New blank NFA", lambda: self.new_automaton("NFA"))
        b2.pack(side="left", padx=3)
        self._sep(inner)
        tk.Label(inner, text="Examples", bg="#f8f9fb", fg=MUTED, font=(UI, 9, "bold")).pack(side="left", padx=(0, 4))
        self.ex_var = tk.StringVar()
        cb = ttk.Combobox(inner, textvariable=self.ex_var, values=list(EXAMPLES), state="readonly", width=32)
        cb.pack(side="left", fill="x", expand=True)
        cb.bind("<<ComboboxSelected>>", lambda e: self.load_example())

        # ---------------- bottom status bar ----------------
        sb = tk.Frame(self.root, bg=NAVY)
        sb.pack(side="bottom", fill="x")
        self.status = tk.Label(sb, text="", anchor="w", justify="left", wraplength=self.W, bg=NAVY,
                               fg="#dbe4ff", font=(UI, 9), padx=10, pady=5)
        self.status.pack(side="left", fill="x", expand=True)
        self.sb_keys = tk.Label(sb, text="←/→ step   Space play   F11 full screen", bg=NAVY, fg="#8fa3c7",
                                font=(UI, 9), padx=10)
        self.sb_keys.pack(side="right")

        # ---------------- body: resizable split (automaton | results) ----------------
        body = tk.PanedWindow(self.root, orient="horizontal", sashwidth=8, sashrelief="flat", bg=PANEL,
                              bd=0, opaqueresize=True, sashcursor="sb_h_double_arrow")
        body.pack(fill="both", expand=True, padx=10, pady=10)
        left = tk.Frame(body, bg=PANEL)
        right = tk.Frame(body, bg=PANEL)
        rw = 330 if self.root.winfo_screenwidth() < 1400 else 420
        body.add(left, minsize=430, stretch="always")
        body.add(right, minsize=300, stretch="never", width=rw)

        # --- left: canvas, tape, controls
        self.canvas = tk.Canvas(left, width=420, height=240, bg=C_BG,
                                highlightthickness=4, highlightbackground=BORDER)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.on_resize)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_motion)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Double-Button-1>", self.on_double)
        self.canvas.bind("<Button-3>", self.on_right)
        self.canvas.bind("<Button-2>", self.on_right)

        tk.Label(left, text="INPUT TAPE", font=(UI, 9, "bold"), fg=MUTED, bg=PANEL, anchor="w").pack(fill="x", pady=(8, 0))
        self.tape = tk.Canvas(left, width=200, height=72, bg="#ffffff",
                              highlightthickness=1, highlightbackground=BORDER)
        self.tape.pack(fill="x", pady=(2, 8))
        self.tape.bind("<Configure>", lambda e: self.draw_tape())

        rowA = tk.Frame(left, bg=PANEL)
        rowA.pack(fill="x")
        tk.Label(rowA, text="Input string", bg=PANEL, fg=INK, font=(UI, 10, "bold")).pack(side="left")
        self.entry = ttk.Combobox(rowA, width=12, font=(MONO, 12))
        self.entry.pack(side="left", fill="x", expand=True, padx=(8, 8))
        self.entry.bind("<Return>", lambda e: self.load())
        self.entry.bind("<<ComboboxSelected>>", lambda e: self.load())
        lb = ttk.Button(rowA, text="Load", width=8, style="Accent.TButton", command=self.load)
        lb.pack(side="left")

        rowB = tk.Frame(left, bg=PANEL)
        rowB.pack(fill="x", pady=(6, 0))
        b = ttk.Button(rowB, text="⏮ Reset", width=8, command=self.reset)
        b.pack(side="left", padx=(0, 3))
        Tooltip(b, "Back to the start of the run")
        b = ttk.Button(rowB, text="◀ Back", width=7, command=self.back)
        b.pack(side="left", padx=3)
        Tooltip(b, "Previous step  (Left arrow)")
        b = ttk.Button(rowB, text="Step ▶", width=7, command=self.manual_step)
        b.pack(side="left", padx=3)
        Tooltip(b, "Next step  (Right arrow)")
        self.play_btn = ttk.Button(rowB, text="▶ Play", width=9, style="Accent.TButton", command=self.toggle_play)
        self.play_btn.pack(side="left", padx=3)
        Tooltip(self.play_btn, "Play / pause the animation  (Space)")
        b = ttk.Button(rowB, text="Fast ⏭", width=7, command=self.fast_run)
        b.pack(side="left", padx=3)
        Tooltip(b, "Jump straight to the result")
        self.speed = tk.Scale(rowB, from_=1, to=10, orient="horizontal", length=90, bg=PANEL, fg=MUTED,
                              highlightthickness=0, showvalue=False, troughcolor="#d0d5dd", bd=0,
                              sliderrelief="flat", activebackground=ACCENT)
        self.speed.set(5)
        self.speed.pack(side="right")
        tk.Label(rowB, text="Speed", bg=PANEL, fg=MUTED, font=(UI, 9)).pack(side="right", padx=(8, 4))

        # --- right: verdict card + tabs (Run / History / Tests)
        self.vframe = tk.Frame(right, bg=VERDICT["idle"][0], width=10, height=150)
        self.vframe.pack(fill="x")
        self.vframe.pack_propagate(False)
        self.v_title = tk.Label(self.vframe, text="READY", font=(UI, 28, "bold"))
        self.v_title.pack(pady=(8, 0))
        self.v_step = tk.Label(self.vframe, text="", font=(UI, 10, "bold"))
        self.v_step.pack()
        self.v_sub = tk.Label(self.vframe, text="", font=(UI, 10), wraplength=self.RW - 30, justify="center")
        self.v_sub.pack(padx=14, pady=(4, 0))
        self.vframe.bind("<Configure>", lambda e: self.v_sub.config(wraplength=max(120, e.width - 28)))

        nb = ttk.Notebook(right)
        nb.pack(fill="both", expand=True, pady=(10, 0))
        t_run = tk.Frame(nb, bg=PANEL, padx=8)
        t_hist = tk.Frame(nb, bg=PANEL, padx=8)
        t_test = tk.Frame(nb, bg=PANEL, padx=8)
        nb.add(t_run, text="  Run  ")
        nb.add(t_hist, text="  History  ")
        nb.add(t_test, text="  Tests  ")

        # Run tab: branches + timeline
        self.branch_head = self._section(t_run, "BRANCHES  (parallel computations)")
        self.branch_txt = tk.Text(t_run, height=5, width=1, font=(MONO, 10), bg="#ffffff", relief="flat",
                                  highlightthickness=1, highlightbackground=BORDER, state="disabled",
                                  wrap="none", cursor="arrow")
        self.branch_txt.pack(fill="both", expand=True)
        self.branch_txt.tag_config("alive", foreground="#2b8a3e")
        self.branch_txt.tag_config("dead", foreground="#868e96", overstrike=True)
        self.branch_txt.tag_config("acc", foreground="#ffffff", background="#2b8a3e")
        self.branch_txt.tag_config("nofinal", foreground="#c92a2a")
        self.branch_txt.tag_config("dim", foreground="#868e96")

        self._section(t_run, "TIMELINE  (states active after each symbol)")
        self.tl = tk.Canvas(t_run, width=10, height=80, bg="#ffffff", highlightthickness=1,
                            highlightbackground=BORDER)
        self.tl.pack(fill="x", pady=(0, 8))
        self.tl.bind("<Configure>", lambda e: self.draw_timeline())

        # History tab
        hh = tk.Frame(t_hist, bg=PANEL)
        hh.pack(fill="x", pady=(8, 2))
        tk.Label(hh, text="STATE TRANSITION HISTORY  (text)", font=(UI, 9, "bold"), fg=MUTED,
                 bg=PANEL).pack(side="left")
        ttk.Button(hh, text="Copy", width=6, command=self.copy_history).pack(side="right")
        hf = tk.Frame(t_hist, bg=PANEL)
        hf.pack(fill="both", expand=True, pady=(0, 8))
        hf.grid_rowconfigure(0, weight=1)
        hf.grid_columnconfigure(0, weight=1)
        self.hist = tk.Text(hf, height=6, width=1, font=(MONO, 10), bg="#ffffff", relief="flat", wrap="none",
                            highlightthickness=1, highlightbackground=BORDER, state="disabled",
                            cursor="arrow")
        hsb = ttk.Scrollbar(hf, orient="vertical", command=self.hist.yview)
        hsx = ttk.Scrollbar(hf, orient="horizontal", command=self.hist.xview)
        self.hist.config(yscrollcommand=hsb.set, xscrollcommand=hsx.set)
        self.hist.grid(row=0, column=0, sticky="nsew")
        hsb.grid(row=0, column=1, sticky="ns")
        hsx.grid(row=1, column=0, sticky="ew")
        self.hist.tag_config("cur", background="#fff3bf")
        self.hist.tag_config("ok", foreground="#2b8a3e", font=(MONO, 10, "bold"))
        self.hist.tag_config("bad", foreground="#c92a2a", font=(MONO, 10, "bold"))
        self.hist.tag_config("dim", foreground="#868e96")
        self.hist.tag_config("died", foreground="#868e96", overstrike=True)

        # Tests tab
        th = tk.Frame(t_test, bg=PANEL)
        th.pack(fill="x", pady=(8, 2))
        tk.Label(th, text="TEST STRINGS  (click to animate)", font=(UI, 9, "bold"), fg=MUTED,
                 bg=PANEL).pack(side="left")
        ttk.Button(th, text="Remove", width=7, command=self.remove_test).pack(side="right")
        ttk.Button(th, text="＋ Add input", width=11, command=self.add_test).pack(side="right", padx=4)
        tf = tk.Frame(t_test, bg=PANEL)
        tf.pack(fill="both", expand=True, pady=(0, 8))
        self.tree = ttk.Treeview(tf, columns=("s", "r"), show="headings", height=4, selectmode="browse")
        self.tree.heading("s", text="String")
        self.tree.heading("r", text="Result")
        self.tree.column("s", width=150, anchor="w", stretch=True)
        self.tree.column("r", width=110, anchor="center", stretch=False)
        self.tree.tag_configure("acc", background="#d3f9d8")
        self.tree.tag_configure("rej", background="#ffe3e3")
        tsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.config(yscrollcommand=tsb.set)
        tsb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_test_select)

        # keyboard shortcuts (ignored while typing in the input box)
        self.root.bind("<Right>", self._key(self.manual_step))
        self.root.bind("<Left>", self._key(self.back))
        self.root.bind("<space>", self._key(self.toggle_play))
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.exit_fullscreen)
        self.root.bind("<Configure>", self._responsive, add="+")
        self.root.minsize(860, 580)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        gw, gh = min(1280, int(sw * 0.92)), min(800, int(sh * 0.88))
        self.root.geometry(f"{gw}x{gh}+{(sw - gw) // 2}+{max(0, (sh - gh) // 3)}")
        try:                                   # open maximized (Windows / macOS)
            self.root.state("zoomed")
        except tk.TclError:
            try:                               # Linux
                self.root.attributes("-zoomed", True)
            except tk.TclError:
                pass
        self.on_tool()

    def _responsive(self, e):
        """Small window -> icon-only tool buttons; large window -> icon + label."""
        if e.widget is not self.root:
            return
        wide = e.width >= 1100
        if wide == self._wide:
            return
        self._wide = wide
        for b, text in self.tool_btns:
            b.config(text=self._tool_text(text, wide), font=(UI, 10, "bold") if wide else (UI, 14, "bold"))
        self.fs_btn.config(text="⛶ Full screen  F11" if wide else "⛶")
        if wide:
            self.sb_keys.pack(side="right")
        else:
            self.sb_keys.pack_forget()

    def toggle_fullscreen(self, _e=None):
        self._fs = not self._fs
        try:
            self.root.attributes("-fullscreen", self._fs)
        except tk.TclError:
            self._fs = False

    def exit_fullscreen(self, _e=None):
        if self._fs:
            self._fs = False
            self.root.attributes("-fullscreen", False)

    def on_resize(self, e):
        """Canvas changed size: zoom the automaton so it always fills the available area."""
        self.cw, self.ch = max(e.width, 200), max(e.height, 150)
        self.sc = max(0.7, min(self.cw / self.W, self.ch / self.H))
        self.lw, self.lh = self.cw / self.sc, self.ch / self.sc
        self.status.config(wraplength=self.cw)
        if self._auto_center:
            self.center_view()
        self.draw()

    def center_view(self):
        if not self.states:
            return
        xs = [x for x, _ in self.states.values()]
        ys = [y for _, y in self.states.values()]
        dx = (self.lw - (min(xs) + max(xs))) / 2
        dy = (self.lh - (min(ys) + max(ys))) / 2
        self.states = {n: (x + dx, y + dy) for n, (x, y) in self.states.items()}

    def _key(self, fn):
        def handler(e):
            if isinstance(self.root.focus_get(), (ttk.Entry, ttk.Combobox, tk.Entry)):
                return
            fn()
        return handler

    def show_help(self):
        messagebox.showinfo("How to use", "HOW TO BUILD" + __doc__.split("HOW TO BUILD", 1)[1])

    def on_tool(self):
        self.canvas.config(cursor=CURSORS[self.tool.get()])
        self.update_status(HINTS[self.tool.get()])

    def on_mode(self):
        """User switched between DFA and NFA building mode."""
        if self.mode.get() == "DFA" and self.trans and classify(self.trans) != "DFA":
            messagebox.showwarning(
                "Not a DFA",
                "The current automaton has several moves on the same symbol from one state, "
                "so it cannot be switched to DFA mode.\n\n"
                "Fix those arrows, or press 'New blank DFA' and build a DFA from scratch.")
            self.mode.set("NFA")
        self.update_status()

    def dfa_conflict(self, s, d, syms):
        """Returns an error message if adding s --syms--> d would break the DFA rules."""
        for sym in syms:
            for (a, b), ss in self.trans.items():
                if a == s and b != d and sym in ss:
                    return (f"A DFA needs exactly one move from {s} on '{sym}', but {s} already "
                            f"goes to {b} on '{sym}'.\nSwitch Type to NFA for nondeterminism.")
        return None

    def update_status(self, hint=None):
        if hint is not None:
            self._hint = hint
        mode = self.mode.get()
        kind = classify(self.trans) if self.trans else mode
        extra = ""
        if mode == "DFA" and self.states:
            alpha = {x for v in self.trans.values() for x in v}
            miss = sum(1 for s in self.states for a in alpha
                       if not any(x == s and a in v for (x, _), v in self.trans.items()))
            if alpha:
                extra = " complete" if miss == 0 else f" incomplete ({miss} missing moves = reject)"
        warn = ""
        if self.states and self.initial is None:
            warn = "  ⚠ no initial state (use ▶ Set Initial)"
        elif self.states and not self.final:
            warn = "  ⚠ no final state (use ◎ Toggle Final)"
        self.status.config(text=f"Building: {mode}   [{kind}{extra}]{warn}   {len(self.states)} states, "
                                f"{len(self.trans)} arrows   |   {getattr(self, '_hint', '')}")

    # ---------------------------- model editing ----------------------------- #
    def edited(self):
        """Any change to the automaton invalidates the current run."""
        self._auto_center = False
        self.gen += 1
        self.busy = False
        self.pause()
        self.started = False
        self.frames, self.path, self.idx, self.timeline = [], None, 0, []
        self.canvas.delete("tok")
        self.update_status()
        self.refresh_tests()
        self.show()

    def new_name(self):
        i = 0
        while f"q{i}" in self.states:
            i += 1
        return f"q{i}"

    def add_state(self, x, y):
        if any(math.hypot(x - sx, y - sy) < 2 * R for sx, sy in self.states.values()):
            return
        n = self.new_name()
        self.states[n] = (min(max(x, R), self.lw - R), min(max(y, R + 20), self.lh - R))
        if self.initial is None:
            self.initial = n
        self.edited()

    def delete_state(self, s):
        self.states.pop(s, None)
        self.final.discard(s)
        if self.initial == s:
            self.initial = None
        self.trans = {k: v for k, v in self.trans.items() if s not in k}
        self.edited()

    def delete_edge(self, key):
        self.trans.pop(key, None)
        self.edited()

    def rename_state(self, s):
        new = simpledialog.askstring("Rename state", f"New name for {s}:", initialvalue=s, parent=self.root)
        if new is None:
            return
        new = new.strip()
        if not new or re.search(r"\s", new):
            messagebox.showwarning("Invalid name", "Name must be non-empty and contain no spaces.")
            return
        if new != s and new in self.states:
            messagebox.showwarning("Invalid name", f"A state called '{new}' already exists.")
            return
        ren = lambda x: new if x == s else x
        self.states = {ren(k): v for k, v in self.states.items()}
        self.final = {ren(x) for x in self.final}
        self.initial = ren(self.initial) if self.initial else None
        self.trans = {(ren(a), ren(b)): v for (a, b), v in self.trans.items()}
        self.edited()

    def toggle_final(self, s):
        self.final ^= {s}
        self.edited()

    def set_initial(self, s):
        self.initial = s
        self.edited()

    def edit_transition(self, s, d):
        cur = ",".join(sorted(self.trans.get((s, d), [])))
        ans = simpledialog.askstring(
            "Transition", f"Symbols for  {s} → {d}\n(single characters, comma separated, e.g. a,b)",
            initialvalue=cur, parent=self.root)
        if ans is None:
            return
        try:
            syms = parse_symbols(ans)
        except ValueError as ex:
            messagebox.showwarning("Invalid symbols", str(ex))
            return
        if self.mode.get() == "DFA":
            err = self.dfa_conflict(s, d, syms)
            if err:
                messagebox.showwarning("DFA rule", err)
                return
        self.trans[(s, d)] = syms
        self.edited()

    def clear_all(self):
        self.states, self.initial, self.final, self.trans, self.tests = {}, None, set(), {}, []
        self.entry.set("")
        self.edited()

    def new_automaton(self, kind):
        """Start a blank DFA / NFA, ready to draw."""
        self.mode.set(kind)
        self.ex_var.set("")
        self.clear_all()
        self.tool.set("state")
        self.on_tool()

    def load_example(self):
        ex = EXAMPLES[self.ex_var.get()]
        self.states = {k: tuple(v) for k, v in ex["states"].items()}
        self.initial, self.final = ex["initial"], set(ex["final"])
        self.mode.set("DFA" if self.ex_var.get().startswith("DFA") else "NFA")
        self.trans = {}
        for s, d, lab in ex["trans"]:
            self.trans.setdefault((s, d), set()).update(parse_symbols(lab))
        self.tests = list(ex["inputs"])
        self.entry.set(ex["inputs"][0])
        self.edited()
        self._auto_center = True
        self.center_view()
        self.load()

    # ------------------------------ test strings ----------------------------- #
    def result_of(self, w):
        if self.initial is None:
            return None
        fr, _ = Sim(self.initial, self.final, self.trans).frames(w)
        return fr[-1]["final"]

    def refresh_tests(self):
        self._refreshing = True
        for i in self.tree.get_children():
            self.tree.delete(i)
        for i, w in enumerate(self.tests):
            r = self.result_of(w)
            label = {"accept": "✔ accept", "reject": "✘ reject", None: "-"}[r]
            tag = {"accept": "acc", "reject": "rej", None: ""}[r]
            self.tree.insert("", "end", iid=str(i), values=(w if w else "(empty string)", label),
                             tags=(tag,) if tag else ())
        self.entry.config(values=self.tests)
        self._refreshing = False

    def on_test_select(self, _e=None):
        if self._refreshing:
            return
        sel = self.tree.selection()
        if sel:
            self.entry.set(self.tests[int(sel[0])])
            self.load()

    def add_test(self):
        w = self.entry.get().strip()
        if w not in self.tests:
            self.tests.append(w)
            self.refresh_tests()

    def remove_test(self):
        for iid in sorted((int(s) for s in self.tree.selection()), reverse=True):
            del self.tests[iid]
        self.refresh_tests()

    # ----------------------------- geometry --------------------------------- #
    def edge_points(self, s, d):
        """Returns (polyline points, label position) for the arrow s -> d."""
        x1, y1 = self.states[s]
        if s == d:
            cx, cy, r = x1, y1 - R - 12, 17
            pts = [(cx + r * math.cos(math.radians(a)), cy - r * math.sin(math.radians(a)))
                   for a in range(220, -41, -13)]
            return pts, (cx, cy - r - 11)
        x2, y2 = self.states[d]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        bend = 56 if (d, s) in self.trans else 0
        cx, cy = mx + nx * bend, my + ny * bend
        v1 = math.hypot(cx - x1, cy - y1) or 1
        v2 = math.hypot(cx - x2, cy - y2) or 1
        sx, sy = x1 + (cx - x1) / v1 * R, y1 + (cy - y1) / v1 * R
        ex, ey = x2 + (cx - x2) / v2 * R, y2 + (cy - y2) / v2 * R
        pts = []
        for i in range(25):
            t = i / 24
            pts.append(((1 - t) ** 2 * sx + 2 * (1 - t) * t * cx + t * t * ex,
                        (1 - t) ** 2 * sy + 2 * (1 - t) * t * cy + t * t * ey))
        bx, by = pts[12]
        off = 13
        return pts, (bx + nx * off, by + ny * off)

    def state_at(self, x, y):
        for n, (sx, sy) in self.states.items():
            if math.hypot(x - sx, y - sy) <= R:
                return n
        return None

    def edge_at(self, x, y):
        for key in self.trans:
            pts, lab = self.edge_points(*key)
            if math.hypot(x - lab[0], y - lab[1]) <= 12:
                return key
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                if seg_dist(x, y, ax, ay, bx, by) <= 7:
                    return key
        return None

    # ---------------------------- mouse handling ---------------------------- #
    def on_press(self, e):
        x, y = e.x / self.sc, e.y / self.sc
        t, s = self.tool.get(), self.state_at(x, y)
        if t == "select":
            if s:
                self.drag = s
                self.drag_off = (self.states[s][0] - x, self.states[s][1] - y)
        elif t == "state":
            if s is None:
                self.add_state(x, y)
        elif t == "trans":
            if s:
                self.link_src = s
        elif t == "initial":
            if s:
                self.set_initial(s)
        elif t == "final":
            if s:
                self.toggle_final(s)
        elif t == "delete":
            if s:
                self.delete_state(s)
            else:
                k = self.edge_at(x, y)
                if k:
                    self.delete_edge(k)

    def on_motion(self, e):
        x, y = e.x / self.sc, e.y / self.sc
        if self.tool.get() == "select" and self.drag:
            ox, oy = self.drag_off
            self.states[self.drag] = (min(max(x + ox, R), self.lw - R), min(max(y + oy, R), self.lh - R))
            self._auto_center = False
            self.draw()
        elif self.tool.get() == "trans" and self.link_src:
            self.canvas.delete("rubber")
            sx, sy = self.states[self.link_src]
            self.canvas.create_line(sx * self.sc, sy * self.sc, e.x, e.y, dash=(4, 3), fill=C_HI, width=2,
                                    arrow="last", tags="rubber")

    def on_release(self, e):
        self.canvas.delete("rubber")
        if self.tool.get() == "trans" and self.link_src:
            src, self.link_src = self.link_src, None
            dst = self.state_at(e.x / self.sc, e.y / self.sc)
            if dst:
                self.edit_transition(src, dst)
        self.drag = None

    def on_double(self, e):
        if self.tool.get() != "select":
            self.on_press(e)          # a quick second click is still a click (e.g. toggling final twice)
            return
        x, y = e.x / self.sc, e.y / self.sc
        if self.state_at(x, y):
            self.on_press(e)          # quick press on a state still starts a drag
            return
        k = self.edge_at(x, y)
        if k:
            self.edit_transition(*k)

    def on_right(self, e):
        x, y = e.x / self.sc, e.y / self.sc
        s = self.state_at(x, y)
        m = tk.Menu(self.root, tearoff=0)
        if s:
            m.add_command(label="Set as initial", command=lambda: self.set_initial(s))
            m.add_command(label="Unmark final" if s in self.final else "Mark as final",
                          command=lambda: self.toggle_final(s))
            m.add_command(label="Rename…", command=lambda: self.rename_state(s))
            m.add_separator()
            m.add_command(label="Delete state", command=lambda: self.delete_state(s))
        else:
            k = self.edge_at(x, y)
            if not k:
                return
            m.add_command(label="Edit symbols…", command=lambda: self.edit_transition(*k))
            m.add_command(label="Delete arrow", command=lambda: self.delete_edge(k))
        m.tk_popup(e.x_root, e.y_root)

    # ------------------------- running / animation -------------------------- #
    def cur_frame(self):
        return self.frames[self.idx] if (self.started and self.frames) else None

    def load(self):
        self.pause()
        if self.initial is None:
            messagebox.showwarning("No initial state",
                                   "Set an initial state first (use the ▶ Set Initial tool and click a state).")
            return False
        if not self.final:
            messagebox.showinfo("No final state",
                                "This automaton has no final state, so every string will be rejected.\n"
                                "Use the ◎ Toggle Final tool and click a state to mark it final.")
        self.gen += 1
        self.busy = False
        self.canvas.delete("tok")
        self.word = self.entry.get().strip()
        sim = Sim(self.initial, self.final, self.trans)
        self.frames, self.path = sim.frames(self.word)
        self.timeline = sim.timeline
        self.idx, self.started = 0, True
        self.show()
        return True

    def reset(self):
        self.pause()
        if self.ensure_loaded():
            self.gen += 1
            self.busy = False
            self.canvas.delete("tok")
            self.idx = 0
            self.show()

    def pause(self):
        self.playing = False
        self.play_btn.config(text="▶ Play")

    def ensure_loaded(self):
        return self.started or self.load()

    def manual_step(self):
        self.pause()
        if self.ensure_loaded():
            self.step()

    def step(self, done=None):
        if self.busy or not self.frames:
            return
        if self.idx >= len(self.frames) - 1:
            self.pause()
            return
        nxt = self.idx + 1
        f = self.frames[nxt]
        edges = [] if f["final"] else sorted(f["edges"])
        self.busy = True
        self._animate(edges, 0, self.gen, lambda: self._finish(nxt, done, self.gen))

    def _animate(self, edges, k, gen, cb):
        N = 14
        if gen != self.gen:
            return
        self.canvas.delete("tok")
        if k > N or not edges:
            cb()
            return
        t = k / N
        for key in edges:
            pts, _ = self.edge_points(*key)
            x, y = pts[min(len(pts) - 1, int(t * (len(pts) - 1)))]
            x, y, rr = x * self.sc, y * self.sc, 8 * min(self.sc, 2)
            self.canvas.create_oval(x - rr, y - rr, x + rr, y + rr, fill=C_HI, outline="white",
                                    width=2, tags="tok")
        self.root.after(max(8, 58 - 5 * self.speed.get()), lambda: self._animate(edges, k + 1, gen, cb))

    def _finish(self, nxt, done, gen):
        if gen != self.gen:
            return
        self.busy = False
        self.idx = nxt
        self.show()
        if self.frames[nxt]["final"]:
            self.pause()
        elif done:
            done()

    def back(self):
        self.pause()
        if self.busy or not self.started:
            return
        if self.idx > 0:
            self.idx -= 1
            self.show()

    def toggle_play(self):
        if self.playing:
            self.pause()
            return
        if not self.started or self.idx >= len(self.frames) - 1:
            if not self.load():
                return
        self.playing = True
        self.play_btn.config(text="⏸ Pause")
        self._play_next()

    def _play_next(self):
        if not self.playing:
            return
        if self.busy:
            self.root.after(80, self._play_next)
            return
        pause_ms = 950 - 85 * self.speed.get()
        self.step(done=lambda: self.root.after(pause_ms, self._play_next) if self.playing else None)

    def fast_run(self):
        self.pause()
        if self.ensure_loaded():
            self.gen += 1
            self.busy = False
            self.canvas.delete("tok")
            self.idx = len(self.frames) - 1
            self.show()

    # ------------------------------- drawing -------------------------------- #
    def show(self):
        self.draw()
        self.draw_tape()
        self.draw_timeline()
        self.update_branches()
        self.update_verdict()
        self.update_history()

    def history_lines(self, upto=None):
        """Plain-text history: [(text, tag)] for steps 0..upto (default: current step)."""
        f0 = self.cur_frame()
        if not f0:
            return []
        upto = self.idx if upto is None else upto
        out = []
        for k in range(upto + 1):
            f = self.frames[k]
            if k == 0:
                out.append((f"Step 0   start                 {fmt(f['states'])}", ""))
                continue
            if f["final"] == "accept":
                out.append((f"RESULT   ✔ ACCEPT  -  {f['reason']}", "ok"))
                if self.path is not None:
                    out.append((f"         path: {self.path_text()}", "ok"))
            elif f["final"] == "reject":
                out.append((f"RESULT   ✘ REJECT  -  {f['reason']}", "bad"))
            else:
                c = self.word[f["pos"] - 1]
                moves = "   ".join(f"{a} -{c}-> {b}" for a, b in sorted(f["edges"]))
                line = f"Step {k}   read '{c}'   {moves}   =>  {fmt(f['states'])}"
                if f["dead"]:
                    line += "   (died: " + ", ".join(sorted({a for a, _ in f["dead"]})) + ")"
                out.append((line, ""))
        return out

    def update_history(self):
        t = self.hist
        t.config(state="normal")
        t.delete("1.0", "end")
        lines = self.history_lines()
        if not lines:
            t.insert("end", "Load a string and step through it - every transition is written here.", "dim")
        for i, (txt, tag) in enumerate(lines):
            tags = tuple(x for x in (tag, "cur" if i == len(lines) - 1 else "") if x)
            t.insert("end", txt + "\n", tags)
        t.see("end")
        t.config(state="disabled")

    def copy_history(self):
        if not self.cur_frame():
            return
        text = "\n".join(tx for tx, _ in self.history_lines(len(self.frames) - 1))
        self.root.clipboard_clear()
        self.root.clipboard_append(f"Input: {self.word if self.word else '(empty)'}\n" + text)

    def path_text(self):
        if not self.path:
            return f"{self.initial}  (empty string)"
        out = self.path[0][0]
        for s, sym, d in self.path:
            out += f" -{sym}-> {d}"
        return out

    def set_verdict(self, kind, title, sub, step):
        bg, fg = VERDICT[kind]
        self.vframe.config(bg=bg)
        self.v_title.config(text=title, bg=bg, fg=fg)
        self.v_step.config(text=step, bg=bg, fg=fg)
        self.v_sub.config(text=sub, bg=bg, fg=fg)

    def update_verdict(self):
        f = self.cur_frame()
        if not f:
            self.set_verdict("idle", "READY",
                             "Build or pick an automaton, type a string, then press Load, Step or Play.", "")
            return
        step = f"STEP {self.idx + 1} OF {len(self.frames)}"
        if f["final"] == "accept":
            self.set_verdict("ok", "✔ ACCEPTED", f["reason"] + "\nPath: " + self.path_text(), step)
        elif f["final"] == "reject":
            self.set_verdict("bad", "✘ REJECTED", f["reason"], step)
        else:
            self.set_verdict("run", "RUNNING…", f["msg"], step)

    def update_branches(self):
        t = self.branch_txt
        t.config(state="normal")
        t.delete("1.0", "end")
        f = self.cur_frame()
        if not f:
            self.branch_head.config(text="BRANCHES  (parallel computations)")
            t.insert("end", "Run a string to see every branch of the\ncomputation: alive, died or accepted.", "dim")
        else:
            alive, dead = sorted(f["alive"]), f["dead"]
            head = f"BRANCHES  -  {len(alive)} alive"
            if dead:
                head += f",  {len(dead)} died on this step"
            self.branch_head.config(text=head)
            rem = self.word[f["pos"]:] if not f["final"] else ""
            for s in alive:
                if f["final"]:
                    if s in self.final:
                        t.insert("end", f" ✔ {s:<5} final state -> ACCEPT \n", "acc")
                    else:
                        t.insert("end", f" ✘ {s:<5} not a final state\n", "nofinal")
                else:
                    t.insert("end", f" ● {s:<5} still reading: {rem if rem else '(end)'}\n", "alive")
            for s, sym in dead:
                t.insert("end", f" ✖ {s:<5} died: no move on '{sym}'\n", "dead")
            if not alive and not dead:
                t.insert("end", " (no branches)", "dim")
        t.config(state="disabled")

    def draw(self):
        c = self.canvas
        c.delete("all")
        sc, cw, ch = self.sc, self.cw, self.ch
        k = min(sc, 2.2)                                   # scale for fonts / line widths
        fs = lambda n: max(7, int(round(n * k)))
        Rs = R * sc
        f = self.cur_frame()
        final = f["final"] if f else None
        active = f["states"] if f else set()
        hedges = f["edges"] if f else set()
        hi = C_HI_OK if final == "accept" else (C_HI_BAD if final == "reject" else C_HI)
        c.config(bg=TINT_OK if final == "accept" else (TINT_BAD if final == "reject" else C_BG),
                 highlightbackground=hi if final else BORDER)

        g = 40 * sc                                        # faint design-grid, like a drawing board
        if g >= 16:
            gc = GRID[final]
            x = g
            while x < cw:
                c.create_line(x, 0, x, ch, fill=gc)
                x += g
            y = g
            while y < ch:
                c.create_line(0, y, cw, y, fill=gc)
                y += g

        for (s, d), syms in self.trans.items():
            pts, lab = self.edge_points(s, d)
            on = (s, d) in hedges
            col, wd = (hi, 3.5 * k) if on else (C_EDGE, 1.7 * k)
            c.create_line(*[v * sc for p in pts for v in p], arrow="last", fill=col, width=wd,
                          arrowshape=(11 * k, 13 * k, 5 * k))
            text = ",".join(sorted(syms))
            tid = c.create_text(lab[0] * sc, lab[1] * sc, text=text, font=(UI, fs(12), "bold"),
                                fill=hi if on else C_LABEL)
            bb = c.bbox(tid)
            bg = c.create_rectangle(bb[0] - 2, bb[1], bb[2] + 2, bb[3],
                                    fill=c.cget("bg"), outline="")
            c.tag_lower(bg, tid)

        for n, (lx, ly) in self.states.items():
            x, y = lx * sc, ly * sc
            on = n in active
            if on:
                fill = C_ACCEPT if final == "accept" else (C_REJECT if final == "reject" else C_ACTIVE)
                if final:   # glow ring so the verdict states are impossible to miss
                    g = Rs + 7 * k
                    c.create_oval(x - g, y - g, x + g, y + g, outline=hi, width=3 * k)
            else:
                fill = C_STATE
            c.create_oval(x - Rs, y - Rs, x + Rs, y + Rs, fill=fill,
                          outline=hi if on else "#212529", width=(3 if on else 2) * k)
            if n in self.final:
                i = 5 * k
                c.create_oval(x - Rs + i, y - Rs + i, x + Rs - i, y + Rs - i, outline="#212529", width=1.5 * k)
            c.create_text(x, y, text=n, font=(UI, fs(12), "bold"))
            if n == self.initial:
                c.create_polygon(x - Rs, y, x - Rs - 26 * k, y - 16 * k, x - Rs - 26 * k, y + 16 * k,
                                 fill="white", outline="#212529", width=2 * k)

        if not self.states:
            c.create_text(cw / 2, ch / 2,
                          text=("BUILD YOUR OWN  (or pick an example above)\n\n"
                                "1.  ◯ Add State  -  click here to place states\n"
                                "2.  ▶ Set Initial  -  click the start state\n"
                                "3.  ◎ Toggle Final  -  click the accepting state(s)\n"
                                "4.  → Add Transition  -  drag from a state to another,\n"
                                "      then type the symbol(s), e.g.  a  or  a,b\n"
                                "5.  Type a string below and press  Load / Step / Play"),
                          fill="#868e96", font=(UI, fs(12)), justify="left")
        if cw > 560:   # legend (hidden on small windows so it never covers the automaton)
            c.create_text(cw - 8, 8, anchor="ne", font=(UI, max(8, fs(8))), fill="#868e96",
                          text="yellow = active state   double ring = final   triangle = initial")
        if final:   # big verdict badge in the corner of the automaton itself
            word = "✔  ACCEPTED" if final == "accept" else "✘  REJECTED"
            bw, bh = min(250 * k, cw - 28), 58 * k
            x2, y2 = cw - 14, ch - 14
            c.create_rectangle(x2 - bw, y2 - bh, x2, y2, fill=hi, outline="")
            c.create_text(x2 - bw / 2, y2 - bh / 2, text=word, fill="white", font=(UI, fs(26), "bold"))

    def draw_tape(self):
        t = self.tape
        t.delete("all")
        f = self.cur_frame()
        tw = t.winfo_width()
        if tw < 50:
            tw = self.W
        if not f:
            t.create_text(tw / 2, 36, text="(load a string to see the tape)", fill="#adb5bd", font=(UI, 10))
            return
        w = self.word
        if not w:
            t.create_text(tw / 2, 36, text="(empty input string)", fill="#495057", font=(UI, 11))
            return
        cell = min(64, (tw - 40) / len(w))
        h = min(cell, 48)
        y0 = 20
        fsz = int(max(11, min(24, h * 0.42)))
        x0 = (tw - cell * len(w)) / 2
        for i, ch in enumerate(w):
            x = x0 + i * cell
            if i < f["pos"]:
                fill = "#d0ebff"
            elif i == f["pos"] and f["final"] is None:
                fill = C_ACTIVE
            else:
                fill = "#ffffff"
            if f["final"] == "reject" and i == f["pos"] and f["pos"] < len(w):
                fill = C_REJECT
            t.create_rectangle(x, y0, x + cell, y0 + h, fill=fill, outline="#343a40", width=1.5)
            t.create_text(x + cell / 2, y0 + h / 2, text=ch, font=(MONO, fsz, "bold"))
        if f["final"] is None and f["pos"] < len(w):
            mx = x0 + f["pos"] * cell + cell / 2
            t.create_polygon(mx - 7, 6, mx + 7, 6, mx, y0 - 1, fill=C_HI)

    def draw_timeline(self):
        c = self.tl
        c.delete("all")
        names = list(self.states)
        f = self.cur_frame()
        tw = c.winfo_width()
        if tw < 50:
            tw = self.RW
        if not f or not names:
            if int(c.cget("height")) != 64:
                c.config(height=64)
            c.create_text(tw / 2, 32, text="The timeline fills in as you run a string",
                          fill="#adb5bd", font=(UI, 10))
            return
        n = len(self.word) + 1
        left, top = 52, 22
        cw = min(60, (tw - left - 10) / n)
        ch = min(26, max(12, 120 / len(names)))
        hh = int(top + ch * len(names) + 10)
        if int(c.cget("height")) != hh:
            c.config(height=hh)
        col, fin = f["col"], f["final"]
        for j in range(n):
            x = left + j * cw
            c.create_text(x + cw / 2, 11, text="•" if j == 0 else self.word[j - 1],
                          font=(MONO, 11, "bold"), fill="#495057" if j <= col else "#ced4da")
        for r, name in enumerate(names):
            y = top + r * ch
            c.create_text(left - 6, y + ch / 2, anchor="e", font=(UI, 9, "bold"),
                          text=name + ("◎" if name in self.final else ""))
            for j in range(n):
                x = left + j * cw
                on = j <= col and j < len(self.timeline) and name in self.timeline[j]
                fill = C_ACTIVE if on else (C_STATE if j <= col else "#ffffff")
                if on and j == col and fin == "accept" and name in self.final:
                    fill = C_ACCEPT
                elif on and j == col and fin == "reject":
                    fill = C_REJECT
                c.create_rectangle(x + 1, y + 1, x + cw - 1, y + ch - 1, fill=fill, outline="#dee2e6")
        height = ch * len(names)
        x = left + col * cw
        edge = C_HI_OK if fin == "accept" else (C_HI_BAD if fin == "reject" else C_HI)
        if fin == "reject" and col < len(self.timeline) and not self.timeline[col]:
            c.create_text(x + cw / 2, top + height / 2, text="✘", fill=C_HI_BAD, font=(UI, 16, "bold"))
        c.create_rectangle(x, top, x + cw, top + height, outline=edge, width=2.5)


if __name__ == "__main__":
    try:                                       # crisp text on high-DPI Windows screens
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()
