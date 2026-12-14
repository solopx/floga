import os
import logging
import threading
from collections import Counter
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox, ttk
from tkcalendar import DateEntry

from typing import Dict, List, Optional

import theme
from log_engine import EMPTY_VALUE, FilterCriteria, GroupRow, LogEngine, natural_key
from charts import ChartsMixin
import insights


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
        self.progress.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=(0, 12))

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

            srcip = log.get('srcip') or log.get('remip', '')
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
    NONE_FIELD = '(nenhum)'
    METRIC_LABELS = {
        'count':    'Contagem de registros',
        'sentbyte': 'Soma de sentbyte',
        'rcvdbyte': 'Soma de rcvdbyte',
        'bytes':    'Soma de bytes (env. + rec.)',
    }
    MAX_ROWS = 5000
    BAR_WIDTH = 12
    _BLOCKS = ' ▏▎▍▌▋▊▉█'

    def __init__(self, parent):
        self.frame = UIStyle.create_frame(parent)
        self.rows: List[GroupRow] = []
        self.view: List[GroupRow] = []
        self.fields: List[str] = []
        self.metric = 'count'
        self.sort_heading = 'count'
        self.sort_desc = True

        bar = tk.Frame(self.frame, bg=UIStyle.BG_TOOLBAR, padx=10, pady=6)
        bar.pack(fill=tk.X)

        self.field_var = tk.StringVar()
        self.field_combo = self._combo(bar, 'Agrupar por', self.field_var, 16, (0, 0))
        self.field2_var = tk.StringVar(value=self.NONE_FIELD)
        self.field2_combo = self._combo(bar, 'e', self.field2_var, 16, (10, 0))
        self.metric_var = tk.StringVar(value=self.METRIC_LABELS['count'])
        self.metric_combo = self._combo(bar, 'Medir', self.metric_var, 24, (14, 0))

        self.btn_close = UIStyle.create_toolbar_button(bar, '← Voltar')
        self.btn_close.pack(side=tk.RIGHT, padx=(4, 0))
        self.btn_export = UIStyle.create_toolbar_button(bar, 'Exportar CSV')
        self.btn_export.pack(side=tk.RIGHT, padx=(4, 0))
        self.btn_undo = UIStyle.create_toolbar_button(
            bar, '↶ Desfazer filtro', state=tk.DISABLED,
            disabledforeground=UIStyle.FG_ON_DARK_MUTED,
        )
        self.btn_undo.pack(side=tk.RIGHT, padx=(4, 0))

        sub = tk.Frame(self.frame, bg=UIStyle.BG_CARD, padx=10, pady=6)
        sub.pack(fill=tk.X)
        UIStyle.create_label(sub, 'Buscar nos grupos:', bg=UIStyle.BG_CARD,
                             font=UIStyle.FONT_SMALL_BOLD).pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_entry = UIStyle.create_entry(sub, self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=(8, 0), ipady=3)
        UIStyle.create_label(
            sub,
            'Duplo clique: ver registros do grupo  ·  Botão direito: filtrar, excluir ou copiar',
            bg=UIStyle.BG_CARD, fg=UIStyle.FG_MUTED, font=UIStyle.FONT_SMALL,
        ).pack(side=tk.RIGHT)

        container = tk.Frame(self.frame, bg=UIStyle.BG_MAIN)
        container.pack(fill=tk.BOTH, expand=True)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(container, show='headings', selectmode='browse')
        self.tree.tag_configure('evenrow', background=UIStyle.BG_CARD)
        self.tree.tag_configure('oddrow',  background=UIStyle.BG_ROW_ALT)
        self.tree.tag_configure('empty',   foreground=UIStyle.FG_MUTED)

        vsb = ttk.Scrollbar(container, orient='vertical',   command=self.tree.yview)
        hsb = ttk.Scrollbar(container, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')

        footer = tk.Frame(self.frame, bg=UIStyle.BG_CARD, padx=10, pady=5)
        footer.pack(fill=tk.X)
        self.summary_var = tk.StringVar()
        UIStyle.create_label(footer, '', textvariable=self.summary_var, bg=UIStyle.BG_CARD,
                             font=UIStyle.FONT_SMALL).pack(side=tk.LEFT)

        self.menu = tk.Menu(
            self.tree, tearoff=0,
            bg=UIStyle.BG_CARD, fg=UIStyle.FG_MAIN,
            activebackground=UIStyle.ACCENT,
            activeforeground=UIStyle.FG_BUTTON,
            font=UIStyle.FONT_NORMAL,
        )

    @staticmethod
    def _combo(bar, label, var, width, padx):
        tk.Label(
            bar, text=label,
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK,
            font=UIStyle.FONT_BOLD,
        ).pack(side=tk.LEFT, padx=padx)
        combo = ttk.Combobox(bar, textvariable=var, state='readonly',
                             width=width, font=UIStyle.FONT_NORMAL)
        combo.pack(side=tk.LEFT, padx=(6, 0))
        return combo

    def set_columns(self, columns: List[str], metrics: List[str]):
        self.field_combo['values'] = columns
        self.field2_combo['values'] = [self.NONE_FIELD] + list(columns)
        self.metric_combo['values'] = [self.METRIC_LABELS[m] for m in metrics]
        default = next((c for c in ('srcip', 'remip', 'dstip', 'user', 'action', 'level') if c in columns),
                       columns[0] if columns else '')
        self.field_var.set(default)
        self.field2_var.set(self.NONE_FIELD)
        self.metric_var.set(self.METRIC_LABELS['count'])
        self.search_var.set('')

    def selected_fields(self) -> List[str]:
        fields = [self.field_var.get()]
        second = self.field2_var.get()
        if second and second != self.NONE_FIELD and second != fields[0]:
            fields.append(second)
        return [f for f in fields if f]

    def selected_metric(self) -> str:
        label = self.metric_var.get()
        return next((m for m, l in self.METRIC_LABELS.items() if l == label), 'count')

    def _fmt_metric(self, value) -> str:
        return theme.fmt_int(value) if self.metric == 'count' else theme.fmt_bytes(value)

    def _bar(self, ratio: float) -> str:
        eighths = round(max(0.0, min(1.0, ratio)) * self.BAR_WIDTH * 8)
        full, part = divmod(eighths, 8)
        return '█' * full + (self._BLOCKS[part] if part else '')

    def populate(self, fields: List[str], metric: str, rows: List[GroupRow]):
        if fields != self.fields or metric != self.metric:
            self.sort_heading = 'count' if metric == 'count' else 'total'
            self.sort_desc = True
        self.fields, self.metric, self.rows = fields, metric, rows
        cols = [f'key{i}' for i in range(len(fields))] + ['count']
        if metric != 'count':
            cols.append('total')
        cols += ['pct', 'bar', 'first', 'last']
        self.tree['columns'] = cols
        key_width = 320 if len(fields) == 1 else 220
        for i in range(len(fields)):
            self.tree.column(f'key{i}', width=key_width, minwidth=80, anchor='w', stretch=True)
        self.tree.column('count', width=100, minwidth=70, anchor='e', stretch=False)
        if metric != 'count':
            self.tree.column('total', width=110, minwidth=80, anchor='e', stretch=False)
        self.tree.column('pct',   width=70,  minwidth=60, anchor='e', stretch=False)
        self.tree.column('bar',   width=150, minwidth=60, anchor='w', stretch=False)
        self.tree.column('first', width=140, minwidth=100, anchor='w', stretch=False)
        self.tree.column('last',  width=140, minwidth=100, anchor='w', stretch=False)
        self.refresh()

    def _sort_target(self, col: str) -> str:
        if col in ('pct', 'bar') or (col == 'count' and self.metric == 'count'):
            return 'total'
        return col

    def _headings(self):
        titles = {f'key{i}': f.upper() for i, f in enumerate(self.fields)}
        titles.update(count='REGISTROS', total=self.metric.upper(), pct='%',
                      bar='DISTRIBUIÇÃO', first='PRIMEIRO', last='ÚLTIMO')
        for col in self.tree['columns']:
            text = titles[col]
            if col == self.sort_heading:
                text += ' ▼' if self.sort_desc else ' ▲'
            anchor = 'e' if col in ('count', 'total', 'pct') else 'w'
            self.tree.heading(col, text=text, anchor=anchor,
                              command=lambda c=col: self.sort_by(c))

    def sort_by(self, heading: str):
        if self.sort_heading == heading:
            self.sort_desc = not self.sort_desc
        else:
            self.sort_heading = heading
            self.sort_desc = not self._sort_target(heading).startswith('key')
        self.refresh()

    def _ordered(self, rows: List[GroupRow]) -> List[GroupRow]:
        col = self._sort_target(self.sort_heading)
        if col.startswith('key'):
            i = int(col[3:])
            missing = lambda r: r.key[i] == EMPTY_VALUE
            key = lambda r: natural_key(r.key[i])
        elif col in ('first', 'last'):
            missing = lambda r: getattr(r, col) is None
            key = lambda r: getattr(r, col)
        else:
            missing = lambda r: False
            key = lambda r: getattr(r, col)
        present = [r for r in rows if not missing(r)]
        present.sort(key=key, reverse=self.sort_desc)
        return present + [r for r in rows if missing(r)]

    def refresh(self):
        needle = self.search_var.get().strip().lower()
        rows = [r for r in self.rows
                if any(needle in k.lower() for k in r.key)] if needle else self.rows
        rows = self._ordered(rows)
        self.view = rows

        grand = sum(r.total for r in self.rows) or 1
        peak = max((r.total for r in self.rows), default=0) or 1
        fmt = '%Y-%m-%d %H:%M:%S'
        tree = self.tree
        tree.delete(*tree.get_children())
        self._headings()
        for i, r in enumerate(rows[:self.MAX_ROWS]):
            vals = list(r.key) + [theme.fmt_int(r.count)]
            if self.metric != 'count':
                vals.append(self._fmt_metric(r.total))
            vals += [
                theme.fmt_pct(r.total / grand * 100),
                self._bar(r.total / peak),
                r.first.strftime(fmt) if r.first else '',
                r.last.strftime(fmt) if r.last else '',
            ]
            tags = ['evenrow' if i % 2 == 0 else 'oddrow']
            if EMPTY_VALUE in r.key:
                tags.insert(0, 'empty')
            tree.insert('', tk.END, iid=str(i), values=vals, tags=tags)

        records = sum(r.count for r in rows)
        parts = [f'{theme.fmt_int(len(rows))} grupos']
        if needle:
            parts[0] += f' de {theme.fmt_int(len(self.rows))}'
        parts.append(f'{theme.fmt_int(records)} registros')
        if self.metric != 'count':
            parts.append(f'{self._fmt_metric(sum(r.total for r in rows))} ({self.metric})')
        if len(rows) > self.MAX_ROWS:
            parts.append(f'exibindo os {theme.fmt_int(self.MAX_ROWS)} primeiros — refine a busca ou exporte')
        self.summary_var.set('  ·  '.join(parts))

    def row_at(self, iid: str) -> Optional[GroupRow]:
        try:
            return self.view[int(iid)]
        except (ValueError, IndexError):
            return None

    def row_text(self, iid: str) -> str:
        vals = list(self.tree.item(iid, 'values'))
        bar_index = list(self.tree['columns']).index('bar')
        del vals[bar_index]
        return '\t'.join(map(str, vals))


class InsightsView:
    CHIP = {
        insights.HIGH:   theme.SEVERITY['critical'],
        insights.MEDIUM: theme.SEVERITY['warning'],
        insights.INFO:   theme.SEVERITY['info'],
    }

    def __init__(self, parent):
        self.frame = UIStyle.create_frame(parent)
        self.on_link = None
        self._links = 0

        bar = tk.Frame(self.frame, bg=UIStyle.BG_TOOLBAR, padx=10, pady=6)
        bar.pack(fill=tk.X)
        tk.Label(
            bar, text='Insights do Arquivo',
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK,
            font=UIStyle.FONT_BOLD,
        ).pack(side=tk.LEFT)
        tk.Label(
            bar, text='Análise do arquivo completo · não muda com os filtros',
            bg=UIStyle.BG_TOOLBAR, fg=UIStyle.FG_ON_DARK_MUTED,
            font=UIStyle.FONT_SMALL,
        ).pack(side=tk.LEFT, padx=(14, 0))

        self.btn_close = UIStyle.create_toolbar_button(bar, '← Voltar')
        self.btn_close.pack(side=tk.RIGHT, padx=(4, 0))
        self.btn_export = UIStyle.create_toolbar_button(
            bar, 'Exportar relatório', disabledforeground=UIStyle.FG_ON_DARK_MUTED)
        self.btn_export.pack(side=tk.RIGHT, padx=(4, 0))

        self.kpi_frame = tk.Frame(self.frame, bg=UIStyle.BG_MAIN)
        self.kpi_frame.pack(fill=tk.X, pady=(8, 0))

        container = tk.Frame(self.frame, bg=UIStyle.BG_MAIN, pady=8)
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
            padx=18, pady=12,
            state=tk.DISABLED,
            cursor='arrow',
            tabs=(320, 460),
            spacing1=2, spacing3=2,
        )
        vsb = ttk.Scrollbar(container, orient='vertical', command=self._text.yview)
        self._text.configure(yscrollcommand=vsb.set)
        self._text.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')

        t = self._text
        t.tag_configure('h1', font=(theme.FONT_FAMILY, 12, 'bold'), spacing1=16, spacing3=2)
        t.tag_configure('caption', foreground=UIStyle.FG_MUTED, font=UIStyle.FONT_SMALL, spacing3=6)
        t.tag_configure('legend', spacing3=10)
        t.tag_configure('ftitle', font=UIStyle.FONT_BOLD, spacing1=8)
        chip_font = (theme.FONT_MONO[0], 8, 'bold')
        indent = (tkfont.Font(font=chip_font).measure(' MÉDIA ')
                  + tkfont.Font(font=UIStyle.FONT_BOLD).measure('  '))
        t.tag_configure('fdetail', foreground=UIStyle.FG_STATUS, lmargin1=indent, lmargin2=indent)
        t.tag_configure('item', lmargin1=12, lmargin2=12)
        t.tag_configure('value', font=UIStyle.FONT_BOLD)
        t.tag_configure('muted', foreground=UIStyle.FG_MUTED)
        t.tag_configure('link', foreground=UIStyle.ACCENT, underline=True)
        for sev, colors in self.CHIP.items():
            t.tag_configure(f'chip_{sev}', background=colors['row_bg'], foreground=colors['row_fg'],
                            font=chip_font)

    def _w(self, text, *tags):
        self._text.insert(tk.END, text, tags)

    def _link(self, text, link, *tags):
        if link is None or self.on_link is None:
            self._w(text, *tags)
            return
        self._links += 1
        tag = f'link{self._links}'
        self._w(text, 'link', tag, *tags)
        self._text.tag_bind(tag, '<Button-1>', lambda e, l=link: self.on_link(l))
        self._text.tag_bind(tag, '<Enter>', lambda e: self._text.config(cursor='hand2'))
        self._text.tag_bind(tag, '<Leave>', lambda e: self._text.config(cursor='arrow'))

    def _reset(self):
        for w in self.kpi_frame.winfo_children():
            w.destroy()
        t = self._text
        t.config(state=tk.NORMAL)
        for tag in t.tag_names():
            if tag.startswith('link') and tag != 'link':
                t.tag_delete(tag)
        t.delete('1.0', tk.END)
        self._links = 0

    def show_message(self, message: str):
        self._reset()
        self._w(message, 'muted')
        self._text.config(state=tk.DISABLED)
        self.btn_export.config(state=tk.DISABLED)

    def _kpi(self, label, value, sub):
        card = tk.Frame(self.kpi_frame, bg=UIStyle.BG_CARD, padx=14, pady=8)
        card.pack(side=tk.LEFT, padx=(0, 8), fill=tk.Y)
        UIStyle.create_caption(card, label).pack(anchor='w')
        row = tk.Frame(card, bg=UIStyle.BG_CARD)
        row.pack(anchor='w')
        tk.Label(row, text=value, bg=UIStyle.BG_CARD, fg=UIStyle.FG_MAIN,
                 font=UIStyle.FONT_METRIC).pack(side=tk.LEFT)
        if sub:
            tk.Label(row, text=sub, bg=UIStyle.BG_CARD, fg=UIStyle.FG_MUTED,
                     font=UIStyle.FONT_SMALL).pack(side=tk.LEFT, padx=(6, 0), anchor='s', pady=(0, 3))

    def populate(self, report: 'insights.Report'):
        self._reset()
        self.btn_export.config(state=tk.NORMAL if report.total else tk.DISABLED)
        if not report.total:
            self._w('Nenhum log disponível para análise.', 'muted')
            self._text.config(state=tk.DISABLED)
            return

        for label, value, sub in report.kpis:
            self._kpi(label, value, sub)
        if report.period:
            first, last = report.period
            self._kpi('Período', f'{first:%d/%m %H:%M} → {last:%d/%m %H:%M}', '')

        counts = Counter(f.severity for f in report.findings)
        summary = '  ·  '.join(f'{insights.SEVERITY_LABEL[s].capitalize()}: {counts[s]}'
                               for s in (insights.HIGH, insights.MEDIUM, insights.INFO) if counts[s])
        self._w('Achados\n', 'h1')
        self._w((summary + '  —  ' if summary else '')
                + 'clique em um item sublinhado para ver os registros (substitui a busca atual)\n', 'caption')
        for sev in (insights.HIGH, insights.MEDIUM, insights.INFO):
            self._w(f' {insights.SEVERITY_LABEL[sev]:^5} ', f'chip_{sev}', 'legend')
            self._w(f'  {insights.SEVERITY_RULES[sev]}     ', 'caption', 'legend')
        self._w('\n', 'legend')
        if not report.findings:
            self._w('Nenhum achado relevante neste arquivo.\n', 'muted')
        for f in report.findings:
            self._w(f' {insights.SEVERITY_LABEL[f.severity]:^5} ', f'chip_{f.severity}', 'ftitle')
            self._w('  ', 'ftitle')
            self._link(f.title, f.link, 'ftitle')
            self._w('\n', 'ftitle')
            self._w(f.detail + '\n', 'fdetail')

        for section in report.sections:
            self._w(section.title + '\n', 'h1')
            if section.caption:
                self._w(section.caption + '\n', 'caption')
            for item in section.items:
                self._link(item.label, item.link, 'item')
                self._w('\t' + item.value, 'item', 'value')
                self._w(('\t' + item.note if item.note else '') + '\n', 'item', 'muted')

        if report.not_applicable:
            self._w('\nNão aplicável a este arquivo (campos ausentes): '
                    + ', '.join(report.not_applicable) + '\n', 'caption')

        self._text.config(state=tk.DISABLED)
        self._text.yview_moveto(0)


class FLogAApp(ChartsMixin):
    PAGE_SIZE   = 500
    DEBOUNCE_MS = 300
    APPNAME     = "FLogA - Fortinet Log Analyzer"

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(self.APPNAME)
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
        self._groupby_undo: List[tuple] = []
        self._groupby_search_id = None
        self._insights_report = None
        self._insights_gen = 0
        self._loaded_path = ''
        self._ctx_group_iid = None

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
        gv = self.groupby_view
        gv.btn_close.config(command=self._close_groupby)
        gv.btn_undo.config(command=self._undo_groupby_filter)
        gv.btn_export.config(command=self._export_groups)
        for combo in (gv.field_combo, gv.field2_combo, gv.metric_combo):
            combo.bind('<<ComboboxSelected>>', self._on_groupby_field_change)
        gv.search_var.trace_add('write', self._on_groupby_search_change)
        gv.tree.bind('<Double-1>', self._on_groupby_drilldown)
        gv.tree.bind('<Button-3>', self._show_groupby_menu)
        gv.menu.add_command(label='Ver registros do grupo',
                            command=lambda: self._groupby_filter('==', close=True))
        gv.menu.add_command(label='Filtrar por este grupo',
                            command=lambda: self._groupby_filter('=='))
        gv.menu.add_command(label='Excluir este grupo',
                            command=lambda: self._groupby_filter('!='))
        gv.menu.add_separator()
        gv.menu.add_command(label='Copiar valor', command=self._copy_group_value)
        gv.menu.add_command(label='Copiar linha', command=self._copy_group_row)

        self.sidebar.btn_insights.config(command=self._toggle_insights)
        self.insights_view.btn_close.config(command=self._close_insights)
        self.insights_view.btn_export.config(command=self._export_insights)
        self.insights_view.on_link = self._open_insight_link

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
        self.groupby_view.set_columns(self.engine.columns, self.engine.available_metrics())
        self._reset_groupby_undo()
        self._loaded_path = path
        self._setup_period_range()
        self._apply_filters()
        self._start_insights()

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
        logs = self.engine.filtered_logs
        if not logs:
            messagebox.showwarning('Aviso', 'Nada para exportar.')
            return

        query = self.filters.search_var.get().strip()
        period = self._active_period
        filtered = bool(query or period)
        name = os.path.splitext(os.path.basename(self._loaded_path))[0] or 'log'
        ext = f'.{fmt}'
        path = filedialog.asksaveasfilename(
            defaultextension=ext,
            initialfile=f'{name}_{"filtrado" if filtered else "completo"}{ext}',
            filetypes=[(f'Arquivo {fmt.upper()}', f'*{ext}')]
        )
        if not path:
            return

        try:
            if fmt == 'csv':
                self.engine.export_csv(path)
            else:
                self.engine.export_json(path)
        except Exception as e:
            logging.exception(e)
            messagebox.showerror('Erro', str(e))
            return

        total = len(self.engine.all_logs)
        lines = [f'{theme.fmt_int(len(logs))} de {theme.fmt_int(total)} registros exportados.']
        if query:
            lines.append(f'Busca: {query}')
        if period:
            lines.append(f'Período: {period[0]:%d/%m/%Y %H:%M} → {period[1]:%d/%m/%Y %H:%M}')
        if not filtered:
            lines.append('Sem filtros: arquivo completo.')
        lines.append(f'\nArquivo salvo em:\n{path}')
        messagebox.showinfo('Exportação concluída', '\n'.join(lines))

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
            self._sync_groupby_undo()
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
        self._reset_groupby_undo()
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

    def _show_panel(self, frame):
        self.table.frame.pack_forget()
        self.navigation.frame.pack_forget()
        frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def _hide_panel(self, frame):
        frame.pack_forget()
        self.table.frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.navigation.frame.pack(fill=tk.X, padx=10, pady=(4, 4), before=self.status.label)

    def _toggle_groupby(self):
        if self._groupby_mode:
            self._close_groupby()
            return
        if self._insights_mode:
            self._close_insights()
        if not self.engine.all_logs:
            messagebox.showwarning('Agrupar Registros', 'Carregue um arquivo de log primeiro.')
            return
        self._groupby_mode = True
        self.sidebar.set_active(self.sidebar.btn_groupby, True)
        self._show_panel(self.groupby_view.frame)
        self._refresh_groupby()
        self._sync_groupby_undo()

    def _close_groupby(self):
        self._groupby_mode = False
        self.sidebar.set_active(self.sidebar.btn_groupby, False)
        self._hide_panel(self.groupby_view.frame)

    def _refresh_groupby(self):
        gv = self.groupby_view
        fields = gv.selected_fields()
        if not fields:
            return
        metric = gv.selected_metric()
        gv.populate(fields, metric, self.engine.aggregate(fields, metric))

    def _on_groupby_field_change(self, *_):
        if self._groupby_mode:
            self._refresh_groupby()

    def _on_groupby_search_change(self, *_):
        if self._groupby_search_id:
            self.root.after_cancel(self._groupby_search_id)
        self._groupby_search_id = self.root.after(
            self.DEBOUNCE_MS, self.groupby_view.refresh)

    def _group_conditions(self, row: GroupRow, op: str) -> Optional[List[str]]:
        fields = self.groupby_view.fields
        if op == '!=' and len(fields) > 1:
            return None
        conds = [self.engine.make_condition(f, op, v) for f, v in zip(fields, row.key)]
        return None if None in conds else conds

    def _groupby_filter(self, op: str, close: bool = False, iid: Optional[str] = None):
        gv = self.groupby_view
        iid = iid or self._ctx_group_iid or gv.tree.focus()
        row = gv.row_at(iid) if iid else None
        if row is None:
            return
        conds = self._group_conditions(row, op)
        if conds is None:
            messagebox.showinfo(
                'Agrupar Registros',
                'Este grupo não pode ser convertido em filtro '
                '(valor vazio ou com aspas).')
            return
        before = self.filters.search_var.get().strip()
        after = before
        for cond in conds:
            after = self.engine.append_condition(after, cond)
        self._groupby_undo.append((before, after))
        self.filters.search_var.set(after)
        self._sync_groupby_undo()
        if close:
            self._close_groupby()

    def _on_groupby_drilldown(self, event):
        iid = self.groupby_view.tree.identify_row(event.y)
        if iid:
            self._groupby_filter('==', close=True, iid=iid)

    def _undo_groupby_filter(self):
        if not self._groupby_undo:
            return
        before, after = self._groupby_undo.pop()
        if self.filters.search_var.get().strip() == after:
            self.filters.search_var.set(before)
        else:
            self._groupby_undo.clear()
        self._sync_groupby_undo()

    def _reset_groupby_undo(self):
        self._groupby_undo.clear()
        self._sync_groupby_undo()

    def _sync_groupby_undo(self):
        query = self.filters.search_var.get().strip()
        if self._groupby_undo and self._groupby_undo[-1][1] != query:
            self._groupby_undo.clear()
        self.groupby_view.btn_undo.config(
            state=tk.NORMAL if self._groupby_undo else tk.DISABLED)

    def _show_groupby_menu(self, event):
        gv = self.groupby_view
        iid = gv.tree.identify_row(event.y)
        row = gv.row_at(iid) if iid else None
        if row is None:
            return
        gv.tree.selection_set(iid)
        gv.tree.focus(iid)
        self._ctx_group_iid = iid
        can_filter = self._group_conditions(row, '==') is not None
        can_exclude = self._group_conditions(row, '!=') is not None
        gv.menu.entryconfig(0, state=tk.NORMAL if can_filter else tk.DISABLED)
        gv.menu.entryconfig(1, state=tk.NORMAL if can_filter else tk.DISABLED)
        gv.menu.entryconfig(2, state=tk.NORMAL if can_exclude else tk.DISABLED)
        try:
            gv.menu.tk_popup(event.x_root, event.y_root)
        finally:
            gv.menu.grab_release()

    def _copy_to_clipboard(self, text: str):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def _copy_group_value(self):
        row = self.groupby_view.row_at(self._ctx_group_iid or self.groupby_view.tree.focus())
        if row:
            self._copy_to_clipboard('\t'.join(row.key))

    def _copy_group_row(self):
        iid = self._ctx_group_iid or self.groupby_view.tree.focus()
        if iid:
            self._copy_to_clipboard(self.groupby_view.row_text(iid))

    def _export_groups(self):
        gv = self.groupby_view
        if not gv.view:
            messagebox.showwarning('Aviso', 'Nada para exportar.')
            return
        path = filedialog.asksaveasfilename(
            defaultextension='.csv',
            initialfile=f'grupos_{"_".join(gv.fields)}.csv',
            filetypes=[('Arquivo CSV', '*.csv')],
        )
        if not path:
            return
        try:
            self.engine.export_groups_csv(path, gv.fields, gv.view, gv.metric)
            messagebox.showinfo('Exportacao concluida', f'Arquivo salvo em:\n{path}')
        except Exception as e:
            logging.exception(e)
            messagebox.showerror('Erro', str(e))

    def _toggle_insights(self):
        if self._insights_mode:
            self._close_insights()
            return
        if self._groupby_mode:
            self._close_groupby()
        if not self.engine.all_logs:
            messagebox.showwarning('Insights', 'Carregue um arquivo de log primeiro.')
            return
        self._insights_mode = True
        self.sidebar.set_active(self.sidebar.btn_insights, True)
        self._show_panel(self.insights_view.frame)
        self._render_insights()

    def _close_insights(self):
        self._insights_mode = False
        self.sidebar.set_active(self.sidebar.btn_insights, False)
        self._hide_panel(self.insights_view.frame)

    def _start_insights(self):
        self._insights_gen += 1
        gen = self._insights_gen
        self._insights_report = None
        logs, columns = list(self.engine.all_logs), list(self.engine.columns)
        if self._insights_mode:
            self._render_insights()

        def _worker():
            try:
                report = insights.analyze(logs, columns)
            except Exception as e:
                logging.exception(e)
                report = e
            self.root.after(0, lambda: self._insights_done(gen, report))

        threading.Thread(target=_worker, daemon=True).start()

    def _insights_done(self, gen, report):
        if gen != self._insights_gen:
            return
        self._insights_report = report
        if self._insights_mode:
            self._render_insights()

    def _render_insights(self):
        report = self._insights_report
        if report is None:
            self.insights_view.show_message('Analisando o arquivo…')
        elif isinstance(report, Exception):
            self.insights_view.show_message(f'Falha ao analisar o arquivo: {report}')
        else:
            self.insights_view.populate(report)

    def _open_insight_link(self, link: 'insights.Link'):
        conds = [self.engine.make_condition(f, op, v) for f, op, v in link.filters]
        if None in conds:
            messagebox.showinfo('Insights', 'Este item não pode ser convertido em filtro.')
            return
        f = self.filters
        self._suspend_period_events = True
        if link.period:
            start, end = link.period
            f.period_var.set(f.PERIOD_CUSTOM)
            f.show_custom(True)
            f.date_start.set_date(start.date())
            f.date_end.set_date(end.date())
            f.time_start_var.set(start.strftime('%H:%M:%S'))
            f.time_end_var.set(end.strftime('%H:%M:%S'))
        else:
            f.period_var.set(f.PERIOD_ALL)
            f.show_custom(False)
        self._suspend_period_events = False
        f.search_var.set(' AND '.join(conds))
        if self._debounce_id:
            self.root.after_cancel(self._debounce_id)
            self._debounce_id = None
        self._close_insights()
        self._apply_filters()

    def _export_insights(self):
        report = self._insights_report
        if not isinstance(report, insights.Report) or not report.total:
            return
        name = os.path.splitext(os.path.basename(self._loaded_path))[0] or 'log'
        path = filedialog.asksaveasfilename(
            defaultextension='.txt',
            initialfile=f'insights_{name}.txt',
            filetypes=[('Arquivo de texto', '*.txt')],
        )
        if not path:
            return
        try:
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(insights.report_text(report, f'Insights — {os.path.basename(self._loaded_path)}'))
            messagebox.showinfo('Exportacao concluida', f'Arquivo salvo em:\n{path}')
        except Exception as e:
            logging.exception(e)
            messagebox.showerror('Erro', str(e))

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
        labeled('Aspas:     ', 'Valores com espaços ou AND/OR: `msg=="Login failed AND retry"`.')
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
        gap()

        h('Agrupar Registros')
        ins('Agrupe por um ou dois campos e meça por contagem ou soma de bytes.\n')
        ins('Duplo clique abre os registros do grupo; o botão direito filtra, exclui ou copia.\n')
        ins('Os filtros são somados à busca atual e podem ser revertidos com Desfazer filtro.\n')
        gap()

        h('Insights')
        ins('Analisa sempre o arquivo completo, independente dos filtros, e lista achados por gravidade.\n')
        ins('Cobre varreduras, serviços expostos, VPN (força bruta, logins suspeitos), IPsec, IPS, antivírus e mais.\n')
        ins('ALTA: algo passou, teve sucesso ou está exposto à internet. MÉDIA: suspeito, mas contido ou a verificar.\n')
        ins('INFO: contexto. Clique em um item sublinhado para ver os registros correspondentes na tabela.\n')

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
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - 700) // 2)
        y = max(0, (win.winfo_screenheight() - 60 - height) // 2)
        win.geometry(f'700x{height}+{x}+{y}')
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
