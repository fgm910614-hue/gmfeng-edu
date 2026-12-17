"""Track public admissions text separately from the news feed."""
import hashlib
from check_dates import Text,root,zone,datetime,json,re,Request,urlopen,ThreadPoolExecutor

pages={
 '港大 · 国际资历':'https://admissions.hku.hk/apply/international-qualifications',
 '港大 · 各专业面试安排':'https://admissions.hku.hk/apply/international-qualifications/interview',
 '港大 · 内地本科及多元卓越':'https://admissions.hku.hk/zh-hans/apply/mainland',
 '港中文 · 国际资历申请日期':'https://admission.cuhk.edu.hk/application/overseas-other-qualifications-non-local-international-team/important-dates/',
 '港科大 · 国际资历申请程序':'https://join.hkust.edu.hk/admissions/international-qualifications/application-procedures'
}
target=root/'admissions.json'
terms={'笔试与测评':r'笔试|筆試|測試|测试|测评|written (?:test|exam|assessment)|online (?:test|assessment)|aptitude test',
       '面试':r'面试|面試|interview','申请日期':r'截止|deadline|application closes|important dates'}

def snapshot(text):
    text=' '.join(text.lower().split())
    if len(text)<900 or not re.search('admission|入学|招生',text):raise ValueError('incomplete page')
    def digest(s):return hashlib.sha256(s.encode()).hexdigest()[:20]
    marks={'页面内容':digest(text)}
    for name,pattern in terms.items():
        marks[name]=digest('|'.join(text[m.start():m.end()+100] for m in re.finditer(pattern,text)))
    return marks

def check(name):
    with urlopen(Request(pages[name],headers={'User-Agent':'GMFENG Education/1.0'}),timeout=15) as page:
        parser=Text()
        parser.feed(page.read(3000000).decode('utf8','replace'))
        return snapshot(' '.join(parser.parts))

def main():
    old=json.loads(target.read_text()).get('pages',{}) if target.exists() else {}
    now=datetime.now(zone).isoformat(timespec='minutes')
    result={}
    with ThreadPoolExecutor(5) as pool:
        jobs={n:pool.submit(check,n) for n in pages}
        for name,job in jobs.items():
            state=dict(old.get(name,{}),url=pages[name],available=False)
            try:
                new=job.result()
                last=state.get('marks')
                if last and last!=new:
                    changed=[k for k in terms if new[k]!=last.get(k)]
                    state.update(changed=now,topics=changed or ['页面内容'])
                state.update(marks=new,checked=now,available=True)
            except Exception as exc:
                print(name,type(exc).__name__)
            result[name]=state
    target.write_text(json.dumps(dict(attempt=now,pages=result),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
