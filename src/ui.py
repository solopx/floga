import os
import logging
import threading
from collections import Counter
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkcalendar import DateEntry

from typing import Dict, List

import theme
from log_engine import LogEngine, FilterCriteria
from charts import ChartsMixin
from insights import get_insights


class UIStyle:
    BG_MAIN          = theme.BG_MAIN
    BG_CARD          = theme.BG_CARD
    BG_ROW_ALT       = theme.BG_ROW_ALT
    BG_TOOLBAR       = theme.BG_TOOLBAR
    BG_NAV           = theme.BG_NAV
    BG_STATUS        = theme.BG_STATUS
    BG_BUTTON        = theme.BG_BUTTON
    BG_BUTTON_ACTIVE = theme.BG_BUTTON_ACTIVE
    BG_TBTN          = theme.BG_TBTN
    BG_TBTN_ACTIVE   = theme.BG_TBTN_ACTIVE
    BG_INVALID       = theme.BG_INVALID
    BG_HIGHLIGHT     = theme.BG_HIGHLIGHT
    BORDER_COLOR     = theme.BORDER_COLOR
    SEPARATOR_COLOR  = theme.SEPARATOR_COLOR
    ACCENT           = theme.ACCENT
    DANGER           = theme.DANGER
    FG_MAIN          = theme.FG_MAIN
    FG_ON_DARK       = theme.FG_ON_DARK
    FG_ON_DARK_MUTED = theme.FG_ON_DARK_MUTED
    FG_MUTED         = theme.FG_MUTED
    FG_STATUS        = theme.FG_STATUS
    FG_BUTTON        = theme.FG_BUTTON
    FONT_NORMAL      = theme.FONT_NORMAL
    FONT_BOLD        = theme.FONT_BOLD
    FONT_SMALL       = theme.FONT_SMALL
    FONT_SMALL_BOLD  = theme.FONT_SMALL_BOLD
    FONT_CAPTION     = theme.FONT_CAPTION
    FONT_TINY        = theme.FONT_TINY
    FONT_TITLE       = theme.FONT_TITLE
    FONT_METRIC      = theme.FONT_METRIC
    FONT_MONO        = theme.FONT_MONO
    FONT_MONO_BOLD   = theme.FONT_MONO_BOLD

    @staticmethod
    def apply_ttk_styles():
        style = ttk.Style()
        style.theme_use('clam')

        style.configure(
            "Treeview",
            background=UIStyle.BG_CARD,
            foreground=UIStyle.FG_MAIN,
            fieldbackground=UIStyle.BG_CARD,
            rowheight=26,
            bordercolor=UIStyle.BORDER_COLOR,
            font=UIStyle.FONT_NORMAL,
        )
        style.map(
            "Treeview",
            background=[("selected", UIStyle.ACCENT)],
            foreground=[("selected", UIStyle.FG_BUTTON)],
        )
        style.configure(
            "Treeview.Heading",
            background=theme.BG_HEADING,
            foreground=UIStyle.FG_MAIN,
            font=UIStyle.FONT_BOLD,
            relief=tk.FLAT,
            bordercolor=UIStyle.BORDER_COLOR,
            padding=(6, 4),
        )
        style.map(
            "Treeview.Heading",
            background=[("active", theme.BG_HEADING_HOVER)],
        )

        field = dict(
            fieldbackground=UIStyle.BG_CARD,
            background=UIStyle.BG_CARD,
            foreground=UIStyle.FG_MAIN,
            bordercolor=UIStyle.BORDER_COLOR,
            lightcolor=UIStyle.BG_CARD,
            darkcolor=UIStyle.BG_CARD,
            arrowcolor=UIStyle.FG_MUTED,
            insertcolor=UIStyle.FG_MAIN,
            padding=(4, 2),
        )
        field_map = dict(
            fieldbackground=[("readonly", UIStyle.BG_CARD), ("disabled", UIStyle.BG_MAIN)],
            foreground=[("disabled", UIStyle.FG_MUTED)],
            bordercolor=[("focus", UIStyle.ACCENT)],
            lightcolor=[("focus", UIStyle.BG_CARD)],
            darkcolor=[("focus", UIStyle.BG_CARD)],
            arrowcolor=[("disabled", UIStyle.BORDER_COLOR)],
            background=[("active", UIStyle.BG_CARD), ("pressed", UIStyle.BG_CARD)],
            selectbackground=[("readonly", UIStyle.BG_CARD)],
            selectforeground=[("readonly", UIStyle.FG_MAIN)],
        )
        for name in ("TCombobox", "DateEntry"):
            style.configure(name, **field)
            style.map(name, **field_map)

        for orient in ("Vertical", "Horizontal"):
            name = f"{orient}.TScrollbar"
            style.configure(
                name,
                troughcolor=UIStyle.BG_MAIN,
                background=theme.SCROLL_THUMB,
                bordercolor=UIStyle.BG_MAIN,
                lightcolor=theme.SCROLL_THUMB,
                darkcolor=theme.SCROLL_THUMB,
                arrowcolor=UIStyle.FG_MUTED,
                gripcount=0,
                arrowsize=12,
            )
            style.map(
                name,
                background=[("active", theme.SCROLL_THUMB_HOVER)],
                lightcolor=[("active", theme.SCROLL_THUMB_HOVER)],
                darkcolor=[("active", theme.SCROLL_THUMB_HOVER)],
            )

        style.configure(
            "Sidebar.Horizontal.TProgressbar",
            troughcolor=UIStyle.BG_TBTN,
            background=UIStyle.ACCENT,
            bordercolor=UIStyle.BG_TOOLBAR,
            lightcolor=UIStyle.ACCENT,
            darkcolor=UIStyle.ACCENT,
            thickness=6,
        )

    @staticmethod
    def setup_root_options(root):
        root.option_add('*TCombobox*Listbox.font', UIStyle.FONT_NORMAL)
        root.option_add('*TCombobox*Listbox.background', UIStyle.BG_CARD)
        root.option_add('*TCombobox*Listbox.foreground', UIStyle.FG_MAIN)
        root.option_add('*TCombobox*Listbox.selectBackground', UIStyle.ACCENT)
        root.option_add('*TCombobox*Listbox.selectForeground', UIStyle.FG_BUTTON)

    @staticmethod
    def create_button(parent, text, command, **kwargs):
        return tk.Button(
            parent, text=text, command=command,
            bg=UIStyle.BG_BUTTON,
            fg=UIStyle.FG_BUTTON,
            font=UIStyle.FONT_NORMAL,
            relief=tk.FLAT,
            cursor='hand2',
            activebackground=UIStyle.BG_BUTTON_ACTIVE,
            activeforeground=UIStyle.FG_BUTTON,
            padx=12, pady=6,
            bd=0,
            **kwargs
        )

    @staticmethod
    def create_toolbar_button(parent, text, command=None, **kwargs):
        return tk.Button(
            parent, text=text, command=command,
            bg=UIStyle.BG_TBTN_ACTIVE,
            fg=UIStyle.FG_ON_DARK,
            font=UIStyle.FONT_NORMAL,
            relief=tk.FLAT,
            cursor='hand2',
            activebackground=UIStyle.BG_TBTN,
            activeforeground=UIStyle.FG_ON_DARK,
            padx=10, pady=4,
            bd=0,
            **kwargs
        )

    @staticmethod
    def create_page_button(parent, text, command=None, **kwargs):
        return tk.Button(
            parent, text=text, command=command,
            bg=UIStyle.BG_CARD,
            fg=UIStyle.ACCENT,
            font=UIStyle.FONT_BOLD,
            relief=tk.FLAT,
            cursor='hand2',
            activebackground=UIStyle.BG_STATUS,
            activeforeground=UIStyle.BG_BUTTON_ACTIVE,
            disabledforeground=UIStyle.BORDER_COLOR,
            highlightthickness=1,
            highlightbackground=UIStyle.BORDER_COLOR,
            highlightcolor=UIStyle.ACCENT,
            padx=10, pady=2,
            bd=0,
            **kwargs
        )

    @staticmethod
    def create_label(parent, text, bold=False, font=None, bg=None, fg=None, **kwargs):
        if font is None:
            font = UIStyle.FONT_BOLD if bold else UIStyle.FONT_NORMAL
        return tk.Label(
            parent, text=text,
            bg=bg if bg is not None else UIStyle.BG_MAIN,
            fg=fg if fg is not None else UIStyle.FG_MAIN,
            font=font,
            **kwargs
        )

    @staticmethod
    def create_caption(parent, text, bg=None):
        return tk.Label(
            parent, text=text.upper(),
            bg=bg if bg is not None else UIStyle.BG_CARD,
            fg=UIStyle.FG_MUTED,
            font=UIStyle.FONT_CAPTION,
        )

    @staticmethod
    def create_entry(parent, textvariable, width=30, **kwargs):
        options = dict(
            font=UIStyle.FONT_NORMAL,
            bg=UIStyle.BG_CARD,
            fg=UIStyle.FG_MAIN,
            insertbackground=UIStyle.FG_MAIN,
            relief=tk.FLAT,
            bd=0,
            highlightthickness=1,
            highlightbackground=UIStyle.BORDER_COLOR,
            highlightcolor=UIStyle.ACCENT,
            width=width,
        )
        options.update(kwargs)
        return tk.Entry(parent, textvariable=textvariable, **options)

    @staticmethod
    def create_frame(parent, **kwargs):
        return tk.Frame(parent, bg=UIStyle.BG_MAIN, **kwargs)

    @staticmethod
    def create_dialog_header(win, text):
        header = tk.Frame(win, bg=UIStyle.BG_TOOLBAR, pady=14, padx=16)
        header.pack(fill=tk.X)
        tk.Label(
            header, text=text,
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK,
            font=UIStyle.FONT_BOLD,
        ).pack(anchor='w')
        return header

    @staticmethod
    def create_dialog_footer(win, close_command):
        footer = tk.Frame(win, bg=UIStyle.BG_STATUS, pady=6)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        UIStyle.create_button(footer, 'Fechar', close_command).pack(
            side=tk.RIGHT, padx=12, pady=2
        )
        return footer


class SidebarView:
    WIDTH = 190

    def __init__(self, parent):
        self.frame = tk.Frame(parent, bg=UIStyle.BG_TOOLBAR, width=self.WIDTH)
        self.frame.pack_propagate(False)

        header = tk.Frame(self.frame, bg=UIStyle.BG_TOOLBAR, pady=18, padx=14)
        header.pack(fill=tk.X)
        tk.Label(
            header, text='FLogA',
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK,
            font=UIStyle.FONT_TITLE,
        ).pack(anchor='w')
        tk.Label(
            header, text='Fortinet Log Analyzer',
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK_MUTED,
            font=UIStyle.FONT_TINY,
        ).pack(anchor='w')

        tk.Frame(self.frame, bg=UIStyle.BG_TBTN_ACTIVE, height=1).pack(fill=tk.X)

        nav = tk.Frame(self.frame, bg=UIStyle.BG_TOOLBAR, pady=10)
        nav.pack(fill=tk.X)

        self.btn_load     = self._nav_btn(nav, 'Abrir Arquivo')
        self.btn_groupby  = self._nav_btn(nav, 'Agrupar Registros')
        self.btn_charts   = self._nav_btn(nav, 'Gráficos')
        self.btn_insights = self._nav_btn(nav, 'Insights')
        self.btn_csv      = self._nav_btn(nav, 'Exportar CSV')
        self.btn_json    = self._nav_btn(nav, 'Exportar JSON')

        self.btn_help = self._nav_btn(nav, 'Ajuda')
        self.btn_exit = self._nav_btn(nav, 'Sair')

        self.charts_menu = tk.Menu(
            self.frame, tearoff=0,
            bg=UIStyle.BG_CARD, fg=UIStyle.FG_MAIN,
            activebackground=UIStyle.ACCENT,
            activeforeground=UIStyle.FG_BUTTON,
            font=UIStyle.FONT_NORMAL,
            bd=1, relief=tk.SOLID,
        )

        self.progress = ttk.Progressbar(
            self.frame, orient=tk.HORIZONTAL, mode='determinate',
            style='Sidebar.Horizontal.TProgressbar',
        )
        self.progress.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=(0, 8))

        footer = tk.Frame(self.frame, bg=UIStyle.BG_TOOLBAR, padx=14, pady=10)
        footer.pack(side=tk.BOTTOM, fill=tk.X)
        tk.Label(
            footer, text='V2',
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK_MUTED,
            font=UIStyle.FONT_SMALL,
        ).pack(anchor='w')

    def _nav_btn(self, parent, text):
        btn = tk.Button(
            parent, text=text,
            bg=UIStyle.BG_TOOLBAR,
            fg=UIStyle.FG_ON_DARK,
            font=UIStyle.FONT_NORMAL,
            relief=tk.FLAT,
            cursor='hand2',
            activebackground=UIStyle.BG_TBTN_ACTIVE,
            activeforeground=UIStyle.FG_ON_DARK,
            anchor='w',
            padx=14, pady=10,
            bd=0,
        )
        btn.pack(fill=tk.X)
        btn.active = False
        btn.bind('<Enter>', lambda e: btn.active or btn.config(bg=UIStyle.BG_TBTN_ACTIVE))
        btn.bind('<Leave>', lambda e: btn.active or btn.config(bg=UIStyle.BG_TOOLBAR))
        return btn

    @staticmethod
    def set_active(btn, active: bool):
        btn.active = active
        if active:
            btn.config(bg=UIStyle.ACCENT, fg=UIStyle.FG_BUTTON,
                       activebackground=UIStyle.ACCENT, activeforeground=UIStyle.FG_BUTTON)
        else:
            btn.config(bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK,
                       activebackground=UIStyle.BG_TBTN_ACTIVE,
                       activeforeground=UIStyle.FG_ON_DARK)


class FilterView:
    PERIOD_ALL    = 'Todo o log'
    PERIOD_CUSTOM = 'Personalizado...'
    PERIOD_PRESETS = {
        'Última hora':       'last_1h',
        'Últimas 6 horas':   'last_6h',
        'Últimas 24 horas':  'last_24h',
        'Último dia do log': 'last_day',
    }
    def __init__(self, parent):
        self.frame = tk.Frame(
            parent, bg=UIStyle.BG_CARD,
            highlightbackground=UIStyle.BORDER_COLOR,
            highlightthickness=1,
        )

        grid = tk.Frame(self.frame, bg=UIStyle.BG_CARD, padx=12, pady=10)
        grid.pack(fill=tk.X)
        grid.columnconfigure(0, weight=1)

        UIStyle.create_label(
            grid, 'Busca Geral', bold=True, bg=UIStyle.BG_CARD
        ).grid(row=0, column=0, sticky='w', pady=(0, 4))

        UIStyle.create_label(
            grid, 'Período', bold=True, bg=UIStyle.BG_CARD
        ).grid(row=0, column=2, sticky='w', pady=(0, 4))

        self.search_var = tk.StringVar()
        self.search_entry = UIStyle.create_entry(grid, self.search_var, width=50)
        self.search_entry.grid(row=1, column=0, sticky='ew', ipady=4)

        tk.Frame(
            grid, bg=UIStyle.SEPARATOR_COLOR, width=1
        ).grid(row=0, column=1, rowspan=2, sticky='ns', padx=12)

        self.period_var = tk.StringVar(value=self.PERIOD_ALL)
        self.period_combo = ttk.Combobox(
            grid, textvariable=self.period_var,
            values=[self.PERIOD_ALL, *self.PERIOD_PRESETS, self.PERIOD_CUSTOM],
            state='readonly', width=18,
            font=UIStyle.FONT_NORMAL,
        )
        self.period_combo.grid(row=1, column=2, sticky='w', ipady=3)
        self.period_combo.config(state=tk.DISABLED)

        self.btn_clear = UIStyle.create_button(grid, 'Limpar Filtros', None)
        self.btn_clear.grid(row=1, column=3, sticky='e', padx=(12, 0))

        self.custom_frame = tk.Frame(grid, bg=UIStyle.BG_CARD)
        self.custom_frame.grid(row=2, column=0, columnspan=4, sticky='w', pady=(10, 0))

        self.date_start, self.time_start_var, self.time_start_entry = \
            self._create_datetime_controls(self.custom_frame, 'De', '00:00')

        tk.Frame(self.custom_frame, bg=UIStyle.BG_CARD, width=16).pack(side=tk.LEFT)

        self.date_end, self.time_end_var, self.time_end_entry = \
            self._create_datetime_controls(self.custom_frame, 'Até', '23:59')

        self.btn_period_reset = tk.Button(
            self.custom_frame, text='✕',
            bg=UIStyle.BG_CARD, fg=UIStyle.FG_MUTED,
            activebackground=UIStyle.BG_NAV,
            activeforeground=UIStyle.DANGER,
            font=UIStyle.FONT_BOLD,
            relief=tk.FLAT, bd=0, cursor='hand2', padx=8,
        )
        self.btn_period_reset.pack(side=tk.LEFT, padx=(12, 0))

        UIStyle.create_label(
            self.custom_frame, 'Hora: HH:MM ou HH:MM:SS',
            font=UIStyle.FONT_SMALL, bg=UIStyle.BG_CARD, fg=UIStyle.FG_MUTED,
        ).pack(side=tk.LEFT, padx=(12, 0))

        self.show_custom(False)

    def _create_datetime_controls(self, parent, label, default_time):
        UIStyle.create_label(
            parent, label, bold=True, bg=UIStyle.BG_CARD
        ).pack(side=tk.LEFT, padx=(0, 6))

        date_entry = DateEntry(
            parent, width=11, date_pattern='yyyy-mm-dd',
            background=UIStyle.BG_BUTTON,
            foreground=UIStyle.FG_BUTTON,
            borderwidth=1,
            font=UIStyle.FONT_NORMAL,
            headersbackground=UIStyle.BG_TOOLBAR,
            headersforeground=UIStyle.FG_ON_DARK,
            selectbackground=UIStyle.ACCENT,
            selectforeground=UIStyle.FG_BUTTON,
            normalbackground=UIStyle.BG_CARD,
            normalforeground=UIStyle.FG_MAIN,
            weekendbackground=UIStyle.BG_CARD,
            weekendforeground=UIStyle.FG_MAIN,
            othermonthbackground=UIStyle.BG_MAIN,
            othermonthforeground=UIStyle.FG_MUTED,
        )
        date_entry.pack(side=tk.LEFT, ipady=3)

        time_var = tk.StringVar(value=default_time)
        time_entry = UIStyle.create_entry(parent, time_var, width=8, justify='center')
        time_entry.pack(side=tk.LEFT, padx=(6, 0), ipady=4)

        return date_entry, time_var, time_entry

    def show_custom(self, visible: bool):
        if visible:
            self.custom_frame.grid()
        else:
            self.custom_frame.grid_remove()

    def mark_time_valid(self, entry: tk.Entry, valid: bool):
        entry.config(bg=UIStyle.BG_CARD if valid else UIStyle.BG_INVALID)


class TableView:
    def __init__(self, parent):
        self.frame = tk.Frame(parent, bg=UIStyle.BG_MAIN)

        container = tk.Frame(self.frame, bg=UIStyle.BG_CARD)
        container.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(container, show='headings', selectmode='extended')
        for cls, colors in theme.SEVERITY.items():
            self.tree.tag_configure(cls, background=colors['row_bg'], foreground=colors['row_fg'])
        self.tree.tag_configure('evenrow',  background=UIStyle.BG_CARD)
        self.tree.tag_configure('oddrow',   background=UIStyle.BG_ROW_ALT)

        self.vsb = ttk.Scrollbar(container, orient='vertical',   command=self.tree.yview)
        self.hsb = ttk.Scrollbar(container, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=self.vsb.set, xscrollcommand=self.hsb.set)

        self.tree.grid(row=0, column=0, sticky='nsew')
        self.vsb.grid(row=0, column=1, sticky='ns')
        self.hsb.grid(row=1, column=0, sticky='ew')

        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)


class MetricsView:
    def __init__(self, parent):
        self.frame = tk.Frame(parent, bg=UIStyle.BG_CARD, width=220)
        self.frame.pack_propagate(False)

        body = tk.Frame(self.frame, bg=UIStyle.BG_CARD, padx=12, pady=12)
        body.pack(fill=tk.BOTH, expand=True)

        UIStyle.create_caption(body, 'Severidade dos eventos').pack(anchor='w', pady=(0, 8))

        self._severity_frame = tk.Frame(body, bg=UIStyle.BG_CARD)
        self._severity_frame.pack(fill=tk.X)
        self._level_vars: Dict[str, tk.StringVar] = {}
        self._current_level_keys: List[str] = []

        tk.Frame(body, bg=UIStyle.BORDER_COLOR, height=1).pack(fill=tk.X, pady=12)

        UIStyle.create_caption(body, 'Principais origens').pack(anchor='w', pady=(0, 6))

        self._origins_frame = tk.Frame(body, bg=UIStyle.BG_CARD)
        self._origins_frame.pack(fill=tk.X)

        tk.Frame(body, bg=UIStyle.BORDER_COLOR, height=1).pack(fill=tk.X, pady=12)

        UIStyle.create_caption(body, 'Principais destinos').pack(anchor='w', pady=(0, 6))

        self._dstips_frame = tk.Frame(body, bg=UIStyle.BG_CARD)
        self._dstips_frame.pack(fill=tk.X)

    def _sort_levels(self, levels):
        return theme.sort_levels(levels)

    def _color_for(self, level, index):
        return theme.level_color(level, index)

    def _rebuild_severity_cards(self, sorted_levels):
        for w in self._severity_frame.winfo_children():
            w.destroy()
        self._level_vars.clear()
        for i, level in enumerate(sorted_levels):
            var = tk.StringVar(value='—')
            self._level_vars[level] = var
            self._make_metric_card(self._severity_frame, level.upper(), var,
                                   self._color_for(level, i))
        self._current_level_keys = sorted_levels

    def _make_metric_card(self, parent, name, var, color):
        card = tk.Frame(parent, bg=UIStyle.BG_CARD, pady=4)
        card.pack(fill=tk.X, pady=2)

        tk.Frame(card, bg=color, width=4).pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        info = tk.Frame(card, bg=UIStyle.BG_CARD)
        info.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(
            info, text=name,
            bg=UIStyle.BG_CARD, fg=UIStyle.FG_MUTED,
            font=UIStyle.FONT_CAPTION,
        ).pack(anchor='w')
        tk.Label(
            info, textvariable=var,
            bg=UIStyle.BG_CARD, fg=UIStyle.FG_MAIN,
            font=UIStyle.FONT_METRIC,
        ).pack(anchor='w')

    def update(self, logs):
        level_counter = Counter()
        srcip_counter = Counter()
        dstip_counter = Counter()

        for log in logs:
            level = log.get('level', '').lower().strip()
            if level:
                level_counter[level] += 1

            srcip = log.get('srcip', '')
            if srcip:
                srcip_counter[srcip] += 1

            dstip = log.get('dstip', '')
            if dstip:
                dstip_counter[dstip] += 1

        sorted_levels = self._sort_levels(list(level_counter.keys()))

        if sorted_levels != self._current_level_keys:
            self._rebuild_severity_cards(sorted_levels)

        for level, var in self._level_vars.items():
            var.set(theme.fmt_int(level_counter.get(level, 0)))

        self._populate_ip_list(self._origins_frame, srcip_counter)
        self._populate_ip_list(self._dstips_frame, dstip_counter)

    def _populate_ip_list(self, frame, counter):
        for w in frame.winfo_children():
            w.destroy()
        for ip, count in counter.most_common(5):
            row = tk.Frame(frame, bg=UIStyle.BG_CARD)
            row.pack(fill=tk.X, pady=1)
            tk.Label(
                row, text=ip,
                bg=UIStyle.BG_CARD, fg=UIStyle.FG_MAIN,
                font=UIStyle.FONT_SMALL, anchor='w',
            ).pack(side=tk.LEFT)
            tk.Label(
                row, text=theme.fmt_int(count),
                bg=UIStyle.BG_CARD, fg=UIStyle.ACCENT,
                font=UIStyle.FONT_SMALL_BOLD,
            ).pack(side=tk.RIGHT)


class NavigationView:
    def __init__(self, parent):
        self.frame = tk.Frame(parent, bg=UIStyle.BG_NAV)

        self.btn_first = UIStyle.create_page_button(self.frame, '|◀')
        self.btn_first.pack(side=tk.LEFT, padx=(8, 2), pady=6)

        self.btn_prev = UIStyle.create_page_button(self.frame, '◀')
        self.btn_prev.pack(side=tk.LEFT, padx=2, pady=6)

        self.page_var = tk.StringVar(value='1')
        self.page_entry = UIStyle.create_entry(
            self.frame, self.page_var, width=4,
            justify='center', font=UIStyle.FONT_BOLD,
        )
        self.page_entry.pack(side=tk.LEFT, padx=(8, 2), pady=6, ipady=3)

        self.total_label = tk.Label(
            self.frame,
            text='/ 1',
            bg=UIStyle.BG_NAV,
            fg=UIStyle.FG_STATUS,
            font=UIStyle.FONT_BOLD,
        )
        self.total_label.pack(side=tk.LEFT, padx=(2, 8))

        self.btn_next = UIStyle.create_page_button(self.frame, '▶')
        self.btn_next.pack(side=tk.LEFT, padx=2, pady=6)

        self.btn_last = UIStyle.create_page_button(self.frame, '▶|')
        self.btn_last.pack(side=tk.LEFT, padx=(2, 8), pady=6)


class StatusView:
    def __init__(self, parent):
        self.var = tk.StringVar(value='Pronto')
        self.label = tk.Label(
            parent,
            textvariable=self.var,
            bd=0, anchor=tk.W,
            bg=UIStyle.BG_STATUS,
            fg=UIStyle.FG_STATUS,
            font=UIStyle.FONT_SMALL,
            padx=10, pady=4,
        )


class GroupByView:
    def __init__(self, parent):
        self.frame = UIStyle.create_frame(parent)

        bar = tk.Frame(self.frame, bg=UIStyle.BG_TOOLBAR, padx=10, pady=6)
        bar.pack(fill=tk.X)
        tk.Label(
            bar, text='Agrupar por campo:',
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK,
            font=UIStyle.FONT_BOLD,
        ).pack(side=tk.LEFT)
        self.field_var = tk.StringVar()
        self.field_combo = ttk.Combobox(
            bar, textvariable=self.field_var,
            state='readonly', width=20,
            font=UIStyle.FONT_NORMAL,
        )
        self.field_combo.pack(side=tk.LEFT, padx=(8, 0))
        tk.Label(
            bar,
            text='Duplo clique para filtrar pelos logs do item selecionado',
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK_MUTED,
            font=UIStyle.FONT_SMALL,
        ).pack(side=tk.LEFT, padx=(16, 0))
        self.btn_close = UIStyle.create_toolbar_button(bar, '← Voltar')
        self.btn_close.pack(side=tk.RIGHT, padx=(4, 0))
        self.btn_clear = UIStyle.create_toolbar_button(bar, 'Limpar')
        self.btn_clear.pack(side=tk.RIGHT, padx=(4, 0))

        container = tk.Frame(self.frame, bg=UIStyle.BG_MAIN)
        container.pack(fill=tk.BOTH, expand=True)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            container, columns=('value', 'count'),
            show='headings', selectmode='browse',
        )
        self.tree.tag_configure('evenrow', background=UIStyle.BG_CARD)
        self.tree.tag_configure('oddrow',  background=UIStyle.BG_ROW_ALT)

        vsb = ttk.Scrollbar(container, orient='vertical',   command=self.tree.yview)
        hsb = ttk.Scrollbar(container, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')

    def populate(self, field: str, rows: list):
        self.tree.delete(*self.tree.get_children())
        self.tree.heading('value', text=field.upper(), anchor='w')
        self.tree.heading('count', text='TOTAL', anchor='e')
        self.tree.column('value', width=400, anchor='w', stretch=True)
        self.tree.column('count', width=100, anchor='e', stretch=False)
        for i, (val, count) in enumerate(rows):
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            self.tree.insert('', tk.END, values=(val, theme.fmt_int(count)), tags=(tag,))


class InsightsView:
    def __init__(self, parent):
        self.frame = UIStyle.create_frame(parent)

        bar = tk.Frame(self.frame, bg=UIStyle.BG_TOOLBAR, padx=10, pady=6)
        bar.pack(fill=tk.X)
        tk.Label(
            bar, text='Insights de Segurança',
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK,
            font=UIStyle.FONT_BOLD,
        ).pack(side=tk.LEFT)

        self.btn_close   = UIStyle.create_toolbar_button(bar, '← Voltar')
        self.btn_refresh = UIStyle.create_toolbar_button(bar, 'Atualizar')
        self.btn_close.pack(side=tk.RIGHT, padx=(4, 0))
        self.btn_refresh.pack(side=tk.RIGHT, padx=(4, 0))

        container = tk.Frame(self.frame, bg=UIStyle.BG_MAIN, padx=16, pady=12)
        container.pack(fill=tk.BOTH, expand=True)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        self._text = tk.Text(
            container,
            font=UIStyle.FONT_NORMAL,
            bg=UIStyle.BG_CARD,
            fg=UIStyle.FG_MAIN,
            relief=tk.FLAT,
            wrap=tk.WORD,
            padx=14, pady=12,
            state=tk.DISABLED,
            cursor='arrow',
        )
        vsb = ttk.Scrollbar(container, orient='vertical', command=self._text.yview)
        self._text.configure(yscrollcommand=vsb.set)
        self._text.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')

        self._text.tag_configure('title',
            font=UIStyle.FONT_BOLD,
            foreground=UIStyle.FG_MAIN,
            spacing1=10, spacing3=4,
        )
        self._text.tag_configure('body',
            foreground=UIStyle.FG_MAIN,
            lmargin1=12, lmargin2=12,
        )
        self._text.tag_configure('warn',
            foreground=UIStyle.DANGER,
            lmargin1=12, lmargin2=12,
        )
        self._text.tag_configure('muted',
            foreground=UIStyle.FG_MUTED,
            lmargin1=12, lmargin2=12,
        )
        self._text.tag_configure('sep',
            foreground=UIStyle.BORDER_COLOR,
            spacing1=6, spacing3=6,
        )

    def _w(self, text, tag='body'):
        self._text.insert(tk.END, text, tag)

    def populate(self, insights: dict):
        self._text.config(state=tk.NORMAL)
        self._text.delete('1.0', tk.END)

        s = insights.get('summary', {})
        total = s.get('total', 0)

        if total == 0:
            self._w('Nenhum log disponível para análise.\n', 'muted')
            self._text.config(state=tk.DISABLED)
            return

        self._w('Resumo Geral\n', 'title')
        period = s.get('period')
        if period:
            self._w(f'  Período: {period[0]}  →  {period[1]}\n', 'body')
        self._w(f'  Total de registros analisados: {theme.fmt_int(total)}\n', 'body')
        block_pct = s.get('block_pct', 0)
        block_count = s.get('block_count', 0)
        tag = 'warn' if block_pct > 30 else 'body'
        self._w(f'  Ações de bloqueio: {theme.fmt_int(block_count)} ({theme.fmt_pct(block_pct)} do total)\n', tag)

        self._w('─' * 60 + '\n', 'sep')
        self._w('Tipos de Tráfego\n', 'title')
        traffic = insights.get('traffic_types', [])
        if traffic:
            for label, count, desc in traffic:
                suffix = f'  ({desc})' if desc else ''
                self._w(f'  {label:<18} {theme.fmt_int(count):>8} entradas{suffix}\n', 'body')
        else:
            self._w('  Campos service/dstport/proto não encontrados nos logs.\n', 'muted')

        self._w('─' * 60 + '\n', 'sep')
        self._w('Concentração de Bloqueios\n', 'title')
        blockers = insights.get('top_blockers', [])
        if blockers:
            for b in blockers:
                tag = 'warn' if b['pct'] > 20 else 'body'
                self._w(f'  {b["ip"]}  —  {theme.fmt_int(b["count"])} bloqueios  ({theme.fmt_pct(b["pct"])})\n', tag)
        else:
            self._w('  Nenhuma ação de bloqueio encontrada.\n', 'muted')

        self._w('─' * 60 + '\n', 'sep')
        self._w('Pico de Volume\n', 'title')
        peak = insights.get('peak_hour', {})
        if peak:
            diff = peak.get('diff_pct', 0)
            tag = 'warn' if diff > 100 else 'body'
            self._w(f'  Hora de pico: {peak["hour"]}\n', 'body')
            self._w(f'  Volume: {theme.fmt_int(peak["count"])} logs  '
                    f'(+{theme.fmt_pct(diff, 0)} acima da média de {theme.fmt_int(round(peak["avg"]))})\n', tag)
        else:
            self._w('  Dados insuficientes para análise de pico.\n', 'muted')

        self._w('─' * 60 + '\n', 'sep')
        self._w('Serviços Incomuns em Bloqueios\n', 'title')
        unusual = insights.get('unusual_services', [])
        if unusual:
            self._w('  Serviços fora do top-10 detectados em ações de bloqueio:\n', 'body')
            for svc in unusual:
                self._w(f'  • {svc}\n', 'warn')
        else:
            self._w('  Nenhum serviço incomum detectado.\n', 'muted')

        self._w('─' * 60 + '\n', 'sep')
        self._w('Suspeitos de Port Scan\n', 'title')
        suspects = insights.get('port_scan', [])
        if suspects:
            self._w('  IPs com ≥10 portas de destino distintas:\n', 'body')
            for ip, ports in suspects:
                self._w(f'  • {ip}  —  {theme.fmt_int(ports)} portas distintas\n', 'warn')
        else:
            self._w('  Nenhum suspeito de port scan detectado.\n', 'muted')

        self._w('─' * 60 + '\n', 'sep')
        self._w('Nível de Criticidade\n', 'title')
        crit = insights.get('criticality', {})
        pct = crit.get('pct_critical', 0)
        trend = crit.get('trend', '—')
        tag = 'warn' if pct > 10 else 'body'
        self._w(f'  Eventos críticos/alerta/erro: {theme.fmt_pct(pct)} do total\n', tag)
        trend_tag = 'warn' if trend == 'crescente' else 'body'
        self._w(f'  Tendência: {trend}\n', trend_tag)
        pf = crit.get('pct_first', 0)
        ps = crit.get('pct_second', 0)
        self._w(f'  (1ª metade do período: {theme.fmt_pct(pf)}  →  2ª metade: {theme.fmt_pct(ps)})\n', 'muted')

        self._text.config(state=tk.DISABLED)
        self._text.yview_moveto(0)


class FLogAApp(ChartsMixin):
    PAGE_SIZE   = 500
    DEBOUNCE_MS = 300
    APPNAME     = "FLogA - Fortinet Log Analyzer"
    APPVERSION  = "V2"

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(self.APPNAME + " " + self.APPVERSION)
        self.root.geometry('1600x900')
        self.root.configure(bg=UIStyle.BG_MAIN)

        UIStyle.apply_ttk_styles()
        UIStyle.setup_root_options(self.root)

        self.engine = LogEngine()
        self.current_page = 0
        self.sort_state: Dict[str, bool] = {}
        self._debounce_id = None
        self._chart_windows = []
        self._base_status = 'Pronto'
        self._filter_running = False
        self._pending_criteria = None
        self._suspend_period_events = False
        self._active_period = None
        self._groupby_mode = False
        self._insights_mode = False

        self._build_ui()
        self._connect_events()
        self.root.protocol("WM_DELETE_WINDOW", self._confirm_exit)

    def _build_ui(self):
        self.sidebar = SidebarView(self.root)
        self.sidebar.frame.pack(side=tk.LEFT, fill=tk.Y)

        content = tk.Frame(self.root, bg=UIStyle.BG_MAIN)
        content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.filters = FilterView(content)
        self.filters.frame.pack(fill=tk.X, padx=10, pady=(8, 0))

        main = UIStyle.create_frame(content)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=(6, 0))

        self.metrics = MetricsView(main)
        self.metrics.frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(8, 0))

        self.table = TableView(main)
        self.table.frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.groupby_view  = GroupByView(main)
        self.insights_view = InsightsView(main)

        self.navigation = NavigationView(content)
        self.navigation.frame.pack(fill=tk.X, padx=10, pady=(4, 4))

        self.status = StatusView(content)
        self.status.label.pack(side=tk.BOTTOM, fill=tk.X)

        self._ctx_cell_value = None
        self.context_menu = tk.Menu(
            self.root, tearoff=0,
            bg=UIStyle.BG_CARD, fg=UIStyle.FG_MAIN,
            activebackground=UIStyle.ACCENT,
            activeforeground=UIStyle.FG_BUTTON,
            font=UIStyle.FONT_NORMAL,
        )
        self.context_menu.add_command(
            label='Copiar Valor da Célula',
            command=self._copy_cell_value,
        )
        self.context_menu.add_separator()
        self.context_menu.add_command(
            label='Copiar Linhas Selecionadas',
            command=self._copy_selection,
        )

    def _connect_events(self):
        self.sidebar.btn_load.config(command=self._load_file)
        self.sidebar.btn_csv.config(command=lambda: self._export('csv'))
        self.sidebar.btn_json.config(command=lambda: self._export('json'))
        self.sidebar.btn_help.config(command=self._show_help)
        self.sidebar.btn_exit.config(command=self._confirm_exit)
        self.sidebar.btn_groupby.config(command=self._toggle_groupby)
        self.groupby_view.btn_close.config(command=self._close_groupby)
        self.groupby_view.btn_clear.config(command=self._clear_groupby_filter)

        self.groupby_view.field_combo.bind('<<ComboboxSelected>>', self._on_groupby_field_change)
        self.groupby_view.tree.bind('<Double-1>', self._on_groupby_drilldown)

        self.sidebar.btn_insights.config(command=self._toggle_insights)
        self.insights_view.btn_close.config(command=self._close_insights)
        self.insights_view.btn_refresh.config(command=self._refresh_insights)

        self.sidebar.btn_charts.config(command=self._show_charts_menu)
        self.sidebar.charts_menu.add_command(
            label='Volume de Logs', command=self._show_volume_chart
        )
        self.sidebar.charts_menu.add_command(
            label='Heatmap Dia × Hora', command=self._show_heatmap_chart
        )
        self.sidebar.charts_menu.add_separator()
        self.sidebar.charts_menu.add_command(
            label='Top 5 IPs de Origem',
            command=lambda: self._show_top_chart('srcip', 'Top 5 IPs de Origem', 5)
        )
        self.sidebar.charts_menu.add_command(
            label='Top 5 IPs de Destino',
            command=lambda: self._show_top_chart('dstip', 'Top 5 IPs de Destino', 5)
        )
        self.sidebar.charts_menu.add_command(
            label='Top 5 Ações',
            command=lambda: self._show_top_chart('action', 'Top 5 Ações', 5)
        )
        self.sidebar.charts_menu.add_command(
            label='Distribuição de Níveis',
            command=self._plot_level_distribution
        )
        self.sidebar.charts_menu.add_command(
            label='Erros/Críticos ao Longo do Tempo',
            command=self._plot_error_trend
        )

        self.filters.search_var.trace_add('write', self._on_search_change)
        self.filters.btn_clear.config(command=self._clear_filters)

        self.filters.period_combo.bind('<<ComboboxSelected>>', self._on_period_change)
        self.filters.btn_period_reset.config(command=self._reset_period)
        self.filters.date_start.bind('<<DateEntrySelected>>', self._on_datetime_change)
        self.filters.date_end.bind('<<DateEntrySelected>>',   self._on_datetime_change)
        self.filters.time_start_var.trace_add('write', self._on_datetime_change)
        self.filters.time_end_var.trace_add('write', self._on_datetime_change)

        self.table.tree.bind('<Double-1>', self._show_details)
        self.table.tree.bind('<Button-3>', self._show_context_menu)

        self.navigation.btn_first.config(command=self._first_page)
        self.navigation.btn_prev.config(command=self._prev_page)
        self.navigation.btn_next.config(command=self._next_page)
        self.navigation.btn_last.config(command=self._last_page)
        self.navigation.page_entry.bind('<Return>', self._go_to_page)

    def _load_file(self):
        path = filedialog.askopenfilename(filetypes=[('Logs', '*.log;*.txt')])
        if not path:
            return

        self.sidebar.btn_load.config(state=tk.DISABLED)
        self.sidebar.progress.config(mode='determinate')
        self.sidebar.progress['value'] = 0
        self.status.var.set('Carregando arquivo...')

        def _on_progress(ratio):
            self.root.after(0, lambda r=ratio: self.sidebar.progress.config(value=r * 100))

        def _worker():
            try:
                total, size = self.engine.load_file(path, progress_cb=_on_progress)
                self.root.after(0, lambda: self._on_load_complete(path, total, size))
            except Exception as e:
                self.root.after(0, lambda: self._on_load_error(e))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_load_complete(self, path: str, total: int, size: int):
        self.sidebar.progress['value'] = 100
        self.sidebar.btn_load.config(state=tk.NORMAL)

        self.table.tree.delete(*self.table.tree.get_children())
        self.table.tree['columns'] = self.engine.columns

        for col in self.engine.columns:
            self.sort_state[col] = True
            self.table.tree.heading(
                col, text=col.upper(), anchor='w',
                command=lambda c=col: self._sort_by_column(c)
            )
            width = 320 if col in ['msg', 'logdesc'] else 120
            self.table.tree.column(col, width=width, anchor='w', stretch=False)

        self._base_status = (
            f'{os.path.basename(path)}  |  {theme.fmt_int(total)} linhas  |  '
            f'{theme.fmt_dec(size / 1024 / 1024, 2)} MB'
        )
        self.groupby_view.field_combo['values'] = self.engine.columns
        if self.engine.columns:
            self.groupby_view.field_var.set(self.engine.columns[0])
        self._setup_period_range()
        self._apply_filters()

    def _setup_period_range(self):
        f = self.filters
        f.period_var.set(f.PERIOD_ALL)
        f.show_custom(False)
        time_range = self.engine.time_range
        for entry in (f.date_start, f.date_end):
            entry.config(mindate=None, maxdate=None)
        if not time_range:
            f.period_combo.config(state=tk.DISABLED)
            return
        first, last = time_range
        self._suspend_period_events = True
        f.date_start.set_date(first.date())
        f.date_end.set_date(last.date())
        f.time_start_var.set(first.strftime('%H:%M'))
        f.time_end_var.set(last.strftime('%H:%M'))
        self._suspend_period_events = False
        for entry in (f.date_start, f.date_end):
            entry.config(mindate=first.date(), maxdate=last.date())
        f.mark_time_valid(f.time_start_entry, True)
        f.mark_time_valid(f.time_end_entry, True)
        f.period_combo.config(state='readonly')

    def _on_period_change(self, *_):
        f = self.filters
        f.show_custom(f.period_var.get() == f.PERIOD_CUSTOM)
        self._apply_filters()

    def _reset_period(self):
        self.filters.period_var.set(self.filters.PERIOD_ALL)
        self._on_period_change()

    def _on_load_error(self, e: Exception):
        self.sidebar.progress['value'] = 0
        self.sidebar.btn_load.config(state=tk.NORMAL)
        logging.exception(e)
        messagebox.showerror('Erro', str(e))

    def _export(self, fmt: str):
        if not self.engine.filtered_logs:
            messagebox.showwarning('Aviso', 'Nada para exportar.')
            return

        ext = f'.{fmt}'
        path = filedialog.asksaveasfilename(
            defaultextension=ext,
            filetypes=[(f'Arquivo {fmt.upper()}', f'*{ext}')]
        )
        if not path:
            return

        try:
            if fmt == 'csv':
                self.engine.export_csv(path)
            else:
                self.engine.export_json(path)
            messagebox.showinfo('Exportacao concluida', f'Arquivo salvo em:\n{path}')
        except Exception as e:
            logging.exception(e)
            messagebox.showerror('Erro', str(e))

    def _on_search_change(self, *_):
        if self._debounce_id:
            self.root.after_cancel(self._debounce_id)
        self._debounce_id = self.root.after(self.DEBOUNCE_MS, self._apply_filters)

    def _on_datetime_change(self, *_):
        if self._suspend_period_events:
            return
        if self.filters.period_var.get() == self.filters.PERIOD_CUSTOM:
            self._on_search_change()

    def _custom_period(self):
        f = self.filters
        t_start = self.engine.parse_time_text(f.time_start_var.get())
        t_end   = self.engine.parse_time_text(f.time_end_var.get(), end=True)
        f.mark_time_valid(f.time_start_entry, t_start is not None)
        f.mark_time_valid(f.time_end_entry, t_end is not None)
        if t_start is None or t_end is None:
            return None
        return (datetime.combine(f.date_start.get_date(), t_start),
                datetime.combine(f.date_end.get_date(), t_end))

    def _selected_period(self):
        f = self.filters
        choice = f.period_var.get()
        if choice == f.PERIOD_CUSTOM:
            return self._custom_period()
        preset = f.PERIOD_PRESETS.get(choice)
        if preset is None:
            return None
        return self.engine.preset_range(preset)

    def _apply_filters(self):
        conditions = self.engine.parse_query(self.filters.search_var.get().strip())

        if (self.filters.period_var.get() == self.filters.PERIOD_CUSTOM
                and self._custom_period() is None):
            self.status.var.set('Hora inválida: use HH:MM ou HH:MM:SS')
            return

        self._active_period = self._selected_period()
        date_start, date_end = self._active_period or (None, None)

        criteria = FilterCriteria(
            conditions=conditions,
            date_start=date_start,
            date_end=date_end,
        )

        if self._filter_running:
            self._pending_criteria = criteria
            return

        self._run_filter(criteria)

    def _run_filter(self, criteria: FilterCriteria):
        self._filter_running = True
        self._pending_criteria = None
        self._set_controls_state(tk.DISABLED)
        self.status.var.set('Filtrando...')

        def _worker():
            try:
                self.engine.apply_filter(criteria)
            except Exception as e:
                logging.exception(e)
                self.root.after(0, lambda err=e: _failed(err))
                return
            self.root.after(0, _done)

        def _failed(err):
            self._filter_running = False
            self._pending_criteria = None
            self._set_controls_state(tk.NORMAL)
            self.status.var.set('Erro ao filtrar')
            messagebox.showerror('Erro', f'Falha ao aplicar o filtro:\n{err}')

        def _done():
            self._filter_running = False
            self.current_page = 0
            self._refresh_table()
            self._update_stats()
            if self._groupby_mode:
                self._refresh_groupby()
            if self._insights_mode:
                self._refresh_insights()
            self._set_controls_state(tk.NORMAL)
            if self._pending_criteria is not None:
                self._run_filter(self._pending_criteria)

        threading.Thread(target=_worker, daemon=True).start()

    def _set_controls_state(self, state):
        self.filters.search_entry.config(state=state)
        self.filters.btn_clear.config(state=state)
        if self.engine.time_range:
            self.filters.period_combo.config(
                state='readonly' if state == tk.NORMAL else tk.DISABLED
            )
        self.sidebar.btn_load.config(state=state)
        self.navigation.btn_first.config(state=state)
        self.navigation.btn_prev.config(state=state)
        self.navigation.btn_next.config(state=state)
        self.navigation.btn_last.config(state=state)
        self.navigation.page_entry.config(state=state)

    def _clear_filters(self):
        self.filters.search_var.set('')
        self._setup_period_range()
        self._apply_filters()

    def _sort_by_column(self, column: str):
        asc = self.sort_state.get(column, True)
        self.engine.sort_logs(column, asc)
        self.sort_state[column] = not asc

        for col in self.engine.columns:
            indicator = ' ▲' if (col == column and asc) else (' ▼' if col == column else '')
            self.table.tree.heading(col, text=col.upper() + indicator)

        self._refresh_table()

    def _refresh_table(self):
        tree = self.table.tree
        tree.config(yscrollcommand='', xscrollcommand='')
        tree.delete(*tree.get_children())

        page_logs = self.engine.get_page(self.current_page, self.PAGE_SIZE)
        cols = self.engine.columns

        for index, log in enumerate(page_logs):
            vals = [log.get(c, '').upper() if c == 'level' else log.get(c, '') for c in cols]
            base_tag = 'evenrow' if index % 2 == 0 else 'oddrow'
            color = theme.row_class(log.get('level'), log.get('action'))
            tag = (color, base_tag) if color else base_tag
            tree.insert('', tk.END, values=vals, tags=tag)

        tree.config(
            yscrollcommand=self.table.vsb.set,
            xscrollcommand=self.table.hsb.set,
        )

        total       = len(self.engine.filtered_logs)
        total_pages = self._max_page() + 1
        self._sync_page_entry()
        self.navigation.total_label.config(text=f'/ {total_pages}')

        query = self.filters.search_var.get().strip()
        period = self._active_period

        if not query and not period:
            self.status.var.set(self._base_status)
        else:
            hints = []
            if query:
                hints.append(f'[{query}]')
            if period:
                fmt = '%Y-%m-%d %H:%M'
                hints.append(f'Período: {period[0]:{fmt}} → {period[1]:{fmt}}')
            self.status.var.set(f'{theme.fmt_int(total)} resultados  ·  ' + '  ·  '.join(hints))

    def _update_stats(self):
        self.metrics.update(self.engine.filtered_logs)

    def _toggle_groupby(self):
        if self._groupby_mode:
            self._close_groupby()
            return
        if self._insights_mode:
            self._close_insights()
        if not self.engine.filtered_logs:
            return
        self._groupby_mode = True
        self.sidebar.set_active(self.sidebar.btn_groupby, True)
        self.table.frame.pack_forget()
        self.groupby_view.frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._refresh_groupby()

    def _close_groupby(self):
        self._groupby_mode = False
        self.sidebar.set_active(self.sidebar.btn_groupby, False)
        self.groupby_view.frame.pack_forget()
        self.table.frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def _refresh_groupby(self):
        field = self.groupby_view.field_var.get()
        if not field:
            return
        rows = self.engine.group_by(field)
        self.groupby_view.populate(field, rows)

    def _clear_groupby_filter(self):
        self.filters.search_var.set('')

    def _on_groupby_field_change(self, *_):
        if self._groupby_mode:
            self._refresh_groupby()

    def _on_groupby_drilldown(self, event):
        sel = self.groupby_view.tree.focus()
        if not sel:
            return
        field = self.groupby_view.field_var.get()
        value = self.groupby_view.tree.item(sel, 'values')[0]
        self.filters.search_var.set(f'{field}=={value}')
        self._close_groupby()

    def _toggle_insights(self):
        if self._insights_mode:
            self._close_insights()
            return
        if self._groupby_mode:
            self._close_groupby()
        if not self.engine.filtered_logs:
            messagebox.showwarning('Insights', 'Carregue um arquivo de log primeiro.')
            return
        self._insights_mode = True
        self.sidebar.set_active(self.sidebar.btn_insights, True)
        self.table.frame.pack_forget()
        self.insights_view.frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._refresh_insights()

    def _close_insights(self):
        self._insights_mode = False
        self.sidebar.set_active(self.sidebar.btn_insights, False)
        self.insights_view.frame.pack_forget()
        self.table.frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def _refresh_insights(self):
        data = get_insights(self.engine.filtered_logs, self.engine.get_timeline_data())
        self.insights_view.populate(data)

    def _show_help(self):
        win = tk.Toplevel(self.root)
        win.title('Ajuda')
        win.attributes('-alpha', 0.0)
        win.geometry('700x580')
        win.configure(bg=UIStyle.BG_MAIN)
        win.resizable(False, False)

        UIStyle.create_dialog_header(win, 'Ajuda — FLogA - Fortinet Log Analyzer')

        body = tk.Frame(win, bg=UIStyle.BG_MAIN, padx=16, pady=12)
        body.pack(fill=tk.BOTH, expand=True)

        txt = tk.Text(
            body,
            font=UIStyle.FONT_NORMAL,
            bg=UIStyle.BG_CARD, fg=UIStyle.FG_MAIN,
            relief=tk.FLAT, bd=0,
            wrap=tk.WORD, padx=14, pady=12,
            state=tk.NORMAL,
            cursor='arrow',
            tabs=('105', '415'),
        )
        vsb = ttk.Scrollbar(body, orient='vertical', command=txt.yview)
        txt.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        txt.pack(fill=tk.BOTH, expand=True)

        txt.tag_configure('heading', font=UIStyle.FONT_BOLD,
                          foreground=UIStyle.FG_MAIN, spacing1=14, spacing3=2)
        txt.tag_configure('rule',    font=UIStyle.FONT_TINY,
                          foreground=UIStyle.BORDER_COLOR, spacing3=6)
        txt.tag_configure('code',    font=UIStyle.FONT_MONO,
                          foreground=UIStyle.ACCENT,
                          background=UIStyle.BG_NAV)
        txt.tag_configure('label',   font=UIStyle.FONT_BOLD,
                          foreground=UIStyle.FG_MAIN)
        txt.tag_configure('body',    font=UIStyle.FONT_NORMAL,
                          foreground=UIStyle.FG_MAIN, spacing1=2)
        txt.tag_configure('th',      font=UIStyle.FONT_BOLD,
                          foreground=UIStyle.FG_MUTED)
        txt.tag_configure('muted',   font=UIStyle.FONT_SMALL,
                          foreground=UIStyle.FG_MUTED, spacing1=4)
        txt.tag_configure('note',    font=UIStyle.FONT_SMALL,
                          foreground=UIStyle.FG_MUTED, spacing1=6, lmargin1=14, lmargin2=14)

        def ins(text, base='body'):
            parts = text.split('`')
            for i, part in enumerate(parts):
                if part:
                    txt.insert(tk.END, part, 'code' if i % 2 == 1 else base)

        def h(text):
            txt.insert(tk.END, text + '\n', 'heading')
            txt.insert(tk.END, '─' * 44 + '\n', 'rule')

        def labeled(label, text):
            txt.insert(tk.END, f'  {label}  ', 'label')
            ins(text + '\n')

        def gap():
            txt.insert(tk.END, '\n', 'body')

        h('Sintaxes de Busca')
        labeled('Busca Livre:', 'Digite qualquer `texto` para pesquisar em todos os campos simultaneamente.')
        labeled('Contém:    ', '`campo:valor` — Busca parcial (ex: `srcip:192.168` encontra 192.168.1.1).')
        labeled('Exato:     ', '  `campo==valor` — Busca o valor exato (ex: `level==high`).')
        labeled('Diferente: ', '`campo!=valor` — Exclui o valor da busca (ex: `action!=pass`).')
        gap()

        h('Operadores Lógicos')
        ins('Combine condições usando MAIÚSCULAS (obrigatório o uso de espaços entre eles):\n')
        gap()

        txt.insert(tk.END, '  Operador\t', 'th')
        txt.insert(tk.END, 'Descrição\t', 'th')
        txt.insert(tk.END, 'Exemplo\n', 'th')

        txt.insert(tk.END, '  AND\t', 'label')
        txt.insert(tk.END, 'Ambas as condições devem ser verdadeiras\t', 'body')
        txt.insert(tk.END, 'dstport:443 AND action:deny\n', 'code')

        txt.insert(tk.END, '  OR\t', 'label')
        txt.insert(tk.END, 'Pelo menos uma condição deve ser verdadeira\t', 'body')
        txt.insert(tk.END, 'level:error OR level:warning\n', 'code')

        gap()
        txt.insert(tk.END,
                   'Nota: As expressões são avaliadas da esquerda para a direita.\n',
                   'note')
        gap()

        h('Exemplos Práticos')
        examples = [
            ('level:critical',              'Filtra logs críticos (busca parcial).'),
            ('srcip:10.0 AND action:block', 'Bloqueios na rede 10.0.x.x.'),
            ('dstport==80 OR dstport==443', 'Tráfego HTTP ou HTTPS.'),
            ('user!=admin AND action:login', 'Logins de usuários comuns.'),
        ]
        for ex, desc in examples:
            txt.insert(tk.END, f'  {ex}', 'code')
            txt.insert(tk.END, f'  —  {desc}\n', 'body')

        txt.config(state=tk.DISABLED)

        UIStyle.create_dialog_footer(win, win.destroy)

        win.update()
        lines_h = txt.count('1.0', 'end-1c', 'update', 'ypixels')
        if isinstance(lines_h, tuple):
            lines_h = lines_h[0]
        content_h = lines_h + 2 * int(txt.cget('pady'))
        extra = win.winfo_height() - txt.winfo_height()
        max_h = win.winfo_screenheight() - 80
        height = min(content_h + extra, max_h)
        win.geometry(f'700x{height}')
        win.update()
        while txt.yview()[1] < 1.0 and height < max_h:
            height = min(height + 8, max_h)
            win.geometry(f'700x{height}')
            win.update()
        if txt.yview() == (0.0, 1.0):
            vsb.pack_forget()
        win.attributes('-alpha', 1.0)

    def _prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self._refresh_table()

    def _max_page(self) -> int:
        return max(0, (len(self.engine.filtered_logs) - 1) // self.PAGE_SIZE)

    def _sync_page_entry(self):
        self.navigation.page_var.set(str(self.current_page + 1))

    def _next_page(self):
        if self.current_page < self._max_page():
            self.current_page += 1
            self._refresh_table()

    def _first_page(self):
        if self.current_page != 0:
            self.current_page = 0
            self._refresh_table()

    def _last_page(self):
        max_page = self._max_page()
        if self.current_page != max_page:
            self.current_page = max_page
            self._refresh_table()

    def _go_to_page(self, _event=None):
        try:
            page = int(self.navigation.page_var.get())
        except ValueError:
            self._sync_page_entry()
            return
        if not (1 <= page <= self._max_page() + 1):
            self._sync_page_entry()
            return
        self.current_page = page - 1
        self._refresh_table()

    def _make_chart_window(self, title: str, geometry: str) -> tk.Toplevel:
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry(geometry)
        win.configure(bg=UIStyle.BG_MAIN)
        self._chart_windows.append(win)
        return win

    def _chart_btn_frame(self, win: tk.Toplevel) -> tk.Frame:
        frame = tk.Frame(win, bg=UIStyle.BG_STATUS, pady=6)
        frame.pack(fill=tk.X, side=tk.BOTTOM)
        return frame

    def _add_export_button(self, btn_frame: tk.Frame, fig) -> None:
        def export_image():
            filepath = filedialog.asksaveasfilename(
                defaultextension='.png',
                filetypes=[('PNG', '*.png'), ('JPEG', '*.jpg'), ('PDF', '*.pdf')]
            )
            if filepath:
                fig.savefig(filepath, dpi=300, bbox_inches='tight')
                messagebox.showinfo('Sucesso', f'Imagem salva em:\n{filepath}')

        UIStyle.create_button(btn_frame, 'Exportar Imagem', export_image).pack(
            side=tk.RIGHT, padx=12, pady=2
        )

    def _show_details(self, event):
        item_id = self.table.tree.identify_row(event.y)
        if not item_id:
            return

        win = tk.Toplevel(self.root)
        win.title('Inspeção de Log')
        win.geometry('560x680')
        win.configure(bg=UIStyle.BG_MAIN)

        UIStyle.create_dialog_header(win, 'Detalhes do Registro')
        UIStyle.create_dialog_footer(win, win.destroy)

        txt = tk.Text(
            win,
            font=UIStyle.FONT_MONO,
            padx=12, pady=12,
            bg=UIStyle.BG_CARD,
            fg=UIStyle.FG_MAIN,
            insertbackground=UIStyle.FG_MAIN,
            relief=tk.FLAT,
        )
        txt.pack(fill=tk.BOTH, expand=True, padx=16, pady=12)

        query  = self.filters.search_var.get().lower()
        values = self.table.tree.item(item_id)['values']

        txt.tag_configure('key', foreground=UIStyle.ACCENT, font=UIStyle.FONT_MONO_BOLD)
        txt.tag_configure('hl',  background=UIStyle.BG_HIGHLIGHT)
        txt.tag_configure('val', foreground=UIStyle.FG_MAIN)

        for k, v in zip(self.engine.columns, values):
            txt.insert(tk.END, f'{k.upper():<18}: ', 'key')
            val_tag = 'hl' if (query and query in str(v).lower()) else 'val'
            txt.insert(tk.END, f'{v}\n', val_tag)

        txt.config(state=tk.DISABLED)

    def _show_context_menu(self, event):
        row_id = self.table.tree.identify_row(event.y)
        col_id = self.table.tree.identify_column(event.x)
        if not row_id or not self.table.tree.selection():
            return

        col_index = int(col_id.replace('#', '')) - 1
        values = self.table.tree.item(row_id)['values']
        if 0 <= col_index < len(values) and col_index < len(self.engine.columns):
            field = self.engine.columns[col_index]
            self._ctx_cell_value = str(values[col_index])
            self.context_menu.entryconfig(0, label=f'Copiar Valor: {field}')
        else:
            self._ctx_cell_value = None
            self.context_menu.entryconfig(0, label='Copiar Valor da Célula')

        self.context_menu.post(event.x_root, event.y_root)

    def _copy_cell_value(self):
        if self._ctx_cell_value is None:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self._ctx_cell_value)

    def _copy_selection(self):
        selected = self.table.tree.selection()
        if not selected:
            return

        rows = ['\t'.join(self.engine.columns)]
        for item in selected:
            rows.append('\t'.join(map(str, self.table.tree.item(item)['values'])))

        self.root.clipboard_clear()
        self.root.clipboard_append('\n'.join(rows))
        messagebox.showinfo('Copiado', f'{len(selected)} linha(s) copiada(s).')

    def _confirm_exit(self):
        if messagebox.askyesno('Sair', 'Deseja sair?'):
            self._on_closing()

    def _on_closing(self):
        self._cleanup_charts()

        if self._debounce_id:
            self.root.after_cancel(self._debounce_id)

        self.root.quit()
        self.root.destroy()
