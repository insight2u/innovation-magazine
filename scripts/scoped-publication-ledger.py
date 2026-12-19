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
