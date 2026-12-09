#!/usr/bin/env python3
# 피클 제안 발행 게이트(12/9): staged 신규·수정 기사 HTML에 대해
# 1) 본문 2,000자 이상(이노 QA 합격선) 2) 독립 출처 2곳 이상 3) 도표/실사/3D 1개 이상 4) 당일 사실 1줄(people/books/history/culture 회고형 면제)
# (금지어는 publication-title-gate, 금지 이미지는 toon-3d-gate가 커버)
from pathlib import Path
import re, subprocess, sys, html as htmlmod

staged = subprocess.run(['git','diff','--cached','--name-only','--diff-filter=A'],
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
    # 2) 독립 출처 2곳 이상 (피클 확정 정의 12/9, 셋톡 #249): 출처 블록의 서로 다른 매체·기관을 1곳으로 카운트(같은 언론사 2건=1곳).
    #    당사자(정당·정부·기업) 자체 보도자료만 단독 인용이면 독립 출처 불인정; 언론 보도·제3기관 1곳 이상과 함께면 합산.
    src = raw
    msec = re.search(r'(출처|key-references|References).{0,12000}?(<footer|</main|</body)', raw, re.S|re.I)
    if msec: src = msec.group(0)
    domains = set()
    for m in re.finditer(r'href="https?://([^"/?#]+)', src):
        d = m.group(1).lower()
        if 'insight2u' in d or 'github' in d: continue
        domains.add(d.replace('www.',''))
    # 당사자 공식 도메인(정부·국회·정당·기업 IR 등). 이 목록만 단독이면 독립 출처로 인정하지 않음.
    official = ('.go.kr','assembly.go.kr','korea.kr','whitehouse.gov','.go.jp','.gov')
    nonofficial = [d for d in domains if not any(d.endswith(o) for o in official)]
    if len(domains) < 2 or (len(domains) >= 1 and not nonofficial):
        problems.append(f'독립 출처 부족(매체·제3기관 {len(nonofficial)}곳, 전체 {len(domains)}곳)')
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
