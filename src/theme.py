from log_engine import (
    ALLOW_ACTIONS, BLOCK_ACTIONS, CRITICAL_LEVELS, INFO_LEVELS, NOTICE_LEVELS, WARNING_LEVELS,
)

BG_MAIN          = "#F0F2F7"
BG_CARD          = "#FFFFFF"
BG_ROW_ALT       = "#F7FAFC"
BG_TOOLBAR       = "#1E3148"
BG_NAV           = "#EAF0F8"
BG_STATUS        = "#E4ECF5"
BG_HEADING       = "#EDF2F8"
BG_HEADING_HOVER = "#DDE7F2"
BG_BUTTON        = "#2B6CB0"
BG_BUTTON_ACTIVE = "#1A56A0"
BG_TBTN          = "#2D4A6E"
BG_TBTN_ACTIVE   = "#3A5F85"
BG_INVALID       = "#FED7D7"
BG_HIGHLIGHT     = "#FEF08A"
BORDER_COLOR     = "#C8D5E0"
SEPARATOR_COLOR  = "#D1DBE8"
GRID_COLOR       = "#E6ECF2"
SCROLL_THUMB     = "#C3CFDC"
SCROLL_THUMB_HOVER = "#A9BBCC"
ACCENT           = BG_BUTTON
DANGER           = "#C53030"
FG_MAIN          = "#1A2535"
FG_ON_DARK       = "#EDF2F8"
FG_ON_DARK_MUTED = "#6B8CAE"
FG_MUTED         = "#718096"
FG_STATUS        = "#4A5568"
FG_BUTTON        = "#FFFFFF"

FONT_FAMILY      = 'Segoe UI'
FONT_NORMAL      = (FONT_FAMILY, 10)
FONT_BOLD        = (FONT_FAMILY, 10, 'bold')
FONT_SMALL       = (FONT_FAMILY, 9)
FONT_SMALL_BOLD  = (FONT_FAMILY, 9, 'bold')
FONT_CAPTION     = (FONT_FAMILY, 8, 'bold')
FONT_TINY        = (FONT_FAMILY, 8)
FONT_TITLE       = (FONT_FAMILY, 13, 'bold')
FONT_METRIC      = (FONT_FAMILY, 14, 'bold')
FONT_MONO        = ('Consolas', 10)
FONT_MONO_BOLD   = ('Consolas', 10, 'bold')

SEVERITY = {
    'critical': {'row_bg': '#FFE4E4', 'row_fg': '#9B2C2C', 'color': '#C53030'},
    'warning':  {'row_bg': '#FEF3C7', 'row_fg': '#92400E', 'color': '#D69E2E'},
    'notice':   {'row_bg': '#FDE8D8', 'row_fg': '#9A3412', 'color': '#DD6B20'},
    'info':     {'row_bg': '#DBEAFE', 'row_fg': '#1E40AF', 'color': '#2B6CB0'},
    'success':  {'row_bg': '#D1FAE5', 'row_fg': '#065F46', 'color': '#276749'},
}

LEVEL_CLASS = {
    **{lv: 'critical' for lv in CRITICAL_LEVELS},
    **{lv: 'warning' for lv in WARNING_LEVELS},
    **{lv: 'notice' for lv in NOTICE_LEVELS},
    **{lv: 'info' for lv in INFO_LEVELS},
}

ACTION_CLASS = {
    **{action: 'critical' for action in BLOCK_ACTIONS},
    **{action: 'success' for action in ALLOW_ACTIONS},
}

LEVEL_ORDER = [
    'emergency', 'emerg', 'alert', 'critical', 'crit', 'error', 'high',
    'warning', 'medium', 'notice', 'low',
    'information', 'info', 'debug',
]

LEVEL_SHADE = {
    'emergency': '#8B1A1A', 'emerg': '#8B1A1A', 'alert': '#8B1A1A',
    'critical': '#C53030', 'crit': '#C53030',
    'error': '#E05A5A',
    'high': '#F29191',
    'warning': '#A16207',
    'medium': '#D4A017',
    'notice': '#DD6B20',
    'low': '#1E4E8C',
    'information': '#3B82D6', 'info': '#3B82D6',
    'debug': '#8DB8EA',
}

FALLBACK_PALETTE = ['#6B46C1', '#B83280', '#0694A2', '#65A30D', '#1C64F2']


def sort_levels(levels):
    order_map = {lvl: i for i, lvl in enumerate(LEVEL_ORDER)}
    known = sorted((lv for lv in levels if lv in order_map), key=order_map.get)
    unknown = sorted(lv for lv in levels if lv not in order_map)
    return known + unknown


ROW_PRIORITY = ['critical', 'warning', 'notice', 'info', 'success']


def row_class(level, action):
    candidates = {
        LEVEL_CLASS.get((level or '').strip().lower()),
        ACTION_CLASS.get((action or '').strip().lower()),
    }
    for cls in ROW_PRIORITY:
        if cls in candidates:
            return cls
    return None


def level_color(level, index=0):
    if level in LEVEL_SHADE:
        return LEVEL_SHADE[level]
    cls = LEVEL_CLASS.get(level)
    if cls:
        return SEVERITY[cls]['color']
    return FALLBACK_PALETTE[index % len(FALLBACK_PALETTE)]


def fmt_int(n) -> str:
    return f'{int(n):,}'.replace(',', '.')


def fmt_dec(x, decimals=1) -> str:
    return f'{x:,.{decimals}f}'.replace(',', '\0').replace('.', ',').replace('\0', '.')


def fmt_pct(x, decimals=1) -> str:
    return f'{fmt_dec(x, decimals)}%'


def fmt_bytes(n) -> str:
    n = float(n)
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if abs(n) < 1024 or unit == 'TB':
            return f'{fmt_int(n)} {unit}' if unit == 'B' else f'{fmt_dec(n, 1)} {unit}'
        n /= 1024
