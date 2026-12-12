import importlib.util
import logging
import tkinter as tk
from datetime import timedelta
from tkinter import messagebox

import theme

MATPLOTLIB_AVAILABLE = importlib.util.find_spec('matplotlib') is not None

plt = None
mdates = None
MaxNLocator = None
LinearSegmentedColormap = None
FigureCanvasTkAgg = None
NavigationToolbar2Tk = None
_mpl_initialized = False

THEME = {
    'surface': theme.BG_CARD,
    'ink':     theme.FG_MAIN,
    'muted':   theme.FG_STATUS,
    'grid':    theme.GRID_COLOR,
    'axis':    theme.BORDER_COLOR,
    'accent':  theme.ACCENT,
    'danger':  theme.DANGER,
}

HEAT_STEPS = ['#F4F8FD', '#CCE3FD', '#9DC8F7', '#6AABF1',
              '#338CED', '#2370CD', '#1757AC', '#0E3D7E']

WEEKDAYS = ['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom']

_RC = {
    'font.family':        [theme.FONT_FAMILY, 'DejaVu Sans'],
    'font.size':          10,
    'figure.facecolor':   THEME['surface'],
    'axes.facecolor':     THEME['surface'],
    'axes.edgecolor':     THEME['axis'],
    'axes.linewidth':     0.8,
    'axes.labelcolor':    THEME['muted'],
    'axes.labelsize':     10,
    'axes.titlesize':     14,
    'axes.titleweight':   'bold',
    'axes.titlecolor':    THEME['ink'],
    'axes.titlelocation': 'left',
    'axes.titlepad':      26,
    'axes.spines.top':    False,
    'axes.spines.right':  False,
    'axes.grid':          False,
    'grid.color':         THEME['grid'],
    'grid.linewidth':     0.8,
    'grid.linestyle':     '-',
    'xtick.color':        THEME['muted'],
    'ytick.color':        THEME['muted'],
    'xtick.labelsize':    9,
    'ytick.labelsize':    9,
    'xtick.major.size':   3,
    'ytick.major.size':   0,
    'legend.frameon':     False,
    'savefig.facecolor':  THEME['surface'],
}


def _init_mpl():
    global plt, mdates, MaxNLocator, LinearSegmentedColormap
    global FigureCanvasTkAgg, NavigationToolbar2Tk, _mpl_initialized
    if _mpl_initialized:
        return
    _mpl_initialized = True
    try:
        import matplotlib
        matplotlib.use('TkAgg')
        import matplotlib.pyplot as _plt
        import matplotlib.dates as _mdates
        from matplotlib.ticker import MaxNLocator as _MNL
        from matplotlib.colors import LinearSegmentedColormap as _LSC
        from matplotlib.backends.backend_tkagg import (
            FigureCanvasTkAgg as _FCA,
            NavigationToolbar2Tk as _NT,
        )
        _plt.ioff()
        _plt.rcParams.update(_RC)
        plt = _plt
        mdates = _mdates
        MaxNLocator = _MNL
        LinearSegmentedColormap = _LSC
        FigureCanvasTkAgg = _FCA
        NavigationToolbar2Tk = type('ChartToolbar', (_NT,), {
            'toolitems': _trim_toolitems(_NT.toolitems),
        })
    except Exception:
        logging.exception('Falha ao inicializar matplotlib')


def _trim_toolitems(items):
    kept = [item for item in items if item[0] not in ('Subplots', 'Save')]
    while kept and kept[-1][0] is None:
        kept.pop()
    return kept


def _fmt(n) -> str:
    return theme.fmt_int(n)


def _titles(ax, title: str, subtitle: str = '') -> None:
    ax.set_title(title)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes,
                color=THEME['muted'], fontsize=9.5, va='bottom', ha='left')


def _interval_series(data: dict, span: dict, minutes: int):
    keys = list(span or data)
    if not keys:
        return [], []
    step = timedelta(minutes=minutes)
    xs, ys = [], []
    t, end = min(keys), max(keys)
    while t <= end:
        xs.append(t)
        ys.append(data.get(t, 0))
        t += step
    return xs, ys


def _interval_label(minutes: int) -> str:
    return 'hora' if minutes == 60 else f'{minutes} min'


def _date_axis(ax) -> None:
    locator = mdates.AutoDateLocator(minticks=4, maxticks=10)
    formatter = mdates.ConciseDateFormatter(
        locator,
        formats=['%Y', '%m/%Y', '%d/%m', '%H:%M', '%H:%M', '%S'],
        zero_formats=['', '%Y', '%m/%Y', '%d/%m', '%H:%M', '%H:%M'],
        offset_formats=['', '%Y', '%m/%Y', '%d/%m/%Y', '%d/%m/%Y', '%d/%m/%Y %H:%M'],
    )
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(formatter)


class ChartsMixin:

    def _show_charts_menu(self):
        if not MATPLOTLIB_AVAILABLE:
            messagebox.showwarning(
                'Matplotlib não disponível',
                'Instale matplotlib para usar gráficos:\npip install matplotlib',
            )
            return

        if not self.engine.filtered_logs:
            messagebox.showwarning('Aviso', 'Nenhum log para gerar gráfico.')
            return

        _init_mpl()

        self.sidebar.charts_menu.post(
            self.sidebar.btn_charts.winfo_rootx() + self.sidebar.btn_charts.winfo_width(),
            self.sidebar.btn_charts.winfo_rooty(),
        )

    def _on_chart_close(self, win: tk.Toplevel, fig) -> None:
        plt.close(fig)
        if win in self._chart_windows:
            self._chart_windows.remove(win)
        win.destroy()

    def _embed_canvas(self, fig, win: tk.Toplevel, btn_frame: tk.Frame, hover=None) -> None:
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        self._add_export_button(btn_frame, fig)
        toolbar = NavigationToolbar2Tk(canvas, btn_frame, pack_toolbar=False)
        toolbar.update()
        self._style_toolbar(toolbar, btn_frame.cget('bg'))
        toolbar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        if hover:
            self._attach_hover(fig, *hover)
        win.protocol('WM_DELETE_WINDOW', lambda: self._on_chart_close(win, fig))

    @staticmethod
    def _style_toolbar(toolbar, bg) -> None:
        widgets = [toolbar, *toolbar.winfo_children()]
        for widget in widgets:
            try:
                widget.configure(bg=bg)
            except tk.TclError:
                pass
            for option in ('activebackground', 'highlightbackground', 'selectcolor'):
                try:
                    widget.configure(**{option: bg})
                except tk.TclError:
                    pass

    def _attach_hover(self, fig, ax, finder) -> None:
        annot = ax.annotate(
            '', xy=(0, 0), xytext=(12, 12), textcoords='offset points',
            bbox=dict(boxstyle='round,pad=0.5', fc=THEME['ink'], ec='none', alpha=0.92),
            color='white', fontsize=9, zorder=10, annotation_clip=False,
        )
        annot.set_visible(False)

        def _hide():
            if annot.get_visible():
                annot.set_visible(False)
                fig.canvas.draw_idle()

        def _on_move(event):
            hit = finder(event) if event.inaxes is ax else None
            if not hit:
                _hide()
                return
            x, y, text = hit
            annot.xy = (x, y)
            annot.set_text(text)
            right_side = event.x > fig.bbox.width * 0.7
            annot.set_horizontalalignment('right' if right_side else 'left')
            annot.set_position((-12 if right_side else 12, 12))
            annot.set_visible(True)
            fig.canvas.draw_idle()

        fig.canvas.mpl_connect('motion_notify_event', _on_move)
        fig.canvas.mpl_connect('figure_leave_event', lambda _e: _hide())

    def _line_chart(self, window_title, title, data, span, color, unit,
                    minutes=60, show_peak=True):
        xs, ys = _interval_series(data, span, minutes)
        if not xs:
            return

        win       = self._make_chart_window(window_title, '1050x650')
        btn_frame = self._chart_btn_frame(win)

        fig, ax = plt.subplots(figsize=(11, 6))
        total = sum(ys)
        peak_i = max(range(len(ys)), key=ys.__getitem__)
        peak_x, peak_y = xs[peak_i], ys[peak_i]

        ax.plot(xs, ys, color=color, linewidth=1.8,
                marker='o' if len(xs) <= 3 else None, markersize=6)
        ax.fill_between(xs, ys, color=color, alpha=0.08, linewidth=0)
        if show_peak:
            ax.scatter([peak_x], [peak_y], s=64, color=color,
                       edgecolor=THEME['surface'], linewidth=2, zorder=5)
            pos = peak_i / max(1, len(xs) - 1)
            peak_ha = 'left' if pos < 0.15 else ('right' if pos > 0.85 else 'center')
            ax.annotate(
                f'Pico: {_fmt(peak_y)} às {peak_x:%d/%m %H:%M}',
                xy=(peak_x, peak_y), xytext=(0, 10), textcoords='offset points',
                ha=peak_ha, va='bottom', fontsize=9, color=THEME['ink'],
                fontweight='bold', annotation_clip=False,
            )

        step_end = timedelta(minutes=minutes) - timedelta(seconds=1)
        interval = _interval_label(minutes)
        _titles(ax, title,
                f'{_fmt(total)} {unit} · {xs[0]:%d/%m/%Y %H:%M} a '
                f'{xs[-1] + step_end:%d/%m/%Y %H:%M} · a cada {interval}')
        ax.set_ylabel(f'{unit.split()[0].capitalize()} por {interval}')
        ax.set_ylim(0, max(1, peak_y) * 1.15)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(True, axis='y')
        ax.set_axisbelow(True)
        _date_axis(ax)
        if len(xs) > 1:
            ax.set_xlim(xs[0], xs[-1])
        fig.tight_layout()

        nums = [mdates.date2num(x) for x in xs]

        def _find(event):
            if event.xdata is None:
                return None
            i = min(range(len(nums)), key=lambda k: abs(nums[k] - event.xdata))
            return (xs[i], ys[i],
                    f'{xs[i]:%d/%m/%Y %H:%M}–{xs[i] + step_end:%H:%M}\n{_fmt(ys[i])} {unit}')

        self._embed_canvas(fig, win, btn_frame, hover=(ax, _find))

    def _show_volume_chart(self):
        data = self.engine.get_interval_counts(minutes=30)
        if not data:
            messagebox.showinfo('Info', 'Dados insuficientes para volume.')
            return
        self._line_chart('Volume de Logs', 'Volume de logs ao longo do tempo',
                         data, data, THEME['accent'], 'logs',
                         minutes=30, show_peak=False)

    def _plot_error_trend(self):
        data = self.engine.get_interval_counts(minutes=60, errors_only=True)
        if not data:
            messagebox.showinfo('Info', 'Sem erros/críticos no período.')
            return
        self._line_chart('Erros / Critical ao Longo do Tempo',
                         'Erros e eventos críticos ao longo do tempo',
                         data, self.engine.get_interval_counts(minutes=60), THEME['danger'],
                         'eventos críticos e de erro', minutes=60)

    def _ranked_bars(self, window_title, title, subtitle, labels, values, colors, total):
        height = min(9, max(3.5, 0.55 * len(labels) + 2))
        win       = self._make_chart_window(window_title, f'900x{int(height * 80) + 120}')
        btn_frame = self._chart_btn_frame(win)

        fig, ax = plt.subplots(figsize=(10, height))
        y = list(range(len(labels)))
        bars = ax.barh(y, values, height=0.62, color=colors, edgecolor='none')
        ax.invert_yaxis()
        ax.set_yticks(y)
        ax.set_yticklabels([lb if len(lb) <= 32 else lb[:31] + '…' for lb in labels],
                           color=THEME['ink'], fontsize=10)

        max_val = max(values)
        for i, value in enumerate(values):
            pct = value / total * 100 if total else 0
            ax.text(value + max_val * 0.012, i, f'{_fmt(value)}  ({theme.fmt_pct(pct)})',
                    va='center', fontsize=9.5, color=THEME['ink'],
                    fontweight='bold' if i == 0 else 'normal')

        _titles(ax, title, subtitle)
        ax.set_xlim(0, max_val * 1.2)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.xaxis.set_major_formatter(lambda v, _p: _fmt(int(v)))
        ax.grid(True, axis='x')
        ax.set_axisbelow(True)
        ax.spines['bottom'].set_visible(False)
        ax.tick_params(axis='x', length=0)
        fig.tight_layout()

        def _find(event):
            for i, bar in enumerate(bars):
                if bar.contains(event)[0]:
                    pct = values[i] / total * 100 if total else 0
                    return (values[i], i,
                            f'{labels[i]}\n{_fmt(values[i])} registros ({theme.fmt_pct(pct)})')
            return None

        self._embed_canvas(fig, win, btn_frame, hover=(ax, _find))

    def _show_top_chart(self, field: str, title: str, limit: int = 5):
        top_data = self.engine.get_top_data(field, limit=limit)
        if not top_data:
            messagebox.showinfo('Info', f'Nenhum dado disponível para {field}.')
            return
        total = len(self.engine.filtered_logs)
        labels = [str(item[0]) for item in top_data]
        values = [item[1] for item in top_data]
        self._ranked_bars(title, title,
                          f'Campo "{field}" · {_fmt(total)} registros filtrados',
                          labels, values, THEME['accent'], total)

    def _plot_level_distribution(self):
        counts = {}
        for level, count in self.engine.get_level_counts().items():
            key = str(level).strip().lower()
            if key and count > 0:
                counts[key] = counts.get(key, 0) + count
        if not counts:
            messagebox.showinfo('Info', 'Sem níveis válidos.')
            return

        levels = theme.sort_levels(list(counts))
        values = [counts[lv] for lv in levels]
        colors = [theme.level_color(lv, i) for i, lv in enumerate(levels)]
        total = sum(values)
        self._ranked_bars('Distribuição de Níveis', 'Distribuição de níveis',
                          f'{_fmt(total)} registros · ordenado por severidade',
                          levels, values, colors, total)

    def _show_heatmap_chart(self):
        days, matrix = self.engine.get_day_hour_matrix()
        if not days:
            messagebox.showinfo('Info', 'Dados insuficientes para heatmap.')
            return

        height = min(9, max(3.6, 0.32 * len(days) + 2.4))
        win       = self._make_chart_window('Heatmap Dia × Hora', f'1150x{int(height * 80) + 120}')
        btn_frame = self._chart_btn_frame(win)

        fig, ax = plt.subplots(figsize=(12.5, height))
        cmap = LinearSegmentedColormap.from_list('floga_blues', HEAT_STEPS)
        im = ax.imshow(matrix, aspect='auto', cmap=cmap, vmin=0, interpolation='nearest')

        day_labels = [f'{WEEKDAYS[d.weekday()]} {d:%d/%m}' for d in days]
        step = max(1, len(days) // 20)
        ax.set_xticks(range(24))
        ax.set_xticklabels([f'{h:02d}h' for h in range(24)])
        ax.set_yticks(range(0, len(days), step))
        ax.set_yticklabels(day_labels[::step], color=THEME['ink'])
        ax.set_xticks([x - 0.5 for x in range(25)], minor=True)
        ax.set_yticks([y - 0.5 for y in range(len(days) + 1)], minor=True)
        ax.grid(which='minor', color=THEME['surface'], linewidth=2)
        ax.tick_params(which='both', length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_xlabel('Hora do dia')

        peak_val, peak_d, peak_h = max(
            (v, di, h) for di, row in enumerate(matrix) for h, v in enumerate(row)
        )
        total = sum(sum(row) for row in matrix)
        _titles(ax, 'Atividade por dia e hora',
                f'{_fmt(total)} logs · pico: {day_labels[peak_d]} às {peak_h:02d}h '
                f'({_fmt(peak_val)} logs)')

        cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.015)
        cbar.outline.set_visible(False)
        cbar.ax.tick_params(length=0, labelsize=8, colors=THEME['muted'])
        cbar.set_label('Logs por hora', color=THEME['muted'])
        cbar.locator = MaxNLocator(integer=True)
        cbar.update_ticks()
        fig.tight_layout()

        def _find(event):
            if event.xdata is None or event.ydata is None:
                return None
            h, di = int(round(event.xdata)), int(round(event.ydata))
            if not (0 <= h < 24 and 0 <= di < len(days)):
                return None
            return (h, di, f'{day_labels[di]} · {h:02d}:00–{h:02d}:59\n'
                           f'{_fmt(matrix[di][h])} logs')

        self._embed_canvas(fig, win, btn_frame, hover=(ax, _find))

    def _cleanup_charts(self):
        for win in self._chart_windows[:]:
            try:
                win.destroy()
            except Exception:
                logging.exception('Falha ao destruir janela de grafico')
        self._chart_windows.clear()
        if plt is not None:
            plt.close('all')
