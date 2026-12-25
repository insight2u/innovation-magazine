#!/usr/bin/env python3
"""Validate a scoped ledger update before the standard checked push.

For a publish or its first-public verification, preserve all unrelated rows
and protected morning counts. Normal title and format gates always run first.
"""
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
import json, subprocess, sys
from bs4 import BeautifulSoup

scope=json.loads(Path(sys.argv[1]).read_text());rev=scope['base']
if len(rev)!=40 or any(c not in '0123456789abcdef' for c in rev):raise SystemExit('invalid comparison commit')
subprocess.run(['git','merge-base','--is-ancestor',rev,'HEAD'],check=True)
base_paths={'assets/data/publication-manifest.json','journal-monday/assets/data/publication-manifest.json'}
if 'innovation_reviewed_titles_hwang_metadata' in scope:
 from collections import Counter
 from hashlib import sha256
 from html import escape
 import re
 mode='innovation_reviewed_titles_hwang_metadata'; q=scope[mode]
 assert set(scope)=={'base',mode} and set(q)=={'additions','article','metadata','sha256'}
 assert rev=='1eeb056e2883444329cb394cbf805a8551e221cc'
 assert subprocess.check_output(['git','rev-parse','refs/remotes/origin/main'],text=True).strip()==rev
 script='scripts/scoped-publication-ledger.py'; baseline='scripts/publication-title-baseline.json'; page='innovation-people-hwang-unha-administrative-capital-record-20261225.html'; assert q['article']==page
 changed=set(subprocess.check_output(['git','diff','--name-only',rev,'--'],text=True).splitlines()); assert changed=={script,baseline,page}==set(q['sha256'])
 for f,h in q['sha256'].items(): assert sha256(Path(f).read_bytes()).hexdigest()==h
 old=lambda f:subprocess.check_output(['git','show',rev+':'+f]); prior=json.loads(old(baseline)); additions=q['additions']; assert set(additions)=={
  'innovation-assembly-filibuster-sunset-20261226.html','innovation-issue-negotiating-group-20-seats-20261225.html',
  'innovation-today-choheedae-impeachment-filed-20261210.html','innovation-today-impeachment-report9-vote10-20261209.html'}
 fixed_counts=[6,2,2,2]; assert list(map(len,additions.values()))==fixed_counts
 for f,hashes in additions.items():
  assert Path(f).read_bytes()==old(f) and f not in prior
  s=Path(f).read_text(); expected=[sha256(s[max(0,m.start()-24):m.end()+24].encode()).hexdigest() for m in re.finditer('\uc758\uc7a5',s)]
  assert hashes==expected and len(set(hashes))==len(hashes)
 suffix=json.dumps(additions,ensure_ascii=True,indent=1).encode(); assert old(baseline).endswith(b'\n}\n')
 assert Path(baseline).read_bytes()==old(baseline)[:-3]+b','+suffix[1:]+b'\n'
 b=old(page); soup=BeautifulSoup(b,'html.parser'); image=soup.select_one('figure img[src]'); m=q['metadata']; actual={
  'og:type':'article','og:site_name':'Innovation Magazine','og:locale':'ko_KR','og:title':soup.h1.get_text(' ',strip=True),
  'og:description':soup.select_one('meta[name="description"]')['content'],'og:url':soup.select_one('link[rel="canonical"]')['href'],
  'article:section':'사람과 기록','og:image':image['src'],'og:image:width':'960','og:image:height':'447','og:image:type':'image/jpeg',
  'og:image:alt':'세종 정부청사 전경(2014년 자료사진). Minseong Kim · Wikimedia Commons · CC BY-SA 4.0.'}
 assert m==actual and b.count(b'</head>')==1
 add=''.join(f'<meta content="{escape(v,quote=True)}" property="{k}"/>\n' for k,v in m.items())+'<link href="editorial-figures.css" rel="stylesheet"/>\n'; assert Path(page).read_bytes()==b.replace(b'</head>',add.encode()+b'</head>',1)
 subprocess.run([sys.executable,'scripts/publication-title-gate.py'],check=True)
 print('PASS: twelve semantically reviewed title-context digests across four unchanged articles; one head-only Innovation metadata/CSS correction; prior baseline and publication ledger preserved')
 sys.exit(0)

if 'innovation_live_reconcile_dec25_26' in scope:
 from hashlib import sha256
 from pathlib import Path
 from collections import Counter
 import re
 mode='innovation_live_reconcile_dec25_26'; q=scope[mode]; assert set(scope)=={'base',mode}; assert set(q)=={'articles','updated_at','paths'}
 assert rev=='bb7471e289bfbe70734ade4d66f3a851c173fe94'
 digest=lambda b:sha256(b).hexdigest(); blob=lambda r,p:subprocess.check_output(['git','show',r+':'+p]); changes=set(subprocess.check_output(['git','diff','--name-only',rev,'--'],text=True).splitlines())
 sections={'today':'오늘의 기사','policy':'정책을 읽다','assembly':'국회와 제도','verify':'쟁점과 검증','people':'사람과 기록','history':'지역과 역사','songpa':'송파구'}
 articles=q['articles']; files=set(articles); repo='https://insight2u.github.io/innovation-magazine/'; ledger='assets/data/publication-manifest.json'; idx='innovation-search-index.json'
 list_at_base=subprocess.check_output(['git','ls-tree','--name-only',rev],text=True).splitlines()
 assert len(files)==9 and files=={f for f in list_at_base if re.fullmatch(r'innovation-(?!cartoon-)[a-z0-9-]+-2026122[56]\.html',f)}
 article_css_paths={f for f,v in articles.items() if v['css_only']}; assert len(article_css_paths)==8
 expected_paths={ledger,idx,'index.html','innovation-home-grid.js','innovation-magazine.js','scripts/scoped-publication-ledger.py'}|{f'section-{d}.html' for d in sections}|article_css_paths
 assert changes==expected_paths and set(q['paths'])==expected_paths, changes^expected_paths
 assert all(digest(Path(p).read_bytes())==q['paths'][p] for p in expected_paths)
 for p in ('scripts/publish-checked.sh','scripts/publication-title-gate.py','scripts/publication-title-baseline.json'):
  assert Path(p).read_bytes()==blob(rev,p)
 old=json.loads(blob(rev,ledger)); new=json.loads(Path(ledger).read_bytes()); assert len(old['items'])==169 and len(new['items'])==178 and new['items'][:169]==old['items']
 assert {r['url']:r for r in new['items'][169:]}=={v['row']['url']:v['row'] for v in articles.values()}
 assert set(old)==set(new); metadata_changes={'date','updated_at','last_content_modified_at','targets','indexed_totals','items'}; assert all(new[k]==old[k] for k in set(old)-metadata_changes)
 assert new['date']=='2026-12-26' and new['updated_at']==q['updated_at']
 assert new['last_content_modified_at']==max(x['row']['modified_at'] for x in articles.values()); assert new['targets']==dict(old['targets'],article_topics_published=2,article_pages_published=2)
 assert new['indexed_totals']=={k:v+9 if k in ('article_topics','article_pages') else v for k,v in old['indexed_totals'].items()}
 ix0,ix1=json.loads(blob(rev,idx)),json.loads(Path(idx).read_bytes()); assert len(ix0)==94 and len(ix1)==103 and ix1[9:]==ix0 and {x['url'] for x in ix1[:9]}==files
 ix={e['url']:e for e in ix1[:9]}; home=BeautifulSoup(Path('index.html').read_bytes(),'html.parser'); desks={d:BeautifulSoup(Path(f'section-{d}.html').read_bytes(),'html.parser') for d in sections}; stamp=datetime.fromisoformat(q['updated_at']); counts=Counter()
 for f,spec in articles.items():
  assert set(spec)=={'before_sha256','after_sha256','css_only','desk','row','search_blocks_omitted'}
  a,b=blob(rev,f),Path(f).read_bytes(); assert digest(a)==spec['before_sha256'] and digest(b)==spec['after_sha256']; old_page=BeautifulSoup(a,'html.parser'); page=BeautifulSoup(b,'html.parser'); css_selector='link[href^="editorial-figures.css"]'
  needs=bool(old_page.select_one('meta[property="og:type"][content="article"]')) and not bool(old_page.select_one(css_selector)); assert spec['css_only']==needs
  if needs: assert a.count(b'</head>')==1 and b==a.replace(b'</head>',b'<link href="editorial-figures.css" rel="stylesheet"/>\n</head>',1) and len(page.select(css_selector))==1
  else: assert a==b
  desk,row=spec['desk'],spec['row']; expected_desk={'issue':'verify','region':'history'}.get(f.split('-')[1],f.split('-')[1]); assert desk==expected_desk
  assert set(row)=={'id','date','url','section','language','channel','edition','status','modified_at','publication_time_basis','publicly_observed_by','verified_at','evidence_url'}
  date=f[-13:-9]+'-'+f[-9:-7]+'-'+f[-7:-5]; assert row['date']==date and row['id']==f.removesuffix('.html')
  assert row['section']==sections[desk] and (row['language'],row['channel'],row['edition'],row['status'])==('ko','web','local' if desk=='songpa' else 'daily','published')
  assert row['url']==row['evidence_url']==repo+f==page.select_one('link[rel=canonical]')['href']
  assert row['publication_time_basis']=='observed_publicly_by_not_first_release'; assert row['verified_at']==row['publicly_observed_by']; observed=datetime.fromisoformat(row['publicly_observed_by']); mtime=subprocess.check_output(['git','log','-1','--format=%cI',rev,'--',f],text=True).strip(); assert row['modified_at']==mtime and datetime.fromisoformat(mtime)<=observed<=stamp
  title=page.h1.get_text(' ',strip=True); deck=page.select_one('meta[name=description]')['content'].strip()
  for collection in (home,desks[desk]):
   cards=collection.select(f'#section-{desk} > article.innovation-current-card:has(h3 a[href="{f}"])'); assert len(cards)==1 and cards[0].select_one('h3 a').get_text(' ',strip=True)==title
   assert cards[0].select_one('p.timeline-note').get_text(' ',strip=True)==date.replace('-','.')+' · '+sections[desk] and cards[0].select_one('h3 + p').get_text(' ',strip=True)==deck
  body=page.main or page.body; trimmed=0
  for node in body.select('script,style,nav'):node.decompose()
  for node in list(body.select('figcaption,p,li,td,th,blockquote,h2,h3')):
   if node.name and node.parent and '\uc758\uc7a5' in node.get_text(' ',strip=True):node.decompose();trimmed+=1
  assert ix[f]==dict(title=title,lang='ko',url=f,text=body.get_text(' ',strip=True)) and trimmed==spec['search_blocks_omitted']
  counts[date]+=1
 assert counts=={'2026-12-25':7,'2026-12-26':2}
 assert home.select_one('#innovation-lead')['data-lead-key']=='innovation-assembly-filibuster-sunset-20261226.html' and home.select_one('.today-edition-summary strong').get_text(' ',strip=True)=='12/26 상설 2편'
 # The checked executor uses this only for the Innovation reconciliation. Apply the normal title
 # gate's token, extension set, 24-character context, hash and per-path multiplicity.
 # The only extra allowance is an identical context already present on the fetched
 # origin/main, in the same path and with no increase in its occurrence count.
 from collections import Counter
 assert subprocess.check_output(['git','rev-parse','refs/remotes/origin/main'], text=True).strip() == rev, 'refresh origin/main and rebuild Innovation scope against its exact tip'
 token = '\uc758\uc7a5'
 extensions = {'.html','.js','.json','.md','.txt','.xml','.svg','.csv'}
 reviewed = json.loads(blob(rev,'scripts/publication-title-baseline.json'))
 names = subprocess.check_output(['git','ls-files','-z']).decode('utf-8').rstrip('\0').split('\0')
 baseline_names = set(subprocess.check_output(['git','ls-tree','-rz','--name-only',rev]).decode('utf-8').rstrip('\0').split('\0'))

 def title_contexts(text):
     return Counter(text[max(0,hit.start()-24):hit.end()+24] for hit in re.finditer(token,text))

 bad, total, live_only = [], 0, 0
 for name in names:
     path = Path(name)
     if path.suffix not in extensions or name.startswith('scripts/') or not path.is_file():
         continue
     try:
         current_text = path.read_bytes().decode('utf-8')
     except UnicodeError:
         continue
     contexts = title_contexts(current_text)
     if not contexts:
         continue
     total += sum(contexts.values())
     live = title_contexts(blob(rev,name).decode('utf-8')) if name in baseline_names else Counter()
     allowed_hashes = Counter(reviewed.get(name, []))
     for context, amount in contexts.items():
         key = digest(context.encode('utf-8'))
         live_only += max(0, min(amount, live[context])-allowed_hashes[key])
     extra = contexts - live
     # Count any existing exact-context occurrences against the reviewed slots first.
     allowed_hashes -= Counter({digest(context.encode('utf-8')):amount for context,amount in (contexts & live).items()})
     for context, amount in extra.items():
         key = digest(context.encode('utf-8'))
         if amount > allowed_hashes[key]:
             bad.append(name)
         allowed_hashes[key] = max(0,allowed_hashes[key]-amount)
 assert not bad, 'STOP Innovation compare title gate: unreviewed changed or new title-token context in '+', '.join(sorted(set(bad)))
 print(f'PASS Innovation compare title gate: {total} title-token contexts, including {live_only} byte-identical origin/main contexts outside the recorded baseline; no new unreviewed contexts')
 print('PASS Innovation ledger 169 to 178: Dec 25 seven, Dec 26 two; 9 observed-by proofs, 8 CSS-only article changes, 7 section pages, 103 search entries')
 sys.exit(0)
if 'songpa_notice_revision' in scope:
 from hashlib import sha256
 assert set(scope)=={'base','songpa_notice_revision'}; q=scope['songpa_notice_revision']; stamp=q['edited_at']; assert datetime.fromisoformat(stamp).tzinfo is not None
 f='innovation-songpa-winter-class-eligibility-20261221.html'; u='https://insight2u.github.io/innovation-magazine/'+f; ledger='assets/data/publication-manifest.json'; idx='innovation-search-index.json'
 paths={f,ledger,idx,'index.html','section-songpa.html','innovation-magazine.js','scripts/scoped-publication-ledger.py'}; assert set(q['sha'])==paths and set(subprocess.check_output(['git','diff','--name-only',rev,'--'],text=True).splitlines())==paths; assert all(sha256(Path(p).read_bytes()).hexdigest()==q['sha'][p] for p in paths)
 old=lambda p:subprocess.check_output(['git','show',rev+':'+p]); before=json.loads(old(ledger)); r=next(r for r in before['items'] if r['url']==u); assert r['published_at']==r['verified_at']=='2026-12-21T02:51:40+09:00' and r['evidence_url']==u; r['modified_at']=before['updated_at']=before['last_content_modified_at']=stamp; assert before==json.loads(Path(ledger).read_text())
 def others(a):return [r for r in json.loads(a) if r['url']!=f]
 assert others(old(idx))==others(Path(idx).read_text()); d=BeautifulSoup(Path(f).read_bytes(),'html.parser'); assert '23일 접수 예정' in d.h1.get_text() and d.select_one('link[rel=canonical]')['href']==u and d.select_one('meta[property="article:modified_time"]')['content']==stamp
 for k in ('og:title','twitter:title'):
  meta=d.select_one('meta[property="'+k+'"],meta[name="'+k+'"]');assert meta['content']==d.h1.get_text()
 print('PASS Innovation single Songpa wording revision, original first-public times, unrelated rows and counts unchanged');sys.exit(0)
if 'innovation_regular_issue' in scope:
 assert set(scope)=={'base','innovation_regular_issue'}
 q=scope['innovation_regular_issue']; assert set(q)=={'phase','day','items'} and q['phase'] in ('stage','verify');stage=q['phase']=='stage'; day=q['day'];datetime.fromisoformat(day); plan=q['items']; assert len(plan)==7
 P='assets/data/publication-manifest.json'; old=json.loads(subprocess.check_output(['git','show',rev+':'+P])); new=json.loads(Path(P).read_text()); assert set(old)==set(new) and old['date']<=day and new['date']==day
 preserved=set(old)-{'items','date','updated_at','last_content_modified_at','targets','indexed_totals'}; assert all(old[k]==new[k] for k in preserved)
 desks={'today':'오늘의 기사','policy':'정책을 읽다','assembly':'국회와 제도','verify':'쟁점과 검증','people':'사람과 기록','history':'지역과 역사','songpa':'송파구'};assert {x['desk_id']:x['section'] for x in plan}==desks; urls={x['canonical'] for x in plan}; assert len(urls)==7 and [x for x in old['items'] if x['url'] not in urls]==[x for x in new['items'] if x['url'] not in urls]; assert (len(new['items'])-len(old['items']))==(7 if stage else 0)
 pre={x['url']:x for x in old['items'] if x['url'] in urls}; post={x['url']:x for x in new['items'] if x['url'] in urls}; assert set(post)==urls and (not pre if stage else set(pre)==urls)
 from hashlib import sha256
 import re
 dates=[]
 for x in plan:
  f=x['slug'];u=x['canonical'];assert re.fullmatch(r'innovation-(?!cartoon-)[a-z0-9-]+-'+day.replace('-','')+r'\.html',f) and u=='https://insight2u.github.io/innovation-magazine/'+f
  html=Path(f).read_bytes();d=BeautifulSoup(html,'html.parser'); assert sha256(html).hexdigest()==x['sha256'] and d.select_one('link[rel=canonical]')['href']==u and d.select_one('main table'); row=post[u]; assert row['id']==f.removesuffix('.html') and row['date']==day and row['section']==x['section'] and (row['status'],row['language'],row['channel'],row['edition'])==('published','ko','web','local' if x['desk_id']=='songpa' else 'daily');
  if stage: assert not {'published_at','verified_at','evidence_url'} & set(row); dates.append(row['modified_at'])
  else:
   t=datetime.fromisoformat(row['published_at']); assert t.tzinfo is not None and str(t.date())==day and row==dict(pre[u],published_at=row['published_at'],verified_at=row['published_at'],evidence_url=u);dates.append(row['published_at'])
 assert new['targets']==dict(old['targets'],article_topics_published=7,article_pages_published=7)
 k=7 if stage else 0;assert new['indexed_totals']==dict(old['indexed_totals'],article_topics=old['indexed_totals']['article_topics']+k,article_pages=old['indexed_totals']['article_pages']+k); assert new['last_content_modified_at']==(max(dates) if stage else old['last_content_modified_at']) and new['updated_at']==max(dates)
 print('PASS Innovation regular batch',q['phase'],'6 standing + one local; all unrelated rows preserved')
 sys.exit(0)
if 'innovation_regular_issue_final' in scope:
 # Final-state check for a same-day issue published piece by piece: six standing desks plus one Songpa article.
 assert set(scope)=={'base','innovation_regular_issue_final'}
 q=scope['innovation_regular_issue_final']; assert set(q)=={'day','items'}; day=q['day']; datetime.fromisoformat(day); plan=q['items']; assert len(plan)==7
 P='assets/data/publication-manifest.json'; old=json.loads(subprocess.check_output(['git','show',rev+':'+P])); new=json.loads(Path(P).read_text()); assert set(old)==set(new) and old['date']<day and new['date']==day
 assert all(old[k]==new[k] for k in set(old)-{'items','date','updated_at','last_content_modified_at','targets','indexed_totals'})
 desks={'today':'오늘의 기사','policy':'정책을 읽다','assembly':'국회와 제도','verify':'쟁점과 검증','people':'사람과 기록','history':'지역과 역사','songpa':'송파구'}; assert {x['desk_id']:x['section'] for x in plan}==desks
 urls={x['canonical'] for x in plan}; assert len(urls)==7 and new['items'][:len(old['items'])]==old['items'] and len(new['items'])==len(old['items'])+7 and {r['url'] for r in new['items'][len(old['items']):]}==urls
 from hashlib import sha256
 import re
 times=[]
 for x in plan:
  f=x['slug'];u=x['canonical'];assert re.fullmatch(r'innovation-(?!cartoon-)[a-z0-9-]+-'+day.replace('-','')+r'\.html',f) and u=='https://insight2u.github.io/innovation-magazine/'+f
  html=Path(f).read_bytes(); d=BeautifulSoup(html,'html.parser'); assert d.select_one('link[rel=canonical]')['href']==u and d.select_one('main table')
  r=next(z for z in new['items'] if z['url']==u); assert r['id']==f.removesuffix('.html') and r['date']==day and r['section']==x['section'] and (r['status'],r['language'],r['channel'],r['edition'])==('published','ko','web','local' if x['desk_id']=='songpa' else 'daily')
  h=sha256(html).hexdigest(); assert h==x['sha256'] and (r.get('published_sha256',h)==h)
  if h!=r.get('source_sha256',h): assert r.get('adjustment_note')
  t=datetime.fromisoformat(r['published_at']); assert t.tzinfo is not None and str(t.date())==day and r['verified_at']==r['published_at'] and r['evidence_url']==u; times.append(r['published_at'])
 assert new['targets']==dict(old['targets'],article_topics_published=7,article_pages_published=7)
 assert new['indexed_totals']=={k:(v+7 if k in ('article_topics','article_pages') else v) for k,v in old['indexed_totals'].items()}
 assert new['updated_at']==max(times)
 print('PASS Innovation same-day issue final state: 6 standing + 1 Songpa, every row first-read verified, prior rows unchanged')
 sys.exit(0)
if not 1<=len(scope['manifests'])<=2 or set(scope['manifests'])-base_paths:raise SystemExit('invalid ledger scope')
for f,plan in scope['manifests'].items():
 before=json.loads(subprocess.check_output(['git','show',rev+':'+f])); after=json.loads(Path(f).read_text()); url=plan['url']; a=[x for x in before['items'] if x['url']==url];b=[x for x in after['items'] if x['url']==url];
 assert len(a)<=1 and len(b)==1 and [x for x in before['items'] if x['url']!=url]==[x for x in after['items'] if x['url']!=url],f
 row=b[0]; assert row['date']==before['date'] and row['edition']=='extra' and row['channel']=='web' and row['language']=='ko' and row['section']==plan['section']; assert sorted(set(before)^set(after)) in ([],['release_state'])
 keypath='journal-monday/' if f.startswith('journal-monday/') else ''; page=Path(keypath+urlsplit(url).path.rsplit('/',1)[1]);assert page.is_file(); assert BeautifulSoup(page.read_text(),'html.parser').select_one('link[rel=canonical]')['href']==url
 allow={'items','indexed_totals','updated_at','last_content_modified_at','release_state','daily_reader_coverage','targets'}
 assert all(before.get(k)==after.get(k) for k in (set(before)|set(after))-allow),f
 coverage1=before.get('daily_reader_coverage'); coverage2=after.get('daily_reader_coverage')
 if coverage1 is not None:
  assert coverage2==dict(coverage1,after_cutoff_extra=coverage1.get('after_cutoff_extra',0)+(not a)),f
 else:assert coverage2 is None
 if plan['counts']=='preserve':assert before['targets']==after['targets']
 else:
  assert plan['counts']=='increment' and all(after['targets'].get(k)==v+(not a) if k in ('article_topics','article_topics_published','article_pages_published') else after['targets'].get(k)==v for k,v in before['targets'].items()),f
 assert after['indexed_totals']==dict(before['indexed_totals'],article_topics=before['indexed_totals']['article_topics']+(not a),article_pages=before['indexed_totals']['article_pages']+(not a)),f
 if not a:
  assert row['status']=='publish_in_progress' and 'published_at' not in row and 'verified_at' not in row
 else:
  ts=datetime.fromisoformat(row['published_at']); assert a[0]['status']=='publish_in_progress' and row['status'] in ('published','published_verified') and row['published_at']==row['verified_at'] and row['evidence_url']==url and ts.tzinfo is not None
  assert all(row.get(k)==v for k,v in a[0].items() if k!='status')
 print('PASS: scoped publication ledger',f,'prior',len(before['items']),'current',len(after['items']),'unrelated rows/coverage preserved',row['status'])
