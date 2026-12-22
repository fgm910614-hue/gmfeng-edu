"""Recognise only named 2027 deadlines on the two official calendars."""
import re
from datetime import datetime

def ucas(text):
    text = ' '.join(text.split())
    if '2027 key dates' not in text:
        return []
    text = text.split('2027 key dates')[-1].split('Sponsored content')[0]
    rows = []
    for match in re.finditer(r'(\d\d [A-Z][a-z]{2}) (UCAS Undergraduate (?:applicant decline|reject) by default|Final date for 2027 entry applications|Last date to add 2027 entry Clearing choice)', text):
        day = datetime.strptime(match[1]+' 2027','%d %b %Y').strftime('%m-%d')
        body = text[match.end():match.end()+210]
        if 'decline' in match[2]:
            cutoff = re.search(r'receive all decisions by (\d+ \w+),',body)
            if not cutoff: continue
            title = '本科录取回复截止'
            note = '适用于'+cn(cutoff[1])+'前（含当天）收到全部决定的申请人。逾期视为放弃。'
            if 'Except for those applicants in Extra' in body: note += '不含 Extra。'
        elif 'reject' in match[2]:
            cutoff = re.search(r'applications submitted by (\d+ \w+)\.',body)
            if not cutoff: continue
            title = '院校提交录取决定截止'
            note = '适用于'+cn(cutoff[1])+'前（含当天）递交的申请。院校未作决定则系统按拒录处理。'
        elif 'Clearing' in match[2]:
            title,note = '补录志愿添加截止','通过 UCAS 添加 Clearing 志愿的最后一天。'
        else:
            title,note = '2027 年入学申请最终截止','常规平等审理已结束，请先确认课程余位。'
        rows.append([day,'3','本科',title,note])
    return rows

def cn(value):
    dt = datetime.strptime(value+' 2027','%d %B %Y')
    return f'{dt.month}月{dt.day}日'

def sat(text):
    text = ' '.join(text.split()).split('Anticipated')[0]
    date = r'([A-Z][a-z]+ \d{1,2}, 2027)'
    rows = []
    for group in re.findall(date+' '+date+' (?:Register )?'+date,text):
        exam,regular,late = [datetime.strptime(s,'%B %d, %Y') for s in group]
        if not regular < late < exam or (exam-regular).days > 45: continue
        for dt,label in [(regular,'常规报名截止'),(late,'加报及改期截止'),(exam,'考试日')]:
            note = '按考点当地时间入场。' if dt==exam else '按美国东部时间计算，加报另收费。'
            rows.append([dt.strftime('%m-%d'),'6','考试',f'{exam.month} 月 {exam.day} 日 SAT '+label,note])
    return rows
