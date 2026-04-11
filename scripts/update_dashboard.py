#!/usr/bin/env python3
from pathlib import Path
from html import escape
from zoneinfo import ZoneInfo
from datetime import datetime
import time
import json
import re

BASE = Path('/opt/domain-scanner')
LOGS = BASE / 'logs'
WWW = BASE / 'www'
WWW.mkdir(parents=True, exist_ok=True)
SH_TZ = ZoneInfo('Asia/Shanghai')


def shanghai_fmt(ts: float) -> str:
    return datetime.fromtimestamp(ts, SH_TZ).strftime('%Y-%m-%d %H:%M:%S CST')


def now_shanghai() -> str:
    return datetime.now(SH_TZ).strftime('%Y-%m-%d %H:%M:%S CST')


def tail_lines(path, n=12):
    try:
        return path.read_text(encoding='utf-8', errors='ignore').splitlines()[-n:]
    except Exception:
        return []


def count_lines(path):
    try:
        with path.open('r', encoding='utf-8', errors='ignore') as f:
            return sum(1 for _ in f)
    except Exception:
        return 0


def file_size(path):
    try:
        s = path.stat().st_size
    except Exception:
        return '0 B'
    units = ['B', 'KB', 'MB', 'GB']
    i = 0
    while s >= 1024 and i < len(units) - 1:
        s /= 1024
        i += 1
    return f'{s:.1f} {units[i]}'


def estimated_finish_from_now(total: int | None, rate_per_sec: float | None) -> str:
    if total is None or rate_per_sec is None or rate_per_sec <= 0:
        return '预计完成时间：估算中'
    finish = time.time() + (total / rate_per_sec)
    return f"预计完成时间：{shanghai_fmt(finish)}（估算）"


def extract_estimated_total(log_path: Path) -> int | None:
    try:
        text = log_path.read_text(encoding='utf-8', errors='ignore')
    except Exception:
        return None
    m = re.search(r'Checking estimated\s+(\d+)\s+domains', text, re.IGNORECASE)
    if m:
        try:
            return int(m.group(1))
        except Exception:
            return None
    return None


def estimate_scanned_count(log_path: Path, total: int | None) -> int | None:
    if not total:
        return None
    try:
        lines = log_path.read_text(encoding='utf-8', errors='ignore').splitlines()
    except Exception:
        return None
    found_count = sum(1 for line in lines if '[FOUND]' in line and 'AVAILABLE!' in line)
    scanned = min(total, max(found_count, len(lines)))
    return scanned


def progress_text(scanned: int | None, total: int | None) -> tuple[str, str]:
    if not total:
        return ('已扫数量：估算中', '进度：估算中')
    if scanned is None:
        return (f'已扫数量：估算中 / {total:,}', '进度：估算中')
    pct = min(100.0, (scanned / total) * 100 if total else 0.0)
    return (f'已扫数量：约 {scanned:,} / {total:,}', f'进度：约 {pct:.2f}%')


def extract_found_domains(log_path: Path):
    out = []
    seen = set()
    try:
        for line in log_path.read_text(encoding='utf-8', errors='ignore').splitlines():
            line = line.strip()
            if 'AVAILABLE!' in line and '[FOUND]' in line:
                m = re.search(r'\[FOUND\]\s+([A-Za-z0-9.-]+)', line)
                if not m:
                    continue
                domain = m.group(1).strip().lower()
                if 'tom' in domain:
                    continue
                if domain and domain not in seen:
                    seen.add(domain)
                    out.append(domain)
    except Exception:
        pass
    return out


scan_defs = [
    ('4位纯数字 .com', 'num4', LOGS / 'num4.log', 10000, 60.0),
    ('5位纯数字 .com', 'num5', LOGS / 'num5.log', 100000, 60.0),
    ('4位纯字母 .com', 'alpha4', LOGS / 'alpha4.log', 26**4, 60.0),
    ('6-9位英文单词 .com', 'words69', LOGS / 'words_6_9.log', None, None),
    ('8字母以内连写短句/短语（含简写/数字谐写/情绪表达/口号感）.com', 'shortphrase8', LOGS / 'shortphrase_8.log', count_lines(BASE / 'dicts' / 'shortphrase_8.txt'), 60.0),
    ('两个英文词组成的有意义短句（总长≤8字母）.com', 'twoword8', LOGS / 'twoword_8.log', count_lines(BASE / 'dicts' / 'twoword_8.txt'), 60.0),
    ('前面加1字母或后面加1字母 + 4位英文词（如 rfish / fishr）.com', 'affix45', LOGS / 'affix_4word_5.log', 162431, 60.0),
    ('前面加1字母或后面加1字母 + 5位英文词（如 rstart / startr）.com', 'affix57', LOGS / 'affix_5word_7.log', 866840, 60.0),
    ('全量5位纯字母 .com', 'alpha5', LOGS / 'alpha5.log', 26**5, 60.0),
]
rows = []
all_type_domains = {}
for title, key, log, total, rate_per_sec in scan_defs:
    lines = tail_lines(log)
    last = ''
    for line in reversed(lines):
        if line.strip():
            last = line.strip()
            break
    domains = extract_found_domains(log)
    all_type_domains[key] = domains
    effective_total = total or extract_estimated_total(log)
    scanned = estimate_scanned_count(log, effective_total)
    scanned_text, progress_pct = progress_text(scanned, effective_total)
    rows.append({
        'title': title,
        'key': key,
        'log': log.name,
        'size': file_size(log),
        'last': last or '暂无输出',
        'eta': estimated_finish_from_now(effective_total, rate_per_sec),
        'total': effective_total,
        'found_count': len(domains),
        'detail_page': f'type-{key}.html',
    })

avail_files = sorted(BASE.glob('available_domains*.txt'), key=lambda p: p.stat().st_mtime, reverse=True)
reg_files = sorted(BASE.glob('registered_domains*.txt'), key=lambda p: p.stat().st_mtime, reverse=True)
all_files = avail_files + reg_files

file_rows = []
for p in all_files[:30]:
    file_rows.append({
        'name': p.name,
        'lines': count_lines(p),
        'size': file_size(p),
        'mtime': shanghai_fmt(p.stat().st_mtime),
    })

latest_available = []
for domains in all_type_domains.values():
    latest_available.extend(domains)
for p in avail_files[:30]:
    try:
        for line in p.read_text(encoding='utf-8', errors='ignore').splitlines():
            line = line.strip()
            if line:
                latest_available.append(line)
    except Exception:
        pass

seen = set()
unique_available = []
for item in latest_available:
    if item not in seen:
        seen.add(item)
        unique_available.append(item)

cards_html = []
for r in rows:
    total_text = f"候选量：{r['total']:,}" if r['total'] else '候选量：按词典/外部集合动态扫描'
    cards_html.append(
        "<div class='card'><h3><a href='/{detail}'>{title}</a></h3><p class='muted'>日志：{log}<br>大小：{size}<br>{total_text}<br>{eta}</p><p class='muted'><a href='/{detail}'>点此查看该类型已扫到的成功域名</a><br>当前已发现：{found_count}</p><pre>{last}</pre></div>".format(
            detail=escape(r['detail_page']),
            title=escape(r['title']),
            log=escape(r['log']),
            size=escape(r['size']),
            total_text=escape(total_text),
            eta=escape(r['eta']),
            found_count=r['found_count'],
            last=escape(r['last']),
        )
    )

file_rows_html = []
for f in file_rows:
    name = escape(f['name'])
    file_rows_html.append(
        f"<tr><td><a href='/{name}'>{name}</a></td><td>{f['lines']}</td><td>{escape(f['size'])}</td><td>{escape(f['mtime'])}</td></tr>"
    )
if not file_rows_html:
    file_rows_html.append('<tr><td colspan="4">暂无结果文件</td></tr>')

updated = now_shanghai()
available_preview = escape('\n'.join(unique_available[:200]) if unique_available else '暂未扫到可用域名，或结果文件尚未生成。')
available_full = escape('\n'.join(unique_available) if unique_available else '暂未扫到可用域名，或结果文件尚未生成。')

html = """<!doctype html>
<html lang='zh-CN'>
<head>
  <meta charset='utf-8'>
  <meta http-equiv='refresh' content='30'>
  <meta name='viewport' content='width=device-width, initial-scale=1'>
  <title>Domain Scanner Dashboard</title>
  <style>
    body { font-family: -apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica,Arial,sans-serif; margin: 24px; background:#0b1020; color:#e5e7eb; }
    h1,h2 { margin: 0 0 12px; }
    * { box-sizing:border-box; }
    .muted { color:#9ca3af; overflow-wrap:anywhere; word-break:break-word; }
    .grid { display:grid; grid-template-columns: repeat(auto-fit,minmax(280px,1fr)); gap:16px; }
    .card { background:#121a2b; border:1px solid #243047; border-radius:14px; padding:16px; box-shadow: 0 8px 20px rgba(0,0,0,.22); min-width:0; overflow:hidden; }
    .card h3, .card h3 a { overflow-wrap:anywhere; word-break:break-word; }
    table { width:100%; border-collapse:collapse; table-layout:fixed; }
    th,td { text-align:left; padding:10px 8px; border-bottom:1px solid #243047; vertical-align:top; overflow-wrap:anywhere; word-break:break-word; }
    th { color:#93c5fd; font-weight:600; }
    pre { background:#0f172a; color:#d1fae5; border-radius:10px; padding:10px; display:block; overflow:auto; white-space:pre-wrap; word-break:break-word; overflow-wrap:anywhere; max-width:100%; }
    a { color:#93c5fd; text-decoration:none; overflow-wrap:anywhere; word-break:break-word; }
    .pill { display:inline-block; padding:4px 10px; border-radius:999px; background:#1d4ed8; color:white; font-size:12px; }
    .links a { margin-right: 16px; display:inline-block; }
    @media (max-width: 640px) {
      body { margin: 14px; }
      .grid { grid-template-columns: 1fr; gap: 12px; }
      .card { padding: 12px; border-radius: 12px; }
      th,td { padding: 8px 6px; font-size: 14px; }
      pre { padding: 8px; font-size: 13px; }
    }
  </style>
</head>
<body>
  <h1>域名扫描看板 <span class='pill'>30秒自动刷新</span></h1>
  <p class='muted'>主机：hk.types.de5.net ｜ 目录：/opt/domain-scanner ｜ 更新时间：__UPDATED__（上海时间）</p>
  <p class='links'><a href='/available.html'>只看全部可用域名</a><a href='/available.txt'>导出 TXT</a><a href='/status.json'>状态 JSON</a></p>

  <h2>当前扫描任务</h2>
  <div class='grid'>__CARDS__</div>

  <h2 style='margin-top:24px;'>结果文件</h2>
  <div class='card'>
    <table>
      <thead><tr><th>文件</th><th>条数</th><th>大小</th><th>更新时间（上海时间）</th></tr></thead>
      <tbody>__FILES__</tbody>
    </table>
  </div>

  <h2 style='margin-top:24px;'>已发现可用域名（节选）</h2>
  <div class='card'><pre>__AVAILABLE__</pre></div>
</body>
</html>
"""
html = html.replace('__UPDATED__', updated)
html = html.replace('__CARDS__', ''.join(cards_html))
html = html.replace('__FILES__', ''.join(file_rows_html))
html = html.replace('__AVAILABLE__', available_preview)
(WWW / 'index.html').write_text(html, encoding='utf-8')

available_html = """<!doctype html>
<html lang='zh-CN'>
<head>
  <meta charset='utf-8'>
  <meta http-equiv='refresh' content='30'>
  <meta name='viewport' content='width=device-width, initial-scale=1'>
  <title>Available Domains</title>
  <style>
    body { font-family: -apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica,Arial,sans-serif; margin: 24px; background:#0b1020; color:#e5e7eb; }
    h1 { margin: 0 0 12px; }
    .muted { color:#9ca3af; }
    .card { background:#121a2b; border:1px solid #243047; border-radius:14px; padding:16px; }
    pre { background:#0f172a; color:#d1fae5; border-radius:10px; padding:10px; white-space:pre-wrap; word-break:break-word; }
    a { color:#93c5fd; text-decoration:none; }
  </style>
</head>
<body>
  <h1>只看全部可用域名</h1>
  <p class='muted'>更新时间：__UPDATED__（上海时间） ｜ 共 __COUNT__ 条 ｜ <a href='/'>返回总览</a> ｜ <a href='/available.txt'>下载 TXT</a></p>
  <div class='card'><pre>__AVAILABLE__</pre></div>
</body>
</html>
"""
available_html = available_html.replace('__UPDATED__', updated)
available_html = available_html.replace('__COUNT__', str(len(unique_available)))
available_html = available_html.replace('__AVAILABLE__', available_full)
(WWW / 'available.html').write_text(available_html, encoding='utf-8')
(WWW / 'available.txt').write_text('\n'.join(unique_available) + ('\n' if unique_available else ''), encoding='utf-8')

for r in rows:
    detail_domains = all_type_domains.get(r['key'], [])
    detail_html = """<!doctype html>
<html lang='zh-CN'>
<head>
  <meta charset='utf-8'>
  <meta http-equiv='refresh' content='30'>
  <meta name='viewport' content='width=device-width, initial-scale=1'>
  <title>Type Domains</title>
  <style>
    body { font-family: -apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica,Arial,sans-serif; margin: 24px; background:#0b1020; color:#e5e7eb; }
    h1 { margin: 0 0 12px; }
    .muted { color:#9ca3af; }
    .card { background:#121a2b; border:1px solid #243047; border-radius:14px; padding:16px; }
    pre { background:#0f172a; color:#d1fae5; border-radius:10px; padding:10px; white-space:pre-wrap; word-break:break-word; }
    a { color:#93c5fd; text-decoration:none; }
  </style>
</head>
<body>
  <h1>__TITLE__</h1>
  <p class='muted'>更新时间：__UPDATED__（上海时间） ｜ 当前已发现：__COUNT__ ｜ <a href='/'>返回总览</a></p>
  <div class='card'><pre>__DOMAINS__</pre></div>
</body>
</html>
"""
    detail_html = detail_html.replace('__TITLE__', escape(r['title']))
    detail_html = detail_html.replace('__UPDATED__', updated)
    detail_html = detail_html.replace('__COUNT__', str(len(detail_domains)))
    detail_html = detail_html.replace('__DOMAINS__', escape('\n'.join(detail_domains) if detail_domains else '暂未扫到该类型的可用域名。'))
    (WWW / r['detail_page']).write_text(detail_html, encoding='utf-8')

status = {
    'updatedAtShanghai': updated,
    'rows': rows,
    'availableCount': len(unique_available),
}
(WWW / 'status.json').write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding='utf-8')
