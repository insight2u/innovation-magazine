from pathlib import Path
from bs4 import BeautifulSoup
errors=[];count=0
for p in Path('.').glob('*.html'):
 s=BeautifulSoup(p.read_text(),'html.parser')
 if not s.select_one('meta[property="og:type"][content="article"]'):continue
 count+=1
 if not s.select_one('link[href^="editorial-figures.css"]'):errors.append(p.name+': missing figure sizing stylesheet')
 if s.select('.editor-diagram,.innovation-concept-diagram'):errors.append(p.name+': oversized/duplicate legacy diagram')
 if len(s.select('.refined-procedure'))>1:errors.append(p.name+': multiple concept diagrams need review')
if errors:raise SystemExit('\n'.join(errors))
print(f'PASS: {count} Innovation articles use the approved figure treatment; no legacy duplicate diagrams.')
