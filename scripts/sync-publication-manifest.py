#!/usr/bin/env python3
"""Reconcile published HTML and Git-backed modification times. Does not publish articles."""
import json,re,subprocess,datetime
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1]
class Meta(HTMLParser):
 def __init__(self): super().__init__();self.meta={}
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='meta':self.meta[a.get('property',a.get('name',''))]=a.get('content','')
def stamp(path,first=False):
 args=['git','log','--format=%cI']
 if first:args+=['--reverse']
 args+=['--',str(path)]
 out=subprocess.check_output(args,cwd=ROOT,text=True).splitlines()
 return out[0] if out else None

def section_resolver(folder,kind):
 """Return fn(item)->section name from existing site data only; None when not verifiable."""
 import re
 if kind=='macro':
  cat={r['id']:r.get('category') for r in json.loads((ROOT/'assets/data/section-catalog.json').read_text())['rows']}
  def f(item):
   b=re.sub(r'-(ko|en|ja|zh|es)$','',item['id']);k=b if b.startswith('report-') else 'report-'+b
   return cat.get(k) or None
  return f
 if kind=='innovation':
  idx=(ROOT/'index.html').read_text();names={}
  for p in re.split(r'<section class="innovation-section" id="section-',idx)[1:]:
   sid=p.split('"')[0];h=re.search(r'<h2[^>]*>(.*?)</h2>',p)
   if h:names[sid]=re.sub('<[^>]+>','',h.group(1)).strip()
  fm={}
  for sid,n in names.items():
   sp=ROOT/('section-%s.html'%sid)
   if sp.exists():
    for x in re.findall(r'href="([^"#]+\.html)"',sp.read_text()):fm.setdefault(x,n)
  return lambda item:fm.get(item['url'].split('/')[-1].split('#')[0])
 return lambda item:None
def fill_sections(folder,kind):
 """Add item['section'] to items that lack one. Never overwrites; lists items it cannot verify."""
 p=ROOT/folder/'assets/data/publication-manifest.json';m=json.loads(p.read_text());res=section_resolver(folder,kind);unres=[]
 for item in m['items']:
  if item.get('section'):continue
  sec=res(item)
  if sec:item['section']=sec
  else:unres.append(item['id'])
 p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
 if unres:print('SECTION UNRESOLVED',folder,unres)
def sync(folder,base,journal=False):
 p=ROOT/folder/'assets/data/publication-manifest.json';m=json.loads(p.read_text());items=m['items'];by={i['url']:i for i in items}
 for f in (ROOT/folder).glob('*.html'):
  rel=f.relative_to(ROOT);s=f.read_text();mta=Meta();mta.feed(s)
  if journal:
   if not re.match(r'\d{4}-\d{2}-\d{2}-.+\.html',f.name):continue
   date=f.name[:10];url=base+f.name
  else:
   if mta.meta.get('og:type')!='article' or not mta.meta.get('article:published_time'):continue
   if re.search(r'<html[^>]*lang=["\'](?!ko)',s):continue
   date=mta.meta['article:published_time'][:10];url=base+f.name
  if url not in by:
   item={'id':f.stem,'date':date,'url':url,'published_at':mta.meta.get('article:published_time') or stamp(rel,True),'channel':'web','language':'ko','status':'published'}
   items.append(item);by[url]=item
 for item in items:
  local=ROOT/folder/item['url'].split('/')[-1].split('#')[0]
  if local.exists(): item['modified_at']=stamp(local.relative_to(ROOT)) or item.get('modified_at')
 files=list((ROOT/folder).glob('*.html'))
 latest=max(filter(None,(stamp(f.relative_to(ROOT)) for f in files)))
 m['updated_at']=latest
 m['last_content_modified_at']=latest
 # Date is the latest article's issue date, not the last design correction date.
 latestdate=max(i['date'] for i in items);m['date']=latestdate
 day=[i for i in items if i['date']==latestdate]
 m['targets']['article_topics_published']=len(items) if journal else len(day)
 m['targets']['article_pages_published']=len(set(i['url'].split('#')[0] for i in (items if journal else day)))
 m['indexed_totals']={'article_topics':len(items),'article_pages':len(set(i['url'].split('#')[0] for i in items)),'scope':'existing manifest plus article HTML with publication metadata'}
 if journal:
  m['targets']['article_topics']=len(items)
  cp=ROOT/folder/'cartoons.html'
  if cp.exists():
   m['cartoon']={'date':'2026-11-30','url':base+'cartoons.html#toon-20261130','image_host':'Google Drive','status':'published','modified_at':stamp(cp.relative_to(ROOT))}
  m.setdefault('revision_history',[])
  revision={'modified_at':'2026-11-30T01:09:13+09:00','kind':'approved_cartoon_and_satire_wording','wording_occurrences_removed':43,'taxonomy_changed':False}
  if revision not in m['revision_history']:m['revision_history'].append(revision)
 else:
  m.setdefault('revision_history',[])
  revision={'modified_at':'2026-11-29T23:49:20+09:00','kind':'approved_editorial_figure_refinement','article_pages_covered':32,'listing_pages_covered':7,'new_articles_from_revision':0}
  if revision not in m['revision_history']:m['revision_history'].append(revision)
 # This field records content freshness. Manifest-only commits do not advance it.
 m['manifest_policy']='Rebuilt from published HTML and content commit times before every checked push; revisions do not count as new articles.'
 p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');print(p.relative_to(ROOT),latest,len(items))
if (ROOT/'journal-monday').is_dir():
 sync('journal-monday','https://insight2u.github.io/macro-research-hub/journal-monday/',True)
 fill_sections('journal-monday','journal')
 fill_sections('.','macro')
else:
 sync('.','https://insight2u.github.io/innovation-magazine/')
 fill_sections('.','innovation')
