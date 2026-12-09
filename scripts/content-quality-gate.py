#!/usr/bin/env python3
# 피클 제안 발행 게이트(12/9): staged 신규·수정 기사 HTML에 대해
# 1) 본문 2,000자 이상(이노 QA 합격선) 2) 독립 출처 2곳 이상 3) 도표/실사/3D 1개 이상 4) 당일 사실 1줄(people/books/history/culture 회고형 면제)
# (금지어는 publication-title-gate, 금지 이미지는 toon-3d-gate가 커버)
from pathlib import Path
import re, subprocess, sys, html as htmlmod

staged = subprocess.run(['git','diff','--cached','--name-only','--diff-filter=AM'],
    capture_output=True, text=True).stdout.split()
arts = [f for f in staged if re.match(r'^20\d\d-\d\d-\d\d-.*\.html$', f)]
if not arts:
    print('PASS: no staged article HTML to quality-check.'); sys.exit(0)

fails = []
for f in arts:
    p = Path(f)
    if not p.exists(): continue
    raw = p.read_text(encoding='utf-8')
    body = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', raw, flags=re.S|re.I)
    text = htmlmod.unescape(re.sub(r'<[^>]+>', ' ', body))
    text = re.sub(r'\s+', ' ', text)
    problems = []
    # 1) 본문 2,000자 이상
    if len(text) < 2000:
        problems.append(f'본문 {len(text)}자 (<2000)')
    # 2) 독립 출처 2곳 이상 (외부 도메인 기준)
    domains = set()
    for m in re.finditer(r'href="https?://([^"/?#]+)', raw):
        d = m.group(1).lower()
        if 'insight2u' in d or 'github' in d: continue
        domains.add(d.replace('www.',''))
    if len(domains) < 2:
        problems.append(f'독립 출처 {len(domains)}곳 (<2)')
    # 3) 도표/실사/3D 1개 이상
    if not re.search(r'<(figure|table|svg|canvas)\b|<img\b', raw, re.I):
        problems.append('도표/이미지 0개')
    # 4) 당일 사실 1줄 (파일명 날짜의 'M월 D일' 또는 당일 표현)
    m = re.match(r'^20(\d\d)-(\d\d)-(\d\d)-', f)
    mm, dd = int(m.group(2)), int(m.group(3))
    retro = re.match(r'^20\d\d-\d\d-\d\d-(people|books|history|culture)-', f)
    if not retro and not (re.search(rf'{mm}월\s*{dd}일', text) or re.search(r'오늘|당일|이날', text)):
        problems.append('당일 날짜/표현 없음')
    if problems:
        fails.append(f + ': ' + ', '.join(problems))

if fails:
    print('FAIL: content quality gate'); print('\n'.join(fails)); sys.exit(1)
print(f'PASS: content quality OK ({len(arts)} article(s)).')
