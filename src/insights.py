import ipaddress
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from statistics import median
from typing import Dict, Iterable, List, Optional, Tuple

from log_engine import ALLOW_ACTIONS, BLOCK_ACTIONS, CRITICAL_LEVELS
from theme import fmt_bytes, fmt_int, fmt_pct

HIGH, MEDIUM, INFO = 'alta', 'media', 'info'
SEVERITY_RANK = {HIGH: 0, MEDIUM: 1, INFO: 2}
SEVERITY_LABEL = {HIGH: 'ALTA', MEDIUM: 'MÉDIA', INFO: 'INFO'}
SEVERITY_RULES = {
    HIGH:   'algo passou, teve sucesso ou está exposto à internet — agir',
    MEDIUM: 'atividade suspeita contida ou que precisa ser verificada',
    INFO:   'contexto, sem indício de problema',
}

SCAN_WINDOW_MIN = 10
SCAN_PORTS = 15
SCAN_HOSTS = 20
SPRAY_USERS = 5
FAIL_WINDOW_MIN = 30
FAIL_BURST = 10
FAIL_BEFORE_SUCCESS = 5
FAIL_LOOKBACK_H = 6
LONG_SESSION_H = 12
BIG_SESSION_BYTES = 1024 ** 3
EXFIL_BYTES = 1024 ** 3
FLAP_GAP_MIN = 30
FLAP_DOWNS = 3
OFF_HOURS = (6, 22)
ALLOWED_ACTIONS = ALLOW_ACTIONS | {'close', 'timeout', 'server-rst', 'client-rst', 'start'}

_WEEKDAYS = ['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom']
_EMPTY_USERS = {'', 'n/a', 'none', '-'}
_SITE_TUNNEL_TYPES = {'ipsec', 'ipsec-ike'}

WEB_PORTS = {'80', '443', '8080', '8443'}
INBOUND_BURST = 30
INBOUND_BURST_WEB = 300
INBOUND_SPIKE_MIN = 100
CLIENT_PORTS = {'53', '80', '123', '443', '853', '3478', '8080', '8443'}

SENSITIVE_PORTS = {
    '3389': 'RDP', '445': 'SMB', '139': 'SMB', '23': 'Telnet', '22': 'SSH', '21': 'FTP',
    '5900': 'VNC', '3306': 'MySQL', '1433': 'SQL Server', '5432': 'PostgreSQL', '161': 'SNMP',
}

_SERVICE_MAP = {
    'Web':    {'http', 'https', 'http_proxy', 'ssl', 'web'},
    'DNS':    {'dns'},
    'SSH':    {'ssh'},
    'RDP':    {'rdp', 'ms-rdp', 'microsoft-rdp'},
    'ICMP':   {'icmp', 'ping', 'all_icmp'},
    'FTP':    {'ftp', 'ftp-data'},
    'SMTP':   {'smtp', 'smtps', 'submission'},
    'Email':  {'imap', 'imaps', 'pop3', 'pop3s'},
    'SMB':    {'smb', 'netbios-ssn', 'microsoft-ds', 'samba'},
    'Telnet': {'telnet'},
    'NTP':    {'ntp'},
    'SNMP':   {'snmp'},
    'LDAP':   {'ldap', 'ldaps'},
    'VPN':    {'ipsec', 'isakmp', 'openvpn', 'l2tp', 'pptp', 'ssl-vpn'},
}

_PORT_MAP = {
    '80': 'Web', '443': 'Web', '8080': 'Web', '8443': 'Web',
    '53': 'DNS', '22': 'SSH', '3389': 'RDP', '21': 'FTP', '20': 'FTP',
    '25': 'SMTP', '465': 'SMTP', '587': 'SMTP',
    '143': 'Email', '993': 'Email', '110': 'Email', '995': 'Email',
    '445': 'SMB', '139': 'SMB', '23': 'Telnet', '123': 'NTP',
    '161': 'SNMP', '162': 'SNMP', '389': 'LDAP', '636': 'LDAP',
    '500': 'VPN', '1701': 'VPN', '1194': 'VPN', '4500': 'VPN',
}

Filter = Tuple[str, str, str]


@dataclass
class Link:
    filters: Tuple[Filter, ...] = ()
    period: Optional[Tuple[datetime, datetime]] = None


@dataclass
class Finding:
    severity: str
    title: str
    detail: str
    link: Optional[Link] = None


@dataclass
class Item:
    label: str
    value: str = ''
    note: str = ''
    link: Optional[Link] = None


@dataclass
class Section:
    title: str
    items: List[Item]
    caption: str = ''


@dataclass
class Report:
    total: int
    period: Optional[Tuple[datetime, datetime]]
    kpis: List[Tuple[str, str, str]] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)
    sections: List[Section] = field(default_factory=list)
    not_applicable: List[str] = field(default_factory=list)


def _low(log: dict, key: str) -> str:
    return str(log.get(key, '')).strip().lower()


def _src(log: dict) -> Optional[Tuple[str, str]]:
    for key in ('srcip', 'remip'):
        value = log.get(key)
        if value:
            return key, value
    return None


def _user(log: dict) -> str:
    user = str(log.get('user') or log.get('xauthuser') or '').strip()
    return '' if user.lower() in _EMPTY_USERS else user


def _is_public(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip).is_global
    except ValueError:
        return False


def _num(value) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0


def _floor(dt: datetime, minutes: int) -> datetime:
    total = (dt.hour * 60 + dt.minute) // minutes * minutes
    return dt.replace(hour=total // 60, minute=total % 60, second=0, microsecond=0)


def _fmt_dt(dt: datetime) -> str:
    return f'{_WEEKDAYS[dt.weekday()]} {dt:%d/%m %H:%M}'


def _fmt_span(start: datetime, end: datetime) -> str:
    if start.date() == end.date():
        return f'{_fmt_dt(start)}–{end:%H:%M}'
    return f'{_fmt_dt(start)} → {_fmt_dt(end)}'


def _fmt_duration(seconds: float) -> str:
    seconds = int(seconds)
    hours, rest = divmod(seconds, 3600)
    minutes = rest // 60
    if hours:
        return f'{hours}h{minutes:02d}'
    return f'{minutes} min' if minutes else f'{seconds} s'


def _plural(n: int, one: str, many: str) -> str:
    return f'{fmt_int(n)} {one if n == 1 else many}'


def _max_window(times: List[datetime], minutes: int) -> Tuple[int, Optional[datetime], Optional[datetime]]:
    best, best_start, best_end = 0, None, None
    span = timedelta(minutes=minutes)
    left = 0
    for right, t in enumerate(times):
        while t - times[left] > span:
            left += 1
        if right - left + 1 > best:
            best, best_start, best_end = right - left + 1, times[left], t
    return best, best_start, best_end


def _pad(period: Tuple[datetime, datetime]) -> Tuple[datetime, datetime]:
    start, end = period
    return start.replace(second=0, microsecond=0), end.replace(second=59, microsecond=0)


def _bucket_minutes(span: timedelta) -> int:
    if span <= timedelta(hours=2):
        return 5
    if span <= timedelta(hours=12):
        return 15
    if span <= timedelta(days=60):
        return 60
    return 360


def _describe(log: dict) -> str:
    return str(log.get('logdesc') or log.get('action') or log.get('msg') or '—')


class _Context:
    def __init__(self, logs: list, columns: Iterable[str]):
        self.logs = logs
        self.cols = set(columns)
        self.report = Report(total=len(logs), period=None)
        self.dts = sorted(log['_dt'] for log in logs if log.get('_dt'))
        if self.dts:
            self.report.period = (self.dts[0], self.dts[-1])
        self.has_src = bool(self.cols & {'srcip', 'remip'})
        self.flagged_users = set()
        self.spikes: List[Finding] = []

    def has(self, *fields: str) -> bool:
        return all(f in self.cols for f in fields)

    def finding(self, severity: str, title: str, detail: str, link: Optional[Link] = None):
        self.report.findings.append(Finding(severity, title, detail, link))

    def section(self, title: str, items: List[Item], caption: str = ''):
        if items:
            self.report.sections.append(Section(title, items, caption))

    def skip(self, name: str):
        self.report.not_applicable.append(name)


def analyze(logs: list, columns: Optional[Iterable[str]] = None) -> Report:
    if columns is None:
        columns = {k for log in logs for k in log if k != '_dt'}
    ctx = _Context(logs, columns)
    if not logs:
        return ctx.report
    for step in (_overview, _composition, _spikes, _vpn, _ipsec, _scans, _inbound,
                 _blocked_sources, _ips, _antivirus, _webfilter, _admin, _exfiltration,
                 _criticality, _traffic_types, _countries, _policies, _apps, _top_talkers,
                 _spike_findings):
        step(ctx)
    ctx.report.findings.sort(key=lambda f: SEVERITY_RANK[f.severity])
    return ctx.report


def _overview(ctx: _Context):
    logs, total = ctx.logs, len(ctx.logs)
    kpis = [('Registros', fmt_int(total), '')]
    if ctx.has('action'):
        blocks = sum(1 for log in logs if _low(log, 'action') in BLOCK_ACTIONS)
        kpis.append(('Bloqueios', fmt_int(blocks), fmt_pct(blocks / total * 100)))
    if ctx.has('level'):
        crit = sum(1 for log in logs if _low(log, 'level') in CRITICAL_LEVELS)
        kpis.append(('Críticos / erros', fmt_int(crit), fmt_pct(crit / total * 100)))
    if ctx.has_src:
        kpis.append(('Origens distintas', fmt_int(len({s[1] for log in logs if (s := _src(log))})), ''))
    if ctx.has('dstip'):
        kpis.append(('Destinos distintos', fmt_int(len({log['dstip'] for log in logs if log.get('dstip')})), ''))
    if ctx.has('user'):
        users = {u for log in logs if (u := _user(log)) and not _is_login_fail(log)}
        kpis.append(('Usuários distintos', fmt_int(len(users)), ''))
    ctx.report.kpis = kpis


def _composition(ctx: _Context):
    if not ctx.has('type'):
        return
    counter = Counter((log.get('type', ''), log.get('subtype', '')) for log in ctx.logs if log.get('type'))
    total = sum(counter.values()) or 1
    items = []
    for (typ, sub), n in counter.most_common(8):
        filters = [('type', '==', typ)] + ([('subtype', '==', sub)] if sub else [])
        items.append(Item(f'{typ} / {sub}' if sub else typ, fmt_int(n),
                          fmt_pct(n / total * 100), Link(tuple(filters))))
    ctx.section('Composição do arquivo', items, 'Tipos de log (type / subtype)')


def _spikes(ctx: _Context):
    dts = ctx.dts
    if len(dts) < 20:
        ctx.skip('Picos de volume')
        return
    minutes = _bucket_minutes(dts[-1] - dts[0])
    step = timedelta(minutes=minutes)
    counts = Counter(_floor(dt, minutes) for dt in dts)
    first, last = _floor(dts[0], minutes), _floor(dts[-1], minutes)
    series = []
    cursor = first
    while cursor <= last:
        series.append(counts.get(cursor, 0))
        cursor += step
    if len(series) < 6:
        ctx.skip('Picos de volume (período curto demais)')
        return
    typical = max(sorted(series)[int(0.9 * (len(series) - 1))], 1)
    threshold = max(20, 3 * typical)
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    top_buckets = {b for b, _ in top}
    dominant: Dict[datetime, Counter] = defaultdict(Counter)
    for log in ctx.logs:
        dt = log.get('_dt')
        if dt:
            bucket = _floor(dt, minutes)
            if bucket in top_buckets:
                dominant[bucket][_describe(log)] += 1
    items = []
    for bucket, n in top:
        end = bucket + step - timedelta(seconds=1)
        what, what_n = dominant[bucket].most_common(1)[0]
        note = f'{_fmt_ratio(n / typical)} o típico · predomina: {what} ({fmt_pct(what_n / n * 100, 0)})'
        link = Link(period=(bucket, end))
        items.append(Item(_fmt_span(bucket, end), _plural(n, 'registro', 'registros'), note, link))
        if n >= threshold:
            ctx.spikes.append(Finding(
                MEDIUM, f'Pico anômalo de volume em {_fmt_span(bucket, end)}',
                f'{_plural(n, "registro", "registros")}, {_fmt_ratio(n / typical)} o volume típico · '
                f'predomina: {what} ({fmt_pct(what_n / n * 100, 0)})', link))
    ctx.section('Volume ao longo do tempo', items,
                f'Intervalos de {minutes} min · volume típico (percentil 90): {fmt_int(typical)} por intervalo')


def _spike_findings(ctx: _Context):
    explained = [f.link.period for f in ctx.report.findings if f.link and f.link.period]
    for spike in ctx.spikes:
        start, end = spike.link.period
        if not any(s <= end and start <= e for s, e in explained):
            ctx.report.findings.append(spike)


def _fmt_ratio(ratio: float) -> str:
    return f'{ratio:.0f}×' if ratio >= 10 else f'{ratio:.1f}×'.replace('.', ',')


def _is_vpn(log: dict) -> bool:
    return (_low(log, 'subtype') == 'vpn' or 'vpn' in _low(log, 'logdesc')
            or _low(log, 'action') in {'ssl-login-fail', 'ssl-new-con', 'tunnel-up', 'tunnel-down'})


def _is_site_tunnel(log: dict) -> bool:
    return bool(log.get('vpntunnel')) and not _user(log) and (
        _low(log, 'tunneltype') in _SITE_TUNNEL_TYPES or not log.get('tunneltype'))


def _is_login_fail(log: dict) -> bool:
    action, desc = _low(log, 'action'), _low(log, 'logdesc')
    return 'login-fail' in action or ('login fail' in desc and 'admin' not in desc)


def _remote(log: dict) -> str:
    return str(log.get('remip') or log.get('srcip') or '')


@dataclass
class _Session:
    user: str
    ip: str
    start: datetime
    end: datetime
    bytes: int
    closed: bool


def _vpn(ctx: _Context):
    vpn_logs = [log for log in ctx.logs if _is_vpn(log) and not _is_site_tunnel(log)]
    if not vpn_logs:
        ctx.skip('Acessos VPN')
        return
    oks, fails, downs = [], [], []
    for log in vpn_logs:
        action = _low(log, 'action')
        if _is_login_fail(log):
            fails.append(log)
        elif action == 'tunnel-up' and _user(log):
            oks.append(log)
        elif action == 'tunnel-down' and _user(log):
            downs.append(log)
    if not oks and not fails:
        ctx.skip('Acessos VPN')
        return

    sessions = _vpn_sessions(oks, downs, ctx.dts[-1] if ctx.dts else None)
    fail_action = Counter(log.get('action', '') for log in fails).most_common(1)
    fail_filter = (('action', '==', fail_action[0][0]),) if fail_action else ()
    ok_filter = (('action', '==', 'tunnel-up'),)

    attempts = len(oks) + len(fails)
    items = [
        Item('Logins com sucesso', fmt_int(len(oks)), '', Link(ok_filter)),
        Item('Falhas de login', fmt_int(len(fails)),
             f'{fmt_pct(len(fails) / attempts * 100)} das tentativas' if attempts else '',
             Link(fail_filter) if fails else None),
        Item('Usuários distintos', fmt_int(len({_user(l) for l in oks})), 'com login bem-sucedido'),
        Item('IPs remotos distintos', fmt_int(len({_remote(l) for l in oks + fails if _remote(l)}))),
    ]
    closed = [s for s in sessions if s.closed]
    if closed:
        avg = sum((s.end - s.start).total_seconds() for s in closed) / len(closed)
        items.append(Item('Duração média das sessões', _fmt_duration(avg), f'{fmt_int(len(closed))} sessões encerradas'))
        total_bytes = sum(s.bytes for s in closed)
        if total_bytes:
            items.append(Item('Volume transferido', fmt_bytes(total_bytes)))
    ctx.section('Acessos VPN', items, 'Logins de usuários via SSL VPN / IPsec dial-up')

    spray_ips = _vpn_password_attacks(ctx, fails, oks, fail_filter)
    _vpn_success_after_fail(ctx, oks, fails, spray_ips)
    _vpn_off_hours(ctx, oks)
    _vpn_new_ips(ctx, oks)
    _vpn_sessions_anomalies(ctx, sessions)

    by_user = Counter(_user(l) or l.get('user', '') for l in fails if not spray_ips or _remote(l) not in spray_ips)
    fail_items = [Item(u, _plural(n, 'falha', 'falhas'), '', Link((('user', '==', u),) + fail_filter))
                  for u, n in by_user.most_common(5) if u]
    ctx.section('Usuários com mais falhas de login', fail_items,
                'Desconsiderando os IPs de ataque de senhas' if spray_ips else '')
    by_ip = Counter(_remote(l) for l in fails if _remote(l))
    ip_field = 'remip' if ctx.has('remip') else 'srcip'
    ip_items = []
    for ip, n in by_ip.most_common(5):
        users = len({l.get('user', '') for l in fails if _remote(l) == ip})
        note = f'{_plural(users, "usuário tentado", "usuários tentados")} · {"público" if _is_public(ip) else "privado"}'
        ip_items.append(Item(ip, _plural(n, 'falha', 'falhas'), note, Link(((ip_field, '==', ip),))))
    ctx.section('IPs remotos com mais falhas de login', ip_items)


def _vpn_sessions(oks: list, downs: list, file_end: Optional[datetime]) -> List[_Session]:
    sessions, closed_ids = [], set()
    for log in downs:
        end = log.get('_dt')
        if not end:
            continue
        duration = _num(log.get('duration'))
        sessions.append(_Session(_user(log), _remote(log), end - timedelta(seconds=duration), end,
                                 _num(log.get('sentbyte')) + _num(log.get('rcvdbyte')), True))
        if log.get('tunnelid'):
            closed_ids.add(log['tunnelid'])
    for log in oks:
        start = log.get('_dt')
        if start and log.get('tunnelid') and log['tunnelid'] not in closed_ids and file_end:
            sessions.append(_Session(_user(log), _remote(log), start, file_end, 0, False))
    return sessions


def _vpn_password_attacks(ctx: _Context, fails: list, oks: list, fail_filter) -> set:
    ip_field = 'remip' if ctx.has('remip') else 'srcip'
    by_ip: Dict[str, list] = defaultdict(list)
    for log in fails:
        if log.get('_dt') and _remote(log):
            by_ip[_remote(log)].append(log)
    spray_ips = set()
    ok_ips = {_remote(l) for l in oks}
    for ip, entries in by_ip.items():
        entries.sort(key=lambda l: l['_dt'])
        burst, start, end = _max_window([l['_dt'] for l in entries], FAIL_WINDOW_MIN)
        users = {l.get('user', '') for l in entries}
        if burst < FAIL_BURST or len(users) < SPRAY_USERS:
            continue
        spray_ips.add(ip)
        unknown = sum(1 for l in entries if 'unknown' in _low(l, 'reason'))
        first, last = entries[0]['_dt'], entries[-1]['_dt']
        detail = (f'{_plural(len(entries), "falha", "falhas")} contra {fmt_int(len(users))} usuários'
                  f'{f" ({fmt_int(unknown)} tentativas com usuário inexistente)" if unknown else ""}'
                  f' entre {_fmt_span(first, last)}'
                  f'{" · IP público" if _is_public(ip) else ""}'
                  + (' — houve login com sucesso deste IP' if ip in ok_ips else ' — nenhum login teve sucesso'))
        ctx.finding(HIGH if ip in ok_ips else MEDIUM, f'Ataque de senhas (password spraying) de {ip}', detail,
                    Link(((ip_field, '==', ip),), _pad((first, last))))

    by_user: Dict[str, list] = defaultdict(list)
    for log in fails:
        user = log.get('user', '')
        if log.get('_dt') and user and _remote(log) not in spray_ips:
            by_user[user].append(log)
    for user, entries in by_user.items():
        entries.sort(key=lambda l: l['_dt'])
        burst, start, end = _max_window([l['_dt'] for l in entries], FAIL_WINDOW_MIN)
        if burst < FAIL_BURST:
            continue
        ips = Counter(_remote(l) for l in entries)
        detail = (f'{_plural(burst, "falha", "falhas")} em até {FAIL_WINDOW_MIN} min ({_fmt_span(start, end)}), '
                  f'de {_plural(len(ips), "IP", "IPs")}: {", ".join(ip for ip, _ in ips.most_common(3))}')
        ctx.finding(MEDIUM, f'Força bruta contra o usuário {user}', detail,
                    Link((('user', '==', user),) + fail_filter, _pad((start, end))))
    return spray_ips


def _vpn_success_after_fail(ctx: _Context, oks: list, fails: list, spray_ips: set):
    fail_by_user: Dict[str, List[datetime]] = defaultdict(list)
    fail_by_ip: Dict[str, List[datetime]] = defaultdict(list)
    for log in fails:
        if log.get('_dt'):
            if _remote(log) not in spray_ips:
                fail_by_user[str(log.get('user', '')).lower()].append(log['_dt'])
            fail_by_ip[_remote(log)].append(log['_dt'])
    for lst in list(fail_by_user.values()) + list(fail_by_ip.values()):
        lst.sort()
    lookback = timedelta(hours=FAIL_LOOKBACK_H)
    reported = set()
    ip_field = 'remip' if ctx.has('remip') else 'srcip'
    for log in sorted((l for l in oks if l.get('_dt')), key=lambda l: l['_dt']):
        dt, user, ip = log['_dt'], _user(log), _remote(log)
        if (user, ip) in reported:
            continue
        n_user = _count_between(fail_by_user.get(user.lower(), []), dt - lookback, dt)
        n_ip = _count_between(fail_by_ip.get(ip, []), dt - lookback, dt)
        if max(n_user, n_ip) < FAIL_BEFORE_SUCCESS:
            continue
        reported.add((user, ip))
        ctx.flagged_users.add(user)
        parts = []
        if n_user:
            parts.append(f'{_plural(n_user, "falha", "falhas")} do usuário')
        if n_ip:
            parts.append(f'{_plural(n_ip, "falha", "falhas")} vindas deste IP')
        ctx.finding(HIGH, f'Login bem-sucedido após falhas: {user}',
                    f'Entrou em {_fmt_dt(dt)} de {ip} depois de {" e ".join(parts)} nas {FAIL_LOOKBACK_H} h anteriores'
                    f' — possível credencial comprometida',
                    Link((('user', '==', user), (ip_field, '==', ip))))


def _count_between(times: List[datetime], start: datetime, end: datetime) -> int:
    return bisect_left(times, end) - bisect_left(times, start)


def _vpn_off_hours(ctx: _Context, oks: list):
    night: Dict[str, List[datetime]] = defaultdict(list)
    weekend: Dict[str, int] = Counter()
    for log in oks:
        dt = log.get('_dt')
        if not dt:
            continue
        if dt.hour < OFF_HOURS[0] or dt.hour >= OFF_HOURS[1]:
            night[_user(log)].append(dt)
        elif dt.weekday() >= 5:
            weekend[_user(log)] += 1
    for user, times in sorted(night.items()):
        times.sort()
        shown = ', '.join(_fmt_dt(t) for t in times[:3]) + (' …' if len(times) > 3 else '')
        ctx.finding(MEDIUM, f'Acesso VPN de madrugada: {user}',
                    f'{_plural(len(times), "login", "logins")} entre {OFF_HOURS[1]}h e {OFF_HOURS[0]}h: {shown}',
                    Link((('user', '==', user), ('action', '==', 'tunnel-up'))))
    if weekend:
        ctx.section('Logins no fim de semana (horário comercial)',
                    [Item(u, _plural(n, 'login', 'logins'), '', Link((('user', '==', u), ('action', '==', 'tunnel-up'))))
                     for u, n in weekend.most_common(8)],
                    'Informativo — confirme se é esperado para estes usuários')


def _vpn_new_ips(ctx: _Context, oks: list):
    per_user: Dict[str, Counter] = defaultdict(Counter)
    first_seen: Dict[Tuple[str, str], datetime] = {}
    for log in oks:
        user, ip, dt = _user(log), _remote(log), log.get('_dt')
        per_user[user][ip] += 1
        if dt and ((user, ip) not in first_seen or dt < first_seen[(user, ip)]):
            first_seen[(user, ip)] = dt
    ip_field = 'remip' if ctx.has('remip') else 'srcip'
    items = []
    for user, ips in sorted(per_user.items()):
        total = sum(ips.values())
        for ip, n in ips.items():
            if n == 1 and total - n >= 3 and user not in ctx.flagged_users:
                when = first_seen.get((user, ip))
                usual = ', '.join(i for i, _ in ips.most_common(2) if i != ip)
                items.append(Item(f'{user} · {ip}', _fmt_dt(when) if when else '',
                                  f'outros {fmt_int(total - n)} logins de {usual}',
                                  Link((('user', '==', user), (ip_field, '==', ip)))))
    if items:
        users = len({i.label.split(' · ')[0] for i in items})
        ctx.finding(INFO, f'{_plural(users, "usuário conectou", "usuários conectaram")} de um IP usado uma única vez',
                    'Normal para quem alterna redes (casa, 4G); relevante se coincidir com outros achados. '
                    'Veja a seção "IPs usados uma única vez".')
    ctx.section('IPs usados uma única vez', items,
                'Usuários com ao menos 3 logins de outros IPs')


def _vpn_sessions_anomalies(ctx: _Context, sessions: List[_Session]):
    by_user: Dict[str, List[_Session]] = defaultdict(list)
    for s in sessions:
        by_user[s.user].append(s)
    for user, items in sorted(by_user.items()):
        items.sort(key=lambda s: s.start)
        for i, a in enumerate(items):
            b = next((b for b in items[i + 1:] if b.start < a.end and b.ip != a.ip), None)
            if b:
                ctx.finding(MEDIUM, f'Sessões VPN simultâneas de IPs diferentes: {user}',
                            f'{a.ip} ({_fmt_span(a.start, a.end)}) e {b.ip} (a partir de {_fmt_dt(b.start)})',
                            Link((('user', '==', user),), _pad((a.start, max(a.end, b.end)))))
                break
    closed = [s for s in sessions if s.closed]
    for s in closed:
        hours = (s.end - s.start).total_seconds() / 3600
        if hours >= LONG_SESSION_H:
            ctx.finding(INFO, f'Sessão VPN longa: {s.user}',
                        f'{_fmt_duration((s.end - s.start).total_seconds())} conectado ({_fmt_span(s.start, s.end)}) de {s.ip}',
                        Link((('user', '==', s.user),), _pad((s.start, s.end))))
    volumes = [s.bytes for s in closed if s.bytes]
    if len(volumes) >= 5:
        limit = max(BIG_SESSION_BYTES, 10 * median(volumes))
        for s in closed:
            if s.bytes >= limit:
                ctx.finding(MEDIUM, f'Volume alto em sessão VPN: {s.user}',
                            f'{fmt_bytes(s.bytes)} em {_fmt_duration((s.end - s.start).total_seconds())} '
                            f'({_fmt_span(s.start, s.end)}) de {s.ip} · mediana das sessões: {fmt_bytes(median(volumes))}',
                            Link((('user', '==', s.user),), _pad((s.start, s.end))))


def _ipsec(ctx: _Context):
    tunnels: Dict[str, Dict[str, list]] = defaultdict(lambda: {'up': [], 'down': [], 'error': []})
    for log in ctx.logs:
        name = log.get('vpntunnel')
        if not name or not log.get('_dt') or _user(log):
            continue
        action, status = _low(log, 'action'), _low(log, 'status')
        if action in ('tunnel-up', 'phase2-up'):
            tunnels[name]['up'].append(log['_dt'])
        elif action in ('tunnel-down', 'phase2-down'):
            tunnels[name]['down'].append(log['_dt'])
        elif 'error' in status or 'fail' in status or _low(log, 'level') in CRITICAL_LEVELS:
            tunnels[name]['error'].append(log['_dt'])
    if not tunnels:
        ctx.skip('Túneis IPsec')
        return
    items = []
    for name, ev in sorted(tunnels.items(), key=lambda kv: -len(kv[1]['down'])):
        downs, errors = sorted(ev['down']), sorted(ev['error'])
        items.append(Item(name, _plural(len(downs), 'queda', 'quedas'),
                          f'{_plural(len(errors), "erro", "erros")} de negociação · {_plural(len(ev["up"]), "conexão", "conexões")}',
                          Link((('vpntunnel', '==', name),))))
        cluster, best = [], []
        for t in downs:
            if cluster and t - cluster[-1] > timedelta(minutes=FLAP_GAP_MIN):
                cluster = []
            cluster.append(t)
            if len(cluster) > len(best):
                best = list(cluster)
        if len(best) >= FLAP_DOWNS:
            start, end = best[0], best[-1]
            n_err = sum(1 for t in errors if start <= t <= end + timedelta(minutes=FLAP_GAP_MIN))
            ctx.finding(MEDIUM, f'Túnel IPsec instável: {name}',
                        f'{_plural(len(best), "queda", "quedas")} e {_plural(n_err, "erro", "erros")} de negociação '
                        f'entre {_fmt_span(start, end)}',
                        Link((('vpntunnel', '==', name),), _pad((start, end + timedelta(minutes=FLAP_GAP_MIN)))))
    ctx.section('Túneis IPsec', items, 'Quedas e erros por túnel')


def _scan_direction(src: str, targets: Iterable[str]) -> str:
    if _is_public(src):
        return 'externa'
    targets = [t for t in targets if t]
    if targets and sum(1 for t in targets if _is_public(t)) * 2 > len(targets):
        return 'saida'
    return 'interna'


def _scans(ctx: _Context):
    if not (ctx.has_src and ctx.has('dstport')):
        ctx.skip('Varredura de portas / hosts')
        return
    ports = defaultdict(set)
    hosts = defaultdict(set)
    blocks, totals = Counter(), Counter()
    src_field = {}
    for log in ctx.logs:
        dt, src, port = log.get('_dt'), _src(log), log.get('dstport')
        if not (dt and src and port):
            continue
        window = _floor(dt, SCAN_WINDOW_MIN)
        src_field[src[1]] = src[0]
        dst = log.get('dstip', '')
        ports[(src[1], dst, window)].add(port)
        if dst:
            hosts[(src[1], port, window)].add(dst)
        totals[(src[1], window)] += 1
        if _low(log, 'action') in BLOCK_ACTIONS:
            blocks[(src[1], window)] += 1
    best: Dict[str, tuple] = {}
    for (ip, dst, window), found in ports.items():
        if len(found) >= SCAN_PORTS and len(found) > best.get(ip, (0,))[0]:
            best[ip] = (len(found), 'portas', dst, window, _scan_direction(ip, [dst]))
    for (ip, port, window), found in hosts.items():
        direction = _scan_direction(ip, found)
        if direction == 'saida' and port in CLIENT_PORTS:
            continue
        if len(found) >= SCAN_HOSTS and len(found) > best.get(ip, (0,))[0]:
            best[ip] = (len(found), 'hosts', port, window, direction)
    items = []
    for ip, (n, kind, target, window, direction) in sorted(best.items(), key=lambda kv: -kv[1][0])[:10]:
        end = window + timedelta(minutes=SCAN_WINDOW_MIN) - timedelta(seconds=1)
        blocked = blocks[(ip, window)] / max(totals[(ip, window)], 1) * 100
        if kind == 'portas':
            what = f'{fmt_int(n)} portas distintas{f" em {target}" if target else ""}'
        else:
            what = f'{fmt_int(n)} hosts distintos na porta {target}'
        span = f'em {SCAN_WINDOW_MIN} min ({_fmt_span(window, end)}) · {fmt_pct(blocked, 0)} bloqueado'
        if direction == 'externa':
            severity = MEDIUM if blocked >= 95 else HIGH
            title = f'Varredura de {kind} vinda da internet: {ip}'
            hint = ('contida pelo firewall' if severity == MEDIUM
                    else 'parte das conexões foi permitida — verifique o que respondeu')
        elif direction == 'interna':
            severity = HIGH
            title = f'Varredura de {kind} na rede interna: {ip}'
            hint = 'possível movimento lateral ou máquina comprometida'
        else:
            severity = MEDIUM
            title = (f'Muitas portas para um destino externo: {ip}' if kind == 'portas'
                     else f'Muitos destinos externos na porta {target}: {ip}')
            hint = 'verifique se é uma aplicação conhecida (VoIP, FTP passivo, backup, atualização)'
        link = Link(((src_field[ip], '==', ip),), (window, end))
        ctx.finding(severity, title, f'{what} {span} — {hint}', link)
        items.append(Item(ip, what, f'{_fmt_span(window, end)} · {fmt_pct(blocked, 0)} bloqueado', link))
    ctx.section('Padrões de varredura', items,
                f'≥ {SCAN_PORTS} portas no mesmo destino ou ≥ {SCAN_HOSTS} hosts na mesma porta em {SCAN_WINDOW_MIN} min '
                f'(ignora navegação normal: portas {", ".join(sorted(CLIENT_PORTS, key=int))} para a internet)')


def _inbound_target(log: dict, vips: Dict[Tuple[str, str], tuple]) -> Tuple[str, str, str, str]:
    dst, port = str(log.get('dstip') or ''), str(log.get('dstport') or '')
    tran = log.get('tranip')
    if tran and not _is_public(tran):
        if log.get('tranport'):
            return 'tranip', tran, 'tranport', str(log['tranport'])
        return 'tranip', tran, 'dstport', port
    return vips.get((dst, port), ('dstip', dst, 'dstport', port))


def _inbound(ctx: _Context):
    if not (ctx.has_src and ctx.has('dstport', 'action') and ctx.cols & {'dstip', 'tranip'}):
        ctx.skip('Tráfego de entrada')
        return
    vips: Dict[Tuple[str, str], tuple] = {}
    for log in ctx.logs:
        tran = log.get('tranip')
        if tran and log.get('dstip') and not _is_public(tran):
            vips.setdefault((str(log['dstip']), str(log.get('dstport') or '')), _inbound_target(log, {}))
    services: Dict[tuple, dict] = {}
    for log in ctx.logs:
        src = _src(log)
        if not src or not _is_public(src[1]):
            continue
        key = _inbound_target(log, vips)
        if not key[1] or not key[3]:
            continue
        action = _low(log, 'action')
        st = services.setdefault(key, {'allowed': 0, 'blocked': 0, 'sources': Counter(),
                                       'times': defaultdict(list), 'all': [], 'src_field': src[0]})
        if action in BLOCK_ACTIONS:
            st['blocked'] += 1
        elif action in ALLOWED_ACTIONS:
            st['allowed'] += 1
            st['sources'][src[1]] += 1
            if log.get('_dt'):
                st['times'][src[1]].append(log['_dt'])
                st['all'].append(log['_dt'])
    published = sorted(((k, v) for k, v in services.items() if v['allowed']), key=lambda kv: -kv[1]['allowed'])
    items = []
    for (field, server, port_field, port), st in published:
        name = SENSITIVE_PORTS.get(port)
        target = f'{server}:{port}'
        base = ((field, '==', server), (port_field, '==', port))
        n, sources = st['allowed'], st['sources']
        blocked = st['blocked'] / (st['allowed'] + st['blocked']) * 100
        items.append(Item(f'{target} ({name})' if name else target, _plural(n, 'conexão', 'conexões'),
                          f'{_plural(len(sources), "origem", "origens")} · {fmt_pct(blocked, 0)} bloqueado',
                          Link(base)))

        burst_src, burst = None, (0, None, None)
        for ip, times in st['times'].items():
            times.sort()
            found = _max_window(times, SCAN_WINDOW_MIN)
            if found[0] > burst[0]:
                burst_src, burst = ip, found
        limit = INBOUND_BURST_WEB if port in WEB_PORTS else INBOUND_BURST
        has_burst = burst[0] >= limit
        burst_text = (f'{burst_src} abriu {fmt_int(burst[0])} conexões em até {SCAN_WINDOW_MIN} min '
                      f'({_fmt_span(burst[1], burst[2])})') if has_burst else ''
        burst_link = Link(base + ((st['src_field'], '==', burst_src),), _pad((burst[1], burst[2]))) if has_burst else None

        if name:
            if has_burst:
                detail = f'{burst_text} — possível força bruta'
                if len(sources) > 1:
                    detail += f' · {_plural(n, "conexão", "conexões")} de {fmt_int(len(sources))} IPs públicos no total'
            else:
                top = ', '.join(ip for ip, _ in sources.most_common(3))
                detail = (f'{_plural(n, "conexão permitida", "conexões permitidas")} de '
                          f'{_plural(len(sources), "IP público", "IPs públicos")}: {top}')
            ctx.finding(HIGH, f'{name} ({target}) acessível a partir da internet', detail, burst_link or Link(base))
        elif has_burst:
            ctx.finding(MEDIUM, f'Possível força bruta contra {target}', burst_text, burst_link)

        spike = _service_spike(ctx, sorted(st['all']))
        if spike and not (has_burst and burst[1] <= spike[1] and spike[0] <= burst[2]):
            start, end, count, ratio = spike
            ctx.finding(MEDIUM, f'Pico de acessos a {target}',
                        f'{_plural(count, "conexão", "conexões")} em {_fmt_span(start, end)}, '
                        f'{_fmt_ratio(ratio)} o normal para este serviço',
                        Link(base, (start, end)))
    ctx.section('Serviços publicados na internet', items[:8], 'Conexões permitidas vindas de IPs públicos')


def _service_spike(ctx: _Context, times: List[datetime]) -> Optional[tuple]:
    if len(times) < INBOUND_SPIKE_MIN or not ctx.dts:
        return None
    minutes = _bucket_minutes(ctx.dts[-1] - ctx.dts[0])
    step = timedelta(minutes=minutes)
    counts = Counter(_floor(t, minutes) for t in times)
    first, last = _floor(ctx.dts[0], minutes), _floor(ctx.dts[-1], minutes)
    series, cursor = [], first
    while cursor <= last:
        series.append(counts.get(cursor, 0))
        cursor += step
    if len(series) < 6:
        return None
    typical = max(sorted(series)[int(0.9 * (len(series) - 1))], 1)
    bucket, count = max(counts.items(), key=lambda kv: kv[1])
    if count < max(INBOUND_SPIKE_MIN, 5 * typical):
        return None
    return bucket, bucket + step - timedelta(seconds=1), count, count / typical


def _blocked_sources(ctx: _Context):
    if not (ctx.has_src and ctx.has('action')):
        ctx.skip('Origens mais bloqueadas')
        return
    stats: Dict[Tuple[str, str], dict] = {}
    total_blocks = 0
    for log in ctx.logs:
        if _low(log, 'action') not in BLOCK_ACTIONS:
            continue
        src = _src(log)
        if not src:
            continue
        total_blocks += 1
        st = stats.setdefault(src, {'n': 0, 'dst': set(), 'ports': Counter(), 'first': None, 'last': None})
        st['n'] += 1
        if log.get('dstip'):
            st['dst'].add(log['dstip'])
        if log.get('dstport'):
            st['ports'][log['dstport']] += 1
        dt = log.get('_dt')
        if dt:
            st['first'] = dt if st['first'] is None or dt < st['first'] else st['first']
            st['last'] = dt if st['last'] is None or dt > st['last'] else st['last']
    if not total_blocks:
        return
    items = []
    ranked = sorted(stats.items(), key=lambda kv: -kv[1]['n'])
    for (fld, ip), st in ranked[:5]:
        pct = st['n'] / total_blocks * 100
        parts = [f'{fmt_pct(pct)} dos bloqueios']
        if st['dst']:
            parts.append(_plural(len(st['dst']), 'destino', 'destinos'))
        if st['ports']:
            port, _ = st['ports'].most_common(1)[0]
            parts.append(f'{_plural(len(st["ports"]), "porta", "portas")} (mais atingida: {port})')
        if st['first']:
            parts.append(_fmt_span(st['first'], st['last']))
        items.append(Item(ip, _plural(st['n'], 'bloqueio', 'bloqueios'), ' · '.join(parts),
                          Link(((fld, '==', ip),))))
    (fld, ip), st = ranked[0]
    share = st['n'] / total_blocks * 100
    if share >= 30 and st['n'] >= 50 and len(stats) > 1:
        ctx.finding(INFO, f'{ip} concentra {fmt_pct(share, 0)} dos bloqueios',
                    f'{_plural(st["n"], "bloqueio", "bloqueios")} de {fmt_int(total_blocks)} no arquivo',
                    Link(((fld, '==', ip),)))
    ctx.section('Origens mais bloqueadas', items, f'{fmt_int(total_blocks)} bloqueios no arquivo')


def _ips(ctx: _Context):
    if not ctx.has('attack'):
        ctx.skip('Ataques IPS')
        return
    attacks: Dict[str, dict] = {}
    for log in ctx.logs:
        name = log.get('attack')
        if not name:
            continue
        st = attacks.setdefault(name, {'n': 0, 'src': set(), 'passed': 0, 'sev': Counter()})
        st['n'] += 1
        src = _src(log)
        if src:
            st['src'].add(src[1])
        if _low(log, 'action') in {'pass', 'detected', 'monitored', 'accept', 'allow'}:
            st['passed'] += 1
        if log.get('severity'):
            st['sev'][_low(log, 'severity')] += 1
    if not attacks:
        return
    items = []
    for name, st in sorted(attacks.items(), key=lambda kv: -kv[1]['n'])[:8]:
        sev = st['sev'].most_common(1)[0][0] if st['sev'] else ''
        note = ' · '.join(p for p in (f'severidade {sev}' if sev else '',
                                      _plural(len(st['src']), 'origem', 'origens'),
                                      _plural(st['passed'], 'não bloqueado', 'não bloqueados') if st['passed'] else 'todos bloqueados') if p)
        link = Link((('attack', '==', name),))
        items.append(Item(name, _plural(st['n'], 'evento', 'eventos'), note, link))
        if st['passed']:
            ctx.finding(HIGH, f'Ataque IPS não bloqueado: {name}',
                        f'{_plural(st["passed"], "evento passou", "eventos passaram")} apenas com detecção '
                        f'({_plural(len(st["src"]), "origem", "origens")})', link)
    total = sum(st['n'] for st in attacks.values())
    ctx.finding(INFO, f'{_plural(len(attacks), "assinatura de IPS", "assinaturas de IPS")} detectadas',
                f'{_plural(total, "evento", "eventos")} no total; mais frequente: {items[0].label}')
    ctx.section('Ataques detectados (IPS)', items)


def _antivirus(ctx: _Context):
    if not ctx.has('virus'):
        ctx.skip('Antivírus')
        return
    viruses: Dict[str, dict] = {}
    for log in ctx.logs:
        name = log.get('virus')
        if not name:
            continue
        st = viruses.setdefault(name, {'n': 0, 'passed': 0, 'hosts': set()})
        st['n'] += 1
        if _low(log, 'action') in {'passthrough', 'monitored', 'pass', 'allow', 'accept'}:
            st['passed'] += 1
        host = log.get('dstip') or log.get('srcip')
        if host:
            st['hosts'].add(host)
    items = []
    for name, st in sorted(viruses.items(), key=lambda kv: -kv[1]['n']):
        link = Link((('virus', '==', name),))
        items.append(Item(name, _plural(st['n'], 'detecção', 'detecções'),
                          f'{_plural(len(st["hosts"]), "host", "hosts")} · '
                          + (_plural(st['passed'], 'não bloqueada', 'não bloqueadas') if st['passed'] else 'todas bloqueadas'), link))
        ctx.finding(HIGH if st['passed'] else MEDIUM,
                    f'{"Malware não bloqueado" if st["passed"] else "Malware detectado e bloqueado"}: {name}',
                    f'{_plural(st["n"], "detecção", "detecções")} envolvendo {_plural(len(st["hosts"]), "host", "hosts")}',
                    link)
    ctx.section('Antivírus', items[:8])


def _webfilter(ctx: _Context):
    if not ctx.has('catdesc'):
        ctx.skip('Filtro web')
        return
    blocked = Counter(log['catdesc'] for log in ctx.logs
                      if log.get('catdesc') and _low(log, 'action') in BLOCK_ACTIONS)
    ctx.section('Categorias web mais bloqueadas',
                [Item(cat, _plural(n, 'bloqueio', 'bloqueios'), '', Link((('catdesc', '==', cat),)))
                 for cat, n in blocked.most_common(8)])


def _admin(ctx: _Context):
    fails: Dict[str, List[datetime]] = defaultdict(list)
    fail_users: Dict[str, set] = defaultdict(set)
    ok = Counter()
    changes = Counter()
    for log in ctx.logs:
        desc = _low(log, 'logdesc')
        if 'admin' in desc and 'login' in desc:
            src = _src(log)
            ip = src[1] if src else '—'
            if 'fail' in desc or _low(log, 'status') == 'failed':
                fails[ip].append(log.get('_dt'))
                fail_users[ip].add(log.get('user', ''))
            else:
                ok[log.get('user', '—')] += 1
        elif log.get('cfgpath') or 'configured' in desc:
            changes[log.get('user', '—')] += 1
    if not (fails or ok or changes):
        ctx.skip('Administração do firewall')
        return
    items = []
    for ip, times in sorted(fails.items(), key=lambda kv: -len(kv[1])):
        link = Link(((('srcip' if ctx.has('srcip') else 'remip'), '==', ip),))
        items.append(Item(f'Falhas de login admin de {ip}', fmt_int(len(times)),
                          ', '.join(sorted(u for u in fail_users[ip] if u)), link))
        if len(times) >= FAIL_BEFORE_SUCCESS:
            ctx.finding(HIGH if _is_public(ip) else MEDIUM, f'Tentativas de login administrativo de {ip}',
                        f'{_plural(len(times), "falha", "falhas")} de login na administração do firewall'
                        + (' — a interface de administração está acessível pela internet' if _is_public(ip) else ''),
                        link)
    for user, n in ok.most_common(5):
        items.append(Item(f'Logins admin: {user}', fmt_int(n), '', Link((('user', '==', user),))))
    for user, n in changes.most_common(5):
        items.append(Item(f'Alterações de configuração: {user}', fmt_int(n), '', Link((('user', '==', user),))))
    if changes:
        ctx.finding(INFO, f'{_plural(sum(changes.values()), "alteração", "alterações")} de configuração',
                    f'Feitas por {", ".join(u for u, _ in changes.most_common(5))}')
    ctx.section('Administração do firewall', items)


def _exfiltration(ctx: _Context):
    if not (ctx.has('srcip', 'dstip', 'sentbyte')):
        ctx.skip('Envio de dados para a internet')
        return
    sent: Dict[str, Counter] = defaultdict(Counter)
    for log in ctx.logs:
        src, dst = log.get('srcip', ''), log.get('dstip', '')
        if src and dst and not _is_public(src) and _is_public(dst):
            n = _num(log.get('sentbyte'))
            if n:
                sent[src][dst] += n
    items = []
    for src, dsts in sorted(sent.items(), key=lambda kv: -sum(kv[1].values()))[:5]:
        total = sum(dsts.values())
        top_dst, top_n = dsts.most_common(1)[0]
        link = Link((('srcip', '==', src), ('dstip', '==', top_dst)))
        items.append(Item(src, fmt_bytes(total), f'principal destino: {top_dst} ({fmt_bytes(top_n)})', link))
        if top_n >= EXFIL_BYTES:
            ctx.finding(MEDIUM, f'Envio volumoso para a internet: {src}',
                        f'{fmt_bytes(top_n)} enviados para {top_dst} — confirme se é esperado (backup, nuvem)', link)
    ctx.section('Maiores envios para a internet', items, 'Bytes enviados (sentbyte) de IPs internos para IPs públicos')


def _criticality(ctx: _Context):
    if not ctx.has('level'):
        return
    crit = [log for log in ctx.logs if _low(log, 'level') in CRITICAL_LEVELS]
    if not crit:
        return
    by_level = Counter(_low(log, 'level') for log in crit)
    items = [Item(level.upper(), _plural(n, 'evento', 'eventos'),
                  f'predomina: {Counter(_describe(l) for l in crit if _low(l, "level") == level).most_common(1)[0][0]}',
                  Link((('level', '==', level),)))
             for level, n in by_level.most_common()]
    period = ctx.report.period
    if period and period[1] > period[0]:
        mid = period[0] + (period[1] - period[0]) / 2
        first = sum(1 for l in crit if l.get('_dt') and l['_dt'] < mid)
        second = sum(1 for l in crit if l.get('_dt') and l['_dt'] >= mid)
        items.append(Item('Distribuição no tempo', f'{fmt_int(first)} → {fmt_int(second)}',
                          f'1ª metade ({_fmt_span(period[0], mid)}) → 2ª metade ({_fmt_span(mid, period[1])})'))
        if second >= 20 and second >= 2 * max(first, 1):
            ctx.finding(MEDIUM, 'Eventos críticos em alta no fim do período',
                        f'{fmt_int(first)} na 1ª metade contra {fmt_int(second)} na 2ª metade do arquivo',
                        Link(period=(mid, period[1])))
    ctx.section('Eventos críticos e de erro', items, ', '.join(sorted(CRITICAL_LEVELS & set(by_level))))


def _traffic_types(ctx: _Context):
    if not (ctx.cols & {'service', 'dstport', 'proto'}):
        ctx.skip('Tipos de tráfego')
        return
    counter = Counter()
    for log in ctx.logs:
        svc, port, proto = _low(log, 'service'), str(log.get('dstport', '')).strip(), _low(log, 'proto')
        label = next((name for name, keys in _SERVICE_MAP.items() if svc in keys), None) if svc else None
        label = label or _PORT_MAP.get(port) or ('ICMP' if proto in ('1', 'icmp') else None) or (svc.upper() if svc else None)
        if label:
            counter[label] += 1
    total = sum(counter.values())
    ctx.section('Tipos de tráfego',
                [Item(label, fmt_int(n), fmt_pct(n / total * 100)) for label, n in counter.most_common(10)],
                'Pelo campo service ou pela porta de destino')


def _countries(ctx: _Context):
    if not ctx.has('srccountry'):
        ctx.skip('Países de origem')
        return
    blocked, allowed = Counter(), Counter()
    for log in ctx.logs:
        country = log.get('srccountry', '')
        if not country or country.lower() == 'reserved':
            continue
        action = _low(log, 'action')
        if action in BLOCK_ACTIONS:
            blocked[country] += 1
        elif action in ALLOWED_ACTIONS:
            allowed[country] += 1
    ctx.section('Países com mais bloqueios',
                [Item(c, _plural(n, 'bloqueio', 'bloqueios'), '', Link((('srccountry', '==', c),)))
                 for c, n in blocked.most_common(6)])
    ctx.section('Países com tráfego permitido',
                [Item(c, _plural(n, 'conexão', 'conexões'), '', Link((('srccountry', '==', c),)))
                 for c, n in allowed.most_common(6)], 'Origens externas (exclui endereços reservados)')


def _policies(ctx: _Context):
    if not ctx.has('policyid', 'action'):
        ctx.skip('Políticas')
        return
    blocked = Counter(str(log.get('policyid')) for log in ctx.logs
                      if log.get('policyid') not in (None, '') and _low(log, 'action') in BLOCK_ACTIONS)
    total = sum(blocked.values())
    ctx.section('Políticas que mais bloqueiam',
                [Item(f'Política {p}' + (' (bloqueio implícito)' if p == '0' else ''),
                      _plural(n, 'bloqueio', 'bloqueios'), fmt_pct(n / total * 100),
                      Link((('policyid', '==', p),)))
                 for p, n in blocked.most_common(6)])


def _apps(ctx: _Context):
    if not ctx.has('app'):
        ctx.skip('Aplicações')
        return
    hits, volume = Counter(), Counter()
    for log in ctx.logs:
        app = log.get('app')
        if app:
            hits[app] += 1
            volume[app] += _num(log.get('sentbyte')) + _num(log.get('rcvdbyte'))
    ctx.section('Aplicações mais usadas',
                [Item(a, _plural(n, 'sessão', 'sessões'), fmt_bytes(volume[a]) if volume[a] else '',
                      Link((('app', '==', a),)))
                 for a, n in hits.most_common(8)])


def _top_talkers(ctx: _Context):
    if not (ctx.has('srcip') and ctx.cols & {'sentbyte', 'rcvdbyte'}):
        return
    volume = Counter()
    for log in ctx.logs:
        ip = log.get('srcip')
        if ip:
            n = _num(log.get('sentbyte')) + _num(log.get('rcvdbyte'))
            if n:
                volume[ip] += n
    ctx.section('Origens com maior volume de dados',
                [Item(ip, fmt_bytes(n), '', Link((('srcip', '==', ip),))) for ip, n in volume.most_common(5)],
                'Bytes enviados + recebidos')


def report_text(report: Report, title: str) -> str:
    lines = [title, '=' * len(title)]
    if report.period:
        lines.append(f'Período: {report.period[0]:%Y-%m-%d %H:%M} → {report.period[1]:%Y-%m-%d %H:%M}')
    lines.append(' · '.join(f'{label}: {value}' + (f' ({sub})' if sub else '') for label, value, sub in report.kpis))
    lines += ['', 'ACHADOS', '-------']
    if report.findings:
        for f in report.findings:
            lines.append(f'[{SEVERITY_LABEL[f.severity]}] {f.title}')
            lines.append(f'    {f.detail}')
    else:
        lines.append('Nenhum achado relevante.')
    for section in report.sections:
        lines += ['', section.title.upper(), '-' * len(section.title)]
        if section.caption:
            lines.append(f'({section.caption})')
        for item in section.items:
            lines.append(f'  {item.label}: {item.value}' + (f' — {item.note}' if item.note else ''))
    if report.not_applicable:
        lines += ['', 'Não aplicável a este arquivo: ' + ', '.join(report.not_applicable)]
    return '\n'.join(lines) + '\n'
