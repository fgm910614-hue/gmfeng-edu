"""Check date mentions, not eligibility or deadline semantics."""
import json,re,calendar
import subprocess,time
from urllib.error import HTTPError
from official_rows import sat,ucas,act,ap,scores,ubc,ouac,eju,sweden
from datetime import datetime,timezone,timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor

root=Path(__file__).resolve().parents[1]
html=(root/'index.html').read_text(encoding='utf8')
sources,events=[json.JSONDecoder().raw_decode(html.split(k+'=',1)[1])[0] for k in ('extra','events')]
exam_sources=json.JSONDecoder().raw_decode(html.split('examSources=',1)[1])[0]
parsers={'3':ucas,'6':sat,'4':ubc,'AP':ap,'ACT':act,'Scores':scores,'OUAC':ouac,'EJU':eju,'5':sweden}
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

def read(i,attempt=1):
    url=(sources[int(i)] if i.isdigit() else exam_sources[i])[4]
    try:
        with urlopen(Request(url,headers={'User-Agent':'GMFENG Education/1.0'}),timeout=30 if i=='OUAC' else 15) as page:
            if i=='ACT':
                return subprocess.run(['pdftotext','-layout','-','-'],input=page.read(4000000),capture_output=True,timeout=12,check=True).stdout.decode()
            parser=Text()
            parser.feed(page.read(3000000).decode('utf8','replace'))
            text=' '.join(parser.parts)
            if i=='OUAC':
                print('OUAC HTTP',page.status,'final',page.geturl(),'chars',len(text),'attempt',attempt)
                if not text.strip():
                    raise ValueError('empty OUAC response')
            return text
    except Exception as exc:
        status=getattr(exc,'code',None)
        print(i,type(exc).__name__,status or str(exc)[:100],'attempt',attempt)
        if i=='OUAC' and attempt<3 and (not isinstance(exc,HTTPError) or status in (408,429,500,502,503,504)):
            delay=exc.headers.get('Retry-After','') if isinstance(exc,HTTPError) else ''
            if delay.isdigit() and int(delay)>20:return ''
            time.sleep(int(delay) if delay.isdigit() else 2**attempt)
            return read(i,attempt+1)
        return ''

def mentions(text,day):
    m,d=map(int,day.split('-'))
    month=f'(?:{calendar.month_name[m]}[.]?|{calendar.month_abbr[m]}[.]?)'
    num=rf'0?{d}(?:st|nd|rd|th)?'
    return bool(re.search(rf'\b(?:{month}\s+{num}|{num}\s+{month}|2027-{day})\b',text,re.I))

def main():
    today=datetime.now(zone).date().isoformat()
    previous=json.loads(target.read_text()) if target.exists() else {}
    ids=sorted({e[1] for e in events}|set(parsers))
    with ThreadPoolExecutor(5) as pool:
        pages=dict(zip(ids,pool.map(read,ids)))
    if not any(pages.values()):raise RuntimeError('No official pages available')
    checks={i+'-'+day:('match' if mentions(pages[i],day) else 'missing' if pages[i] else 'unavailable') for day,i,*_ in events}
    groups=previous.get('groups',{})
    pending=[]
    unavailable=[]
    for i,parse in parsers.items():
        try:
            rows=parse(pages[i])
            if i=='OUAC':print('OUAC parsed',len(rows),'previous',len(groups.get(i,{}).get('rows',[])))
        except ValueError:
            rows=[]
        if not rows or len(rows)<len(groups.get(i,{}).get('rows',[])):
            print(i,'unavailable' if not pages[i] else 'incomplete parse',len(rows),'rows; retaining previous dates')
            if not pages[i]:
                unavailable.append(i)
            if pages[i] or groups.get(i,{}).get('checked')!=today:
                pending.append(i)
        else:
            groups[i]={'checked':today,'rows':rows}
    target.write_text(json.dumps(dict(checked=today,checkedAt=datetime.now(zone).strftime("%Y-%m-%d %H:%M"),pending=pending,unavailable=unavailable,checks=checks,groups=groups),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
