"""Check date mentions, not eligibility or deadline semantics."""
import json,re,calendar
from official_rows import sat,ucas
from datetime import datetime,timezone,timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor

root=Path(__file__).resolve().parents[1]
html=(root/'index.html').read_text(encoding='utf8')
sources,events=[json.JSONDecoder().raw_decode(html.split(k+'=',1)[1])[0] for k in ('extra','events')]
target=root/'timeline.json'
zone=timezone(timedelta(hours=8))

class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip=False
        self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.skip=True
    def handle_endtag(self,tag):
        if tag in ('script','style'): self.skip=False
    def handle_data(self,data):
        if not self.skip:self.parts.append(data)

def read(i):
    url=sources[int(i)][4]
    try:
        with urlopen(Request(url,headers={'User-Agent':'GMFENG Education/1.0'}),timeout=15) as page:
            parser=Text()
            parser.feed(page.read(3000000).decode('utf8','replace'))
            return ' '.join(parser.parts)
    except Exception as exc:
        print(i,type(exc).__name__)
        return ''

def mentions(text,day):
    m,d=map(int,day.split('-'))
    month=f'(?:{calendar.month_name[m]}[.]?|{calendar.month_abbr[m]}[.]?)'
    num=rf'0?{d}(?:st|nd|rd|th)?'
    return bool(re.search(rf'\b(?:{month}\s+{num}|{num}\s+{month}|2027-{day})\b',text,re.I))

def main():
    today=datetime.now(zone).date().isoformat()
    previous=json.loads(target.read_text()) if target.exists() else {}
    ids=sorted({e[1] for e in events})
    with ThreadPoolExecutor(5) as pool:
        pages=dict(zip(ids,pool.map(read,ids)))
    if not any(pages.values()):raise RuntimeError('No official pages available')
    checks={i+'-'+day:('match' if mentions(pages[i],day) else 'missing' if pages[i] else 'unavailable') for day,i,*_ in events}
    groups=previous.get('groups',{})
    for i,parse in [('3',ucas),('6',sat)]:
        try:
            rows=parse(pages[i])
        except ValueError:
            rows=[]
        if rows:
            groups[i]={'checked':today,'rows':rows}
    target.write_text(json.dumps(dict(checked=today,checks=checks,groups=groups),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
