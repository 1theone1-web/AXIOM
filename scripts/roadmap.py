"""Render the canonical Arabic roadmap as a standalone local document."""
from html import escape
from pathlib import Path
import re,sys

src=Path(__file__).resolve().parents[1]/'ROADMAP.md'
out=['''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AXIOM | شجرة الأهداف</title><style>
body{background:#071922;color:#edf6fa;font:17px/1.85 system-ui;margin:24px auto;padding:0 5%;max-width:860px}h1{font-size:1.7em}b,small{color:#76e8c6}details{background:#112c38;border-radius:14px;padding:14px;margin:14px 0;border-right:4px solid #48839a}details[open]{border-color:#76e8c6}summary,button{cursor:pointer;font-weight:650}button{border:0;background:#76e8c6;padding:10px 16px;border-radius:20px;color:#071922}p{overflow-wrap:anywhere}.ok{color:#9adcc4}.pending{color:#fff0c4}article{border-right:1px solid #48839a;padding-right:14px}</style>
<small>THE ONE · AXIOM</small>''']
opened=False
for line in src.read_text().splitlines():
    s=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',escape(line))
    if s.startswith('# '):
        out.append('<h1>'+s[2:]+'</h1>')
    elif s.startswith('## '):
        if opened: out.append('</details>')
        else: out.append("""<button onclick="const a=document.querySelectorAll('details');const v=[...a].some(d=>!d.open);a.forEach(d=>d.open=v)">فتح أو طيّ كل الفروع</button><article>""")
        opened=True
        out.append(('<details open>' if s.startswith('## G1 ') else '<details>')+'<summary>'+s[3:]+'</summary>')
    elif s.startswith('- [x] '):out.append('<p class="ok">✓ '+s[6:]+'</p>')
    elif s.startswith('- [ ] '):out.append('<p class="pending">○ '+s[6:]+'</p>')
    elif s:out.append('<p>'+s+'</p>')
out.append('</details></article></html>')
Path(sys.argv[1]).write_text('\n'.join(out))
