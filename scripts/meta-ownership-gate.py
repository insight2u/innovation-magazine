#!/usr/bin/env python3
"""Fail publication when an article page ships another page's share metadata.

Pages are built by cloning a recent article; copied og/twitter/description metas
(and unescaped quotes inside content="...") have shipped wrong share cards.
Checks, for every tracked innovation-*.html:
1. og:url, when present, must end with the file's own name.
2. Every content-first meta tag must parse as <meta content="..." name|property="..."/>
   (a raw quote inside content breaks the attribute and the share card).
3. og:title / og:description / description texts (40+ chars) must not be shared
   verbatim with a page whose og:url differs.
"""
from pathlib import Path
import subprocess,re,sys
ROOT=Path(__file__).resolve().parents[1]
BASE='https://insight2u.github.io/innovation-magazine/'
META_RE=re.compile(r'<meta content="[^"]*" (?:name|property)="[^"]+"/>')
def metas(s):
    """Return {key: content} using right-anchored parsing that tolerates nothing broken."""
    out={}
    for m in re.finditer(r' (name|property)="([a-z:_-]+)"/>',s):
        j=s.rfind('<meta content="',0,m.start())
        if j<0:continue
        seg=s[j:m.start()]
        content=seg[len('<meta content="'):-1]
        if '<' in content:continue  # bled across tags; broken tag, caught by check 2
        out[m.group(2)]=content
    return out
fail=[];seen={}
names=[n for n in subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines()
       if re.fullmatch(r'innovation-[^/]+\.html',n)]
for n in names:
    s=(ROOT/n).read_text()
    head=s[:s.find('</head>')] if '</head>' in s else s
    # 2. broken content-first meta tags
    for m in re.finditer(r'<meta content="',head):
        e=head.find('/>',m.start())
        tag=head[m.start():e+2] if e>0 else head[m.start():m.start()+400]
        if not META_RE.fullmatch(tag):
            fail.append(f'{n}: unparseable meta tag {tag[:90]}');break
    # 4. double-escaped entities inside meta content (would render literally on share cards)
    for m in re.finditer(r'<meta content="([^"]*)"',head):
        if '&amp;' in m.group(1):
            fail.append(f'{n}: double-escaped entity in meta content ({m.group(1)[:60]})');break
    mm=metas(head)
    url=mm.get('og:url','')
    # 1. og:url must be this page
    if url and not url.endswith('/'+n):
        fail.append(f'{n}: og:url points elsewhere ({url})')
    # 3. verbatim meta text shared across different pages
    for k in ('og:title','og:description','twitter:title','description'):
        v=mm.get(k,'')
        if len(v)>=40:
            owner=seen.get((k,v))
            if owner and owner!=url:
                fail.append(f'{n}: {k} duplicates another page ({owner})')
            else:
                seen.setdefault((k,v),url)
if fail:
    print('STOP: copied or broken share metadata:');[print(' -',x) for x in fail];sys.exit(1)
print(f'PASS: {len(names)} article pages carry their own well-formed share metadata.')
