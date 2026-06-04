#!/usr/bin/env python3
"""
番茄钟 (Pomodoro Timer) — 桌面番茄工作法计时器
默认：25分钟工作 / 5分钟短休息 / 15分钟长休息（每4轮）
配色灵感来自 Google Material Design
"""

import tkinter as tk
from tkinter import messagebox
import winsound
import time
import threading

# ── 配置常量 ──────────────────────────────────────────
WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
POMODOROS_BEFORE_LONG_BREAK = 4

# ── 配色方案 ──────────────────────────────────────────
BLUE = "#4385F5"
GREEN = "#35A954"
YELLOW = "#FDBD06"
PINK = "#FF7EB2"
DARK_BLUE = "#2B6FD4"
DARK_GREEN = "#2D9248"
DARK_YELLOW = "#D4A005"

BG_WARM = "#EDE8DC"
BG_CARD = "#FFFFFF"
BG_INPUT = "#F8F7F4"
BG_BOTTOM = "#E1ECC7"

TEXT_PRIMARY = "#333333"
TEXT_SECONDARY = "#8C8C8C"
TEXT_WHITE = "#FFFFFF"

BORDER_LIGHT = "#E0DCD0"
DOT_INACTIVE = "#E0DCD0"
DOT_COLORS = [BLUE, GREEN, YELLOW, PINK]

# ── 字体 ──────────────────────────────────────────────
FONT_TIMER = ("Segoe UI", 64, "bold")
FONT_MODE = ("Microsoft YaHei UI", 14, "bold")
FONT_BUTTON = ("Microsoft YaHei UI", 12, "bold")
FONT_LABEL = ("Microsoft YaHei UI", 9)
FONT_STAT_NUM = ("Segoe UI", 20, "bold")
FONT_TITLE = ("Microsoft YaHei UI", 16, "bold")
FONT_TASK = ("Microsoft YaHei UI", 11)

# ── 模式配置 ──────────────────────────────────────────
MODE_CONFIG = {
    "work": {
        "emoji": "🍅", "label": "工作中", "color": BLUE,
        "sub_fmt": "第 {count} 个番茄 · 目标 {mins} 分钟",
    },
    "short_break": {
        "emoji": "☕", "label": "短休息", "color": GREEN,
        "sub_fmt": "休息 {mins} 分钟 · 放松眼睛",
        "notify": f"☕ 休息 {SHORT_BREAK_MIN} 分钟，放松一下！",
    },
    "long_break": {
        "emoji": "🌴", "label": "长休息", "color": YELLOW,
        "sub_fmt": "休息 {mins} 分钟 · 站起来走走",
        "notify": f"🎉 太棒了！享受 {LONG_BREAK_MIN} 分钟长休息吧～",
    },
}

# 按钮颜色映射（紧凑）
BTN_COLOR = {
    "work": (BLUE, DARK_BLUE),
    "short_break": (GREEN, DARK_GREEN),
    "long_break": (YELLOW, DARK_YELLOW),
}

PLACEHOLDER_TEXT = "✏️  点击输入当前任务..."

# ── 卡片创建工厂 ──────────────────────────────────────
def _make_card(parent, bg=BG_CARD, **pack_kw):
    """创建带边框的白色卡片 Frame"""
    card = tk.Frame(parent, bg=bg,
                    highlightbackground=BORDER_LIGHT, highlightthickness=1)
    card.pack(**pack_kw)
    return card


def _make_btn(parent, text, command, *, font=FONT_BUTTON, bg=BG_CARD,
              fg=TEXT_PRIMARY, active_bg="#F0ECE4", active_fg=TEXT_PRIMARY,
              **pack_kw):
    """创建扁平按钮"""
    btn = tk.Button(parent, text=text, command=command,
                    font=font, bg=bg, fg=fg,
                    activebackground=active_bg, activeforeground=active_fg,
                    relief=tk.FLAT, bd=0, padx=12, pady=8,
                    highlightbackground=BORDER_LIGHT, highlightthickness=1,
                    cursor="hand2")
    btn.pack(**pack_kw)
    return btn


class PomodoroTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("番茄钟")
        self.root.geometry("440x720")
        self.root.configure(bg=BG_WARM)
        self.root.resizable(True, True)
        self.root.minsize(380, 620)

        # ── 状态变量 ──────────────────────────────
        self.is_running = False
        self._pause_event = threading.Event()
        self._pause_event.set()                     # 非暂停状态
        self.work_min = WORK_MIN
        self.remaining_seconds = WORK_MIN * 60
        self.current_mode = "work"
        self.completed_pomodoros = 0
        self.timer_thread = None
        self.always_on_top = tk.BooleanVar(value=False)
        self.current_task = tk.StringVar(value="")
        self.today_pomodoros = 0
        self.total_focus_seconds = 0

        # ── 构建 UI ───────────────────────────────
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ═══════════════════════════════════════════════════
    #  UI 构建
    # ═══════════════════════════════════════════════════
    def _build_ui(self):
        self._build_header()

        main_frame = tk.Frame(self.root, bg=BG_WARM)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 0))

        self._build_stat_cards(main_frame)
        self._build_task_input(main_frame)
        self._build_timer_card(main_frame)
        self._build_progress(main_frame)
        self._build_buttons(main_frame)
        self._build_bottom_bar()

    def _build_header(self):
        header = tk.Frame(self.root, bg=BG_WARM, height=48)
        header.pack(fill=tk.X, padx=20, pady=(14, 6))
        header.pack_propagate(False)

        tk.Label(header, text="🍅 番茄钟",
                 font=FONT_TITLE, fg=TEXT_PRIMARY, bg=BG_WARM
                 ).pack(side=tk.LEFT, pady=(4, 0))

        top_btn = tk.Button(
            header, text="📌 置顶", command=self._toggle_always_on_top,
            font=("Microsoft YaHei UI", 9), fg=TEXT_SECONDARY, bg=BG_WARM,
            activebackground=BG_WARM, activeforeground=BLUE,
            relief=tk.FLAT, bd=0, padx=6, pady=2, cursor="hand2"
        )
        top_btn.pack(side=tk.RIGHT, pady=(4, 0))
        top_btn.bind("<Enter>", lambda e: top_btn.config(fg=BLUE))
        top_btn.bind("<Leave>", lambda e: top_btn.config(fg=TEXT_SECONDARY))

    def _build_stat_cards(self, parent):
        cards_frame = tk.Frame(parent, bg=BG_WARM)
        cards_frame.pack(fill=tk.X, pady=(0, 12))
        self.stat_cards = {}

        card_data = [
            ("today", "今日番茄", "0", BLUE, "🍅"),
            ("focus", "专注分钟", "0", GREEN, "⏱"),
            ("break_t", "休息次数", "0", YELLOW, "☕"),
            ("cycle", "当前轮次", "1", PINK, "🔄"),
        ]
        for key, label, value, color, icon in card_data:
            card = tk.Frame(cards_frame, bg=BG_CARD,
                            highlightbackground=BORDER_LIGHT, highlightthickness=1)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=3)

            tk.Frame(card, bg=color, height=3).pack(fill=tk.X)

            inner = tk.Frame(card, bg=BG_CARD)
            inner.pack(fill=tk.BOTH, expand=True, padx=8, pady=(6, 8))

            num_label = tk.Label(inner, text=value,
                                 font=FONT_STAT_NUM, fg=color, bg=BG_CARD)
            num_label.pack(anchor="w")

            tk.Label(inner, text=f"{icon} {label}",
                     font=FONT_LABEL, fg=TEXT_SECONDARY, bg=BG_CARD
                     ).pack(anchor="w", pady=(2, 0))

            self.stat_cards[key] = num_label

    def _build_task_input(self, parent):
        input_card = _make_card(parent, bg=BG_INPUT,
                                fill=tk.X, pady=(0, 12))

        self.task_entry = tk.Entry(
            input_card, textvariable=self.current_task,
            font=FONT_TASK, bg=BG_INPUT, fg=TEXT_SECONDARY,
            insertbackground=BLUE, relief=tk.FLAT, bd=10, highlightthickness=0
        )
        self.task_entry.pack(fill=tk.X)
        self.task_entry.insert(0, PLACEHOLDER_TEXT)
        self.task_entry.bind("<FocusIn>", self._on_task_focus_in)
        self.task_entry.bind("<FocusOut>", self._on_task_focus_out)

    def _build_timer_card(self, parent):
        self.timer_card = _make_card(parent, fill=tk.X, pady=(0, 12))

        # 模式胶囊
        mode_frame = tk.Frame(self.timer_card, bg=BG_CARD)
        mode_frame.pack(pady=(20, 6))

        self.mode_badge = tk.Frame(mode_frame, bg=BLUE, padx=1, pady=1)
        self.mode_badge.pack()
        self.mode_badge_inner = tk.Frame(self.mode_badge, bg=BLUE)
        self.mode_badge_inner.pack(padx=16, pady=4)

        self.mode_label = tk.Label(
            self.mode_badge_inner, text="🍅 工作中",
            font=FONT_MODE, fg=TEXT_WHITE, bg=BLUE
        )
        self.mode_label.pack()

        # 时间
        self.timer_label = tk.Label(
            self.timer_card, text=self._format_time(self.remaining_seconds),
            font=FONT_TIMER, fg=TEXT_PRIMARY, bg=BG_CARD
        )
        self.timer_label.pack(pady=(6, 4))

        # 副标题
        self.timer_sub_label = tk.Label(
            self.timer_card, text="第 1 个番茄 · 目标 25 分钟",
            font=FONT_LABEL, fg=TEXT_SECONDARY, bg=BG_CARD
        )
        self.timer_sub_label.pack(pady=(0, 20))

    def _build_progress(self, parent):
        prog_frame = tk.Frame(parent, bg=BG_WARM)
        prog_frame.pack(fill=tk.X, pady=(0, 12))

        dots_container = tk.Frame(prog_frame, bg=BG_WARM)
        dots_container.pack()

        self.dot_labels = []
        for _ in range(POMODOROS_BEFORE_LONG_BREAK):
            dot = tk.Label(dots_container, text="●", font=("Segoe UI", 16),
                           fg=DOT_INACTIVE, bg=BG_WARM)
            dot.pack(side=tk.LEFT, padx=8)
            self.dot_labels.append(dot)

        self.stats_label = tk.Label(
            prog_frame, text="已完成 0 个番茄  |  共专注 0 分钟",
            font=FONT_LABEL, fg=TEXT_SECONDARY, bg=BG_WARM
        )
        self.stats_label.pack(pady=(8, 0))

    def _build_buttons(self, parent):
        btn_frame = tk.Frame(parent, bg=BG_WARM)
        btn_frame.pack(fill=tk.X, pady=(0, 12))

        self.start_btn = tk.Button(
            btn_frame, text="▶  开始专注", command=self.toggle_start_pause,
            font=FONT_BUTTON, bg=BLUE, fg=TEXT_WHITE,
            activebackground=DARK_BLUE, activeforeground=TEXT_WHITE,
            relief=tk.FLAT, bd=0, padx=16, pady=12, cursor="hand2"
        )
        self.start_btn.pack(fill=tk.X, pady=(0, 8))

        sub_btn_frame = tk.Frame(btn_frame, bg=BG_WARM)
        sub_btn_frame.pack(fill=tk.X)

        _make_btn(sub_btn_frame, "↺ 重置", self.reset,
                  side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        _make_btn(sub_btn_frame, "⏭ 跳过", self.skip,
                  side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

    def _build_bottom_bar(self):
        bottom = tk.Frame(self.root, bg=BG_BOTTOM, height=56)
        bottom.pack(fill=tk.X, side=tk.BOTTOM)
        bottom.pack_propagate(False)

        bottom_inner = tk.Frame(bottom, bg=BG_BOTTOM)
        bottom_inner.pack(expand=True)

        tk.Label(bottom_inner, text="⏱ 时长",
                 font=("Microsoft YaHei UI", 10),
                 fg=TEXT_PRIMARY, bg=BG_BOTTOM
                 ).pack(side=tk.LEFT, padx=(0, 10))

        presets = [("15分", 15), ("25分", 25), ("30分", 30), ("45分", 45)]
        self.preset_buttons = []
        for text, mins in presets:
            is_active = (mins == WORK_MIN)
            btn = tk.Button(
                bottom_inner, text=text,
                command=lambda m=mins: self.set_work_duration(m),
                font=("Microsoft YaHei UI", 10),
                fg=TEXT_WHITE if is_active else TEXT_PRIMARY,
                bg=BLUE if is_active else BG_CARD,
                activebackground=DARK_BLUE if is_active else "#F0ECE4",
                activeforeground=TEXT_WHITE if is_active else BLUE,
                relief=tk.FLAT, bd=0, padx=14, pady=6,
                highlightbackground=BORDER_LIGHT, highlightthickness=1,
                cursor="hand2"
            )
            btn.pack(side=tk.LEFT, padx=3)
            self.preset_buttons.append((btn, mins))

    # ═══════════════════════════════════════════════════
    #  任务输入处理
    # ═══════════════════════════════════════════════════
    def _on_task_focus_in(self, event):
        if self.task_entry.get() == PLACEHOLDER_TEXT:
            self.task_entry.delete(0, tk.END)
            self.task_entry.config(fg=TEXT_PRIMARY)

    def _on_task_focus_out(self, event):
        if not self.task_entry.get().strip():
            self.task_entry.insert(0, PLACEHOLDER_TEXT)
            self.task_entry.config(fg=TEXT_SECONDARY)

    # ═══════════════════════════════════════════════════
    #  核心计时逻辑
    # ═══════════════════════════════════════════════════
    def toggle_start_pause(self):
        if not self.is_running:
            self.is_running = True
            self._pause_event.set()
            self._set_start_btn("⏸  暂停", mode_colors=True)
            self.timer_thread = threading.Thread(target=self._countdown, daemon=True)
            self.timer_thread.start()
        elif self._pause_event.is_set():
            self._pause_event.clear()
            self._set_start_btn("▶  继续")
        else:
            self._pause_event.set()
            self._set_start_btn("⏸  暂停", mode_colors=True)

    def _set_start_btn(self, text, *, mode_colors=False):
        if mode_colors:
            bg, abg = BTN_COLOR.get(self.current_mode, (BLUE, DARK_BLUE))
        else:
            bg, abg = BLUE, DARK_BLUE
        self.start_btn.config(text=text, bg=bg, fg=TEXT_WHITE,
                              activebackground=abg, activeforeground=TEXT_WHITE)

    def _countdown(self):
        while self.is_running and self.remaining_seconds > 0:
            if self._pause_event.wait(timeout=1):
                self.remaining_seconds -= 1
                self.root.after(0, self._update_timer_display)
            # wait() returns False on timeout → paused; loop again

        if self.is_running and self.remaining_seconds <= 0:
            self.is_running = False
            self.root.after(0, self._on_timer_finish)

    def _on_timer_finish(self):
        threading.Thread(target=self._play_sound, daemon=True).start()
        self._set_start_btn("▶  开始专注")

        if self.current_mode == "work":
            self.completed_pomodoros += 1
            self.today_pomodoros += 1
            self.total_focus_seconds += self.work_min * 60
            self._update_dots()
            self._update_stat_cards()

            if self.completed_pomodoros % POMODOROS_BEFORE_LONG_BREAK == 0:
                self._switch_mode("long_break")
            else:
                self._switch_mode("short_break")
            self._deferred_notify(
                MODE_CONFIG[self.current_mode].get("notify",
                    f"🍅 休息结束，继续加油！"))
        else:
            self._switch_mode("work")
            self._deferred_notify("🍅 休息结束，继续加油！")

    def reset(self):
        self.is_running = False
        self._pause_event.set()
        self._reset_timer()
        self._set_start_btn("▶  开始专注")
        self._update_timer_display()

    def skip(self):
        msg = ("确定要跳过当前工作时间吗？\n（不会计入番茄数）"
               if self.current_mode == "work"
               else "确定要跳过当前休息时间吗？")
        if not messagebox.askyesno("跳过确认", msg):
            return
        self.is_running = False
        self._pause_event.set()
        self._set_start_btn("▶  开始专注")
        if self.current_mode == "work":
            self._switch_mode(
                "long_break" if self._next_break_is_long(before_increment=True)
                else "short_break")
        else:
            self._switch_mode("work")

    # ═══════════════════════════════════════════════════
    #  模式切换
    # ═══════════════════════════════════════════════════
    def _mode_minutes(self, mode=None):
        """获取模式的分钟数"""
        if mode is None:
            mode = self.current_mode
        if mode == "work":
            return self.work_min
        elif mode == "short_break":
            return SHORT_BREAK_MIN
        else:
            return LONG_BREAK_MIN

    def _reset_timer(self):
        self.remaining_seconds = self._mode_minutes() * 60

    def _switch_mode(self, mode):
        """统一模式切换"""
        cfg = MODE_CONFIG[mode]
        self.current_mode = mode
        self.remaining_seconds = self._mode_minutes(mode) * 60
        color = cfg["color"]

        # 更新徽章（一次 .config 调用）
        self.mode_label.config(text=f"{cfg['emoji']} {cfg['label']}", bg=color)
        self.mode_badge.config(bg=color)
        self.mode_badge_inner.config(bg=color)

        # 更新副标题
        minutes = self._mode_minutes(mode)
        count = self.completed_pomodoros + 1
        sub_text = cfg["sub_fmt"].format(count=count, mins=minutes)
        self.timer_sub_label.config(text=sub_text)

        if mode != "work":
            self._update_dots()
        self._set_start_btn("▶  开始专注")
        self._update_timer_display()

    def _set_badge_color(self, color):
        """修改胶囊颜色"""
        self.mode_badge.config(bg=color)
        self.mode_badge_inner.config(bg=color)
        self.mode_label.config(bg=color)

    def set_work_duration(self, minutes):
        if self.is_running:
            if not messagebox.askyesno("确认", "计时器正在运行，确定要重置并修改时长吗？"):
                return
        self.work_min = minutes
        self.is_running = False
        self._pause_event.set()
        self._set_start_btn("▶  开始专注")
        if self.current_mode == "work":
            self.remaining_seconds = self.work_min * 60
        self.timer_sub_label.config(
            text=f"第 {self.completed_pomodoros + 1} 个番茄 · 目标 {self.work_min} 分钟"
        )
        self._update_timer_display()
        self._update_preset_highlight()

    def _next_break_is_long(self, *, before_increment=False):
        """判断下一个休息是否为长休息。
        before_increment=True: 用于 skip() 中，计数尚未+1；
        before_increment=False: 用于 _on_timer_finish 中，计数已+1。"""
        offset = 1 if before_increment else 0
        return (self.completed_pomodoros + offset) % POMODOROS_BEFORE_LONG_BREAK == 0

    def _update_preset_highlight(self):
        for btn, mins in self.preset_buttons:
            active = (mins == self.work_min)
            btn.config(
                bg=BLUE if active else BG_CARD,
                fg=TEXT_WHITE if active else TEXT_PRIMARY,
                activebackground=DARK_BLUE if active else "#F0ECE4",
                activeforeground=TEXT_WHITE if active else BLUE,
            )

    # ═══════════════════════════════════════════════════
    #  UI 更新
    # ═══════════════════════════════════════════════════
    def _update_timer_display(self):
        self.timer_label.config(text=self._format_time(self.remaining_seconds))

    def _update_stat_cards(self):
        self.stat_cards["today"].config(text=str(self.today_pomodoros))
        focus_min = self.total_focus_seconds // 60
        self.stat_cards["focus"].config(text=str(focus_min))
        self.stat_cards["break_t"].config(text=str(self.completed_pomodoros))
        cycle = self.completed_pomodoros // POMODOROS_BEFORE_LONG_BREAK + 1
        self.stat_cards["cycle"].config(text=str(cycle))
        self.stats_label.config(
            text=f"已完成 {self.completed_pomodoros} 个番茄  |  共专注 {focus_min} 分钟"
        )

    def _update_dots(self):
        cycle_pos = self.completed_pomodoros % POMODOROS_BEFORE_LONG_BREAK
        for i, dot in enumerate(self.dot_labels):
            dot.config(fg=DOT_COLORS[i] if i < cycle_pos else DOT_INACTIVE)

    def _toggle_always_on_top(self):
        self.always_on_top.set(not self.always_on_top.get())
        self.root.attributes("-topmost", self.always_on_top.get())

    # ═══════════════════════════════════════════════════
    #  辅助方法
    # ═══════════════════════════════════════════════════
    @staticmethod
    def _format_time(seconds):
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"

    @staticmethod
    def _play_sound():
        try:
            winsound.Beep(880, 180)
            winsound.Beep(1100, 180)
            winsound.Beep(1320, 280)
        except Exception:
            pass

    def _deferred_notify(self, message, delay_ms=300):
        self.root.after(delay_ms, lambda: self._show_notify(message))

    def _show_notify(self, message):
        try:
            current_title = self.root.title()
            self.root.title(f"⏰ {message}")
            self.root.after(3500, lambda: self.root.title(current_title))
        except Exception:
            pass

    def _on_close(self):
        if self.is_running:
            if messagebox.askyesno("退出确认", "计时器还在运行中，确定要退出吗？"):
                self.is_running = False
                self._pause_event.set()
                self.root.destroy()
        else:
            self.root.destroy()


def main():
    root = tk.Tk()
    PomodoroTimer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
