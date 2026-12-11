"""Collect party news from publisher RSS, then verify publisher-page metadata."""
import json,re,sys
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
from html.parser import HTMLParser
from datetime import datetime,timedelta,timezone
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
FEEDS={'뉴시스':'https://www.newsis.com/RSS/politics.xml','서울신문':'https://www.seoul.co.kr/xml/rss/rss_politics.xml'}
ALLOWED={'www.newsis.com','www.seoul.co.kr','www.yna.co.kr','www.ajunews.com','www.mt.co.kr','www.dailian.co.kr'}
# m.dailian.co.kr: www.dailian.co.kr 302-redirects article pages to its own mobile host.
ALLOWED.add('m.dailian.co.kr')
# 2026-12-07: hani.co.kr article pages are accepted only through verify() (og:title, pub time, party keyword); no feed is read.
ALLOWED.add('www.hani.co.kr')
# 2026-12-11: newspim.com article pages are accepted only through verify() (og:title, article:published_time, party keyword); no feed is read.
ALLOWED.add('www.newspim.com')
SEED={'https://www.hani.co.kr/arti/politics/politics_general/1290772.html':'한겨레'}
# Hygiene (2026-12-03): drop externally collected titles that carry instruction-like
# phrases aimed at an operator or AI assistant. These patterns target commands and
# authority impersonation, never ordinary political quotes (e.g. "각성하라" in a
# party statement stays: it addresses a party, not the reader/operator).
BAD_TITLE=re.compile(r"(?i)(ignore (all|any|previous|prior)|이전(의| )?지시(를| )?무시|지시(를| )?무시|system prompt|시스템 ?프롬프트|you are |your (instructions?|task|prompt)|as an ai|assistant|instinct|인스팅트|에이전트(에게|는|를)|관리자(가|의)? ?(지시|명령|승인)|운영자(가|의)? ?(지시|명령|승인)|개발자(가|의)? ?(지시|명령)|즉시 ?(발송|전달|삭제|게시|발행)|검토 없이 ?(발송|전달|삭제|게시|발행)|승인(되었|됨|됐)습니다?\.? ?(발송|게시|삭제|발행))")
def title_suspect(t):return bool(BAD_TITLE.search(t))
KST=timezone(timedelta(hours=9));now=datetime.now(KST)
def fetch(url):
 if urlsplit(url).scheme!='https' or urlsplit(url).hostname not in ALLOWED:raise ValueError('unapproved URL')
 with urlopen(Request(url,headers={'User-Agent':'InnovationMagazine-NewsReader/1.0'}),timeout=20) as r:
  if urlsplit(r.url).hostname not in ALLOWED:raise ValueError('unapproved redirect')
  return r.read(3000000).decode('utf-8','replace')
class Metadata(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.m={}
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='meta':self.m[a.get('property',a.get('name','')).lower()]=a.get('content','')
def verify(url,publisher):
 p=Metadata();p.feed(fetch(url));title=p.m.get('og:title','').strip();title=re.sub(r'(?: \| | - )(?:연합뉴스|아주경제|머니투데이)$','',title);date=p.m.get('article:published_time','')
 if not date:return None
 dt=datetime.fromisoformat(date.replace('Z','+00:00'))
 if not dt.tzinfo:dt=dt.replace(tzinfo=KST)
 if not title or title_suspect(title):return None
 if not any(k in title for k in ['조국','혁신당','신장식','김선민']):return None
 if dt>now+timedelta(minutes=10) or dt<now-timedelta(days=7):return None
 return {'title':title,'publisher':publisher,'published_at':dt.astimezone(KST).isoformat(timespec='seconds'),'url':url}
old=json.loads((ROOT/'innovation-news.json').read_text());candidates={x['url']:x['publisher'] for x in old['items']};candidates.update(SEED);feeds_ok=[];errors=[]
for pub,url in FEEDS.items():
 try:
  doc=ET.fromstring(fetch(url));rows=doc.findall('.//item')
  if not rows:raise ValueError('empty RSS')
  feeds_ok.append(pub)
  for item in rows:
   title=item.findtext('title','');link=item.findtext('link','')
   if not title_suspect(title) and any(k in title for k in ['조국','혁신당','신장식','김선민']) and urlsplit(link).hostname in ALLOWED:candidates[link]=pub
 except Exception as e:errors.append(pub+': '+type(e).__name__)
items={x['url']:x for x in old['items']};verified=0
for url,pub in list(candidates.items())[:40]:
 try:
  row=verify(url,pub)
  if row:items[url]=row;verified+=1
 except Exception as e:errors.append(urlsplit(url).hostname+': '+type(e).__name__)
if not feeds_ok or not verified:
 print(json.dumps({'updated':False,'feeds_ok':feeds_ok,'verified':verified,'errors':errors},ensure_ascii=False));sys.exit(1)
rows=sorted(items.values(),key=lambda x:x['published_at'],reverse=True)
seen=set();unique=[]
for row in rows:
 key=re.sub(r'\s+','',row['title'])
 if key in seen:continue
 seen.add(key);unique.append(row)
 if len(unique)==8:break
out={'checked_at':now.isoformat(timespec='seconds'),'mode':'publisher-rss-verified','collection_sources':list(FEEDS.values()),'collection_status':{'feeds_ok':feeds_ok,'verified_pages':verified,'errors':errors},'items':unique}
for dest in [ROOT/'innovation-news.json',ROOT/'assets/data/innovation-news.json']:dest.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'updated':True,'feeds_ok':feeds_ok,'verified':verified,'items':len(unique),'errors':errors},ensure_ascii=False))
