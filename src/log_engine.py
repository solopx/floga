import re
import os
import csv
import json
import logging
from collections import Counter
from typing import Dict, List, Tuple, Optional
from datetime import date, datetime, time, timedelta
from dataclasses import dataclass


logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')

CRITICAL_LEVELS = frozenset({'critical', 'alert', 'error', 'emerg', 'emergency', 'crit', 'high'})
WARNING_LEVELS  = frozenset({'warning', 'medium'})
NOTICE_LEVELS   = frozenset({'notice'})
INFO_LEVELS     = frozenset({'low', 'information', 'info', 'debug'})
BLOCK_ACTIONS   = frozenset({'deny', 'block', 'drop', 'blocked', 'denied'})
ALLOW_ACTIONS   = frozenset({'accept', 'allow', 'pass', 'permitted'})


@dataclass
class FieldCondition:
    field: Optional[str]
    operator: str
    value: str
    connector: str


@dataclass
class FilterCriteria:
    conditions: List[FieldCondition]
    date_start: Optional[datetime]
    date_end: Optional[datetime]


class LogEngine:
    LOG_PATTERN = re.compile(r'(\w+)=((?:".*?")|\S+)')
    DATE_FORMATS = ('%Y-%m-%d', '%Y/%m/%d', '%d-%m-%Y', '%d/%m/%Y')
    _HOUR_FMT   = '%Y-%m-%d %H:00'
    _TOKEN_RE   = re.compile(r'\s+(AND|OR)\s+', re.IGNORECASE)
    _FIELD_RE   = re.compile(r'^(\w+)(==|!=|:)(.+)$')
    MAX_FILE_SIZE = 2 * 1024 ** 3
    _CSV_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')
    _TIME_RE = re.compile(r'^\s*(\d{1,2})(?::(\d{1,2}))?(?::(\d{1,2}))?\s*$')

    @classmethod
    def _csv_safe(cls, value) -> str:
        text = str(value)
        if text.startswith(cls._CSV_FORMULA_PREFIXES):
            return "'" + text
        return text

    def __init__(self):
        self.all_logs: List[Dict[str, str]] = []
        self.filtered_logs: List[Dict[str, str]] = []
        self.columns: List[str] = []
        self.time_range: Optional[Tuple[datetime, datetime]] = None

    def parse_line(self, line: str) -> Dict[str, str]:
        parsed = {}
        for key, value in self.LOG_PATTERN.findall(line):
            if value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            parsed[key] = value
        return parsed

    def load_file(self, filepath: str, progress_cb=None) -> Tuple[int, int]:
        self.all_logs.clear()
        all_keys = set()
        size = os.path.getsize(filepath)
        if size > self.MAX_FILE_SIZE:
            raise ValueError(
                f'Arquivo muito grande ({size / 1024**3:.2f} GB).\n\n'
                f'O tamanho maximo suportado e {self.MAX_FILE_SIZE / 1024**3:.0f} GB.'
            )
        total_lines = 0
        valid_lines = 0
        _CHUNK = 50_000

        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.replace('\x00', '').strip()
                if not line:
                    continue
                total_lines += 1
                data = self.parse_line(line)
                if data:
                    valid_lines += 1
                all_keys.update(data.keys())
                data['_dt'] = self.parse_log_datetime(data)
                self.all_logs.append(data)
                if progress_cb and total_lines % _CHUNK == 0:
                    progress_cb(f.buffer.tell() / size)

        if total_lines > 0 and valid_lines == 0:
            raise ValueError(
                'O arquivo não contém entradas no formato key=value.\n\n'
                'Esta aplicação suporta apenas logs  no formato:\n'
                '  chave=valor chave="valor com espaços" ...\n\n'
                'Verifique se o arquivo selecionado é um arquivo log válido.'
            )

        priority = ['date', 'time', 'user', 'srcip', 'dstip',
                    'action', 'status', 'level', 'msg']
        self.columns = [c for c in priority if c in all_keys]
        self.columns += [c for c in sorted(all_keys) if c not in self.columns]
        self.time_range = self.compute_time_range(self.all_logs)

        return len(self.all_logs), size

    @staticmethod
    def compute_time_range(logs: List[Dict]) -> Optional[Tuple[datetime, datetime]]:
        dts = [log['_dt'] for log in logs if log.get('_dt')]
        if not dts:
            return None
        return min(dts), max(dts)

    @classmethod
    def parse_time_text(cls, text: str, end: bool = False) -> Optional[time]:
        m = cls._TIME_RE.match(text or '')
        if not m:
            return None
        default = 59 if end else 0
        hour = int(m.group(1))
        minute = int(m.group(2)) if m.group(2) is not None else default
        second = int(m.group(3)) if m.group(3) is not None else default
        if hour > 23 or minute > 59 or second > 59:
            return None
        return time(hour, minute, second)

    def preset_range(self, preset: str) -> Optional[Tuple[datetime, datetime]]:
        if not self.time_range:
            return None
        last = self.time_range[1]
        if preset == 'last_day':
            day = last.date()
            return datetime.combine(day, time(0, 0, 0)), datetime.combine(day, time(23, 59, 59))
        hours = {'last_1h': 1, 'last_6h': 6, 'last_24h': 24}.get(preset)
        if hours is None:
            return None
        return last - timedelta(hours=hours), last

    def parse_query(self, query: str) -> List[FieldCondition]:
        if not query.strip():
            return []

        parts = self._TOKEN_RE.split(query.strip())
        conditions: List[FieldCondition] = []
        pending_connector = 'AND'

        for part in parts:
            upper = part.strip().upper()
            if upper in ('AND', 'OR'):
                pending_connector = upper
                continue
            token = part.strip()
            if not token:
                continue
            m = self._FIELD_RE.match(token)
            if m:
                field, op, val = m.group(1), m.group(2), m.group(3)
                if op == '==':
                    operator = 'eq'
                elif op == '!=':
                    operator = 'neq'
                else:
                    operator = 'contains'
                cond = FieldCondition(field=field.lower(), operator=operator,
                                      value=val.lower(), connector=pending_connector)
            else:
                cond = FieldCondition(field=None, operator='contains',
                                      value=token.lower(), connector=pending_connector)
            conditions.append(cond)
            pending_connector = 'AND'

        return conditions

    def _log_dt(self, log: Dict) -> Optional[datetime]:
        return log['_dt'] if '_dt' in log else self.parse_log_datetime(log)

    def parse_log_datetime(self, log: Dict[str, str]) -> Optional[datetime]:
        log_date = log.get('date', '').strip()
        log_time = log.get('time', '').strip()
        if not log_date or not log_time:
            return None

        for fmt in self.DATE_FORMATS:
            try:
                return datetime.strptime(f'{log_date} {log_time}',
                                         f'{fmt} %H:%M:%S')
            except ValueError:
                continue
        return None

    def _eval_condition(self, cond: FieldCondition, log: dict) -> bool:
        if cond.field is None:
            return any(cond.value in str(v).lower() for k, v in log.items() if k != '_dt')
        raw = log.get(cond.field)
        if raw is None:
            return False
        field_val = str(raw).lower()
        if cond.operator == 'contains':
            return cond.value in field_val
        if cond.operator == 'eq':
            return field_val == cond.value
        if cond.operator == 'neq':
            return field_val != cond.value
        return False

    def apply_filter(self, criteria: FilterCriteria) -> int:
        self.filtered_logs.clear()

        for log in self.all_logs:
            if criteria.date_start or criteria.date_end:
                log_dt = self._log_dt(log)
                if log_dt is None:
                    continue
                if criteria.date_start and log_dt < criteria.date_start:
                    continue
                if criteria.date_end and log_dt > criteria.date_end:
                    continue

            if criteria.conditions:
                result = self._eval_condition(criteria.conditions[0], log)
                for cond in criteria.conditions[1:]:
                    ev = self._eval_condition(cond, log)
                    result = (result and ev) if cond.connector == 'AND' else (result or ev)
                if not result:
                    continue

            self.filtered_logs.append(log)

        return len(self.filtered_logs)

    def get_page(self, page_num: int, page_size: int) -> List[Dict[str, str]]:
        start = page_num * page_size
        end = start + page_size
        return self.filtered_logs[start:end]

    def sort_logs(self, column: str, ascending: bool = True):
        try:
            self.filtered_logs.sort(
                key=lambda x: float(x.get(column, 0)),
                reverse=not ascending
            )
        except ValueError:
            self.filtered_logs.sort(
                key=lambda x: str(x.get(column, '')).lower(),
                reverse=not ascending
            )

    def export_csv(self, filepath: str):
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([self._csv_safe(c) for c in self.columns])
            for log in self.filtered_logs:
                writer.writerow([self._csv_safe(log.get(c, '')) for c in self.columns])

    def export_json(self, filepath: str):
        with open(filepath, 'w', encoding='utf-8') as f:
            data = [{k: v for k, v in log.items() if k != '_dt'} for log in self.filtered_logs]
            json.dump(data, f, indent=2)

    def get_timeline_data(self) -> Dict[str, int]:
        timeline = Counter()
        for log in self.filtered_logs:
            log_dt = self._log_dt(log)
            if log_dt:
                timeline[log_dt.strftime(self._HOUR_FMT)] += 1
        return dict(sorted(timeline.items()))

    def get_top_data(self, field: str, limit: int = 10) -> List[Tuple[str, int]]:
        counter = Counter(log.get(field, '-') for log in self.filtered_logs)
        return counter.most_common(limit)

    def get_day_hour_matrix(self) -> Tuple[List[date], List[List[int]]]:
        counts = Counter()
        for log in self.filtered_logs:
            log_dt = self._log_dt(log)
            if log_dt:
                counts[(log_dt.date(), log_dt.hour)] += 1
        if not counts:
            return [], []
        first = min(d for d, _ in counts)
        last = max(d for d, _ in counts)
        days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
        matrix = [[counts.get((d, h), 0) for h in range(24)] for d in days]
        return days, matrix

    def get_level_counts(self) -> Counter:
        return Counter(log.get('level', 'unknown') for log in self.filtered_logs)

    def group_by(self, field: str) -> List[Tuple[str, int]]:
        counter = Counter(
            log.get(field, '') for log in self.filtered_logs if log.get(field)
        )
        return counter.most_common()

    def get_interval_counts(self, minutes: int = 60, errors_only: bool = False) -> Dict[datetime, int]:
        counter = Counter()
        for log in self.filtered_logs:
            if errors_only and log.get('level', '').lower() not in CRITICAL_LEVELS:
                continue
            dt = self._log_dt(log)
            if dt:
                bucket = dt.replace(minute=dt.minute - dt.minute % minutes, second=0, microsecond=0)
                counter[bucket] += 1
        return dict(sorted(counter.items()))
