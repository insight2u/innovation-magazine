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
