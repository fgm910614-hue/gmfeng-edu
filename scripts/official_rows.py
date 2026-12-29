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

DATE = r'([A-Z][a-z]+ \d{1,2}, 2027)'

def named(text, source, level, rules):
    text = ' '.join(text.split())
    rows = []
    for pattern, title, note in rules:
        matches = re.findall(pattern, text)
        if len(matches) != 1:
            return []
        day = datetime.strptime(matches[0], '%B %d, %Y')
        rows.append([day.strftime('%m-%d'), source, level, title, note])
    return rows

def ubc(text):
    return named(text,'4','本科',[
        (DATE+r' \(11:59PM PCT\) Applications due Deadline to apply for Winter Session','秋季本科申请截止','太平洋时间 23:59。国际奖学金另有更早截止日。'),
        (DATE+' International Scholars Program applicants Meet UBC','国际学者项目 · 英语要求截止','仅限 International Scholars Program 申请人，须满足英语入学标准。'),
        (DATE+' ELAS Deadline to submit documents','英语入学证明提交截止','提交满足 ELAS 英语入学标准的证明，特殊项目以个人通知为准。'),
        (DATE+' Housing applications Application deadline for first-year housing guarantee','新生住宿保障申请截止','适用于符合住宿保障条件的新生，须另行提交住宿申请。')])

def ouac(text):
    return named(text,'OUAC','本科',[
        (DATE+' The date the Admission Information Service','安省 AIS 空余学位查询开放','通过 OUAC 查询仍接受申请的院校与项目，不代表保证录取。'),
        (DATE+' Target date for Ontario universities to receive all midterm','安省 4U/M 期中成绩传送目标日','院校预计收到 OUAC 转交的成绩，并非学生提交截止日。'),
        (DATE+' The deadline for Group A applicants to submit','安省本科申请截止 · A 类','仅限 OUAC Group A，其他申请人按各校要求提交。'),
        (DATE+' The latest date all Group A applicants','安省院校最迟答复日 · A 类','适用于在一月截止前提交的 A 类申请，答复可包括录取、拒录或延后决定。'),
        (DATE+' The earliest date a Group A applicant','安省录取回复最早截止日 · A 类','院校最早可要求 A 类申请人回复录取的日期，具体期限看录取信。')])

def ap(text):
    rules=[]
    for name,title in [('Art and Design','艺术与设计作品集'),('Computer Science Principles','计算机科学原理 Create 任务'),('Seminar and AP Research','研讨与研究课程任务'),('World Languages and Cultures','世界语言与文化 PPR')]:
        rules.append(('AP '+name+': '+DATE+r' \(11:59 p.m. ET\)', 'AP '+title+'提交截止','美国东部时间 23:59 前在 AP Digital Portfolio 确认最终提交。'))
    base=named(text,'AP','考试',rules)
    return base+ap_subjects(text) if base else []

def scores(text):
    text=' '.join(text.split()).partition('Spring 2027 Score Release Dates for SAT Weekend')[2].split('Most scores')[0]
    date=r'([A-Z][a-z]+[.]? \d+, 2027)'
    rows=[]
    for group in re.findall(' '.join([date]*3),text):
        exam,student,portal=[datetime.strptime(s.replace('Mar.','March'),'%B %d, %Y') for s in group]
        if not 0 < (student-exam).days <= 42 or student>portal:return []
        rows.append([student.strftime('%m-%d'),'Scores','考试',f'{exam.month} 月 {exam.day} 日 SAT 学生出分','周末场次，学生可登录 College Board 查分。'])
    return rows if len(rows)>=3 else []

def act(text):
    if 'International Test Dates' not in text or 'Photo Upload' not in text:return []
    rows=[]
    for start,end,month,regular,late,photo in re.findall(r'(\d+)[–-](\d+) (\w+) 2027\s+(\d+ \w+)\s+(\d+ \w+)\s+(\d+ \w+)',text):
        a,b,c,d,e=[datetime.strptime(x+' 2027','%d %B %Y') for x in (regular,late,photo,start+' '+month,end+' '+month)]
        if not a<b<=c<d<e:return []
        label=f'{d.month} 月 ACT 国际场'
        for day,title,note in [(a,'常规报名截止','请确认考点和余位。'),(b,'加报截止','逾常规报名期需支付附加费。'),(c,'照片上传截止','请按 ACT 要求上传证件照片。')]:
            rows.append([day.strftime('%m-%d'),'ACT','考试',label+title,note])
        rows.append([d.strftime('%m-%d'),'ACT','考试',label+f' · {d.day}–{e.day} 日','可选考试窗口，实际场次以考点为准。',e.strftime('%m-%d')])
    return rows if len(rows)>=16 else []

def ap_subjects(text):
    text=' '.join(text.split()).split('AP Digital Portfolio Submission Deadlines')[0]
    rows=[]
    for subject,label in [('Human Geography','人文地理'),('Physics C: Mechanics','物理 C 力学'),('Biology','生物'),('Microeconomics','微观经济学'),('Physics 1:','物理 1'),('Physics C: Electricity','物理 C 电磁学'),('Physics 2:','物理 2'),('Chemistry','化学'),('Macroeconomics','宏观经济学'),('Calculus AB','微积分 AB'),('Calculus BC','微积分 BC'),('Statistics','统计学'),('Precalculus','预备微积分'),('Computer Science A','计算机科学 A'),('Environmental Science','环境科学'),('Computer Science Principles','计算机科学原理'),('Psychology','心理学')]:
        parts=re.split(r'((?:May|June) \d+, 2027)',text)
        dates=[parts[i] for i in range(1,len(parts),2) if subject in parts[i+1]]
        if len(dates)!=1:return []
        day=datetime.strptime(dates[0],'%B %d, %Y')
        rows.append([day.strftime('%m-%d'),'AP','考试','AP · '+label,'常规考试，按考点当地日期。具体场次及报到时间以考点通知为准。'])
    return sorted(rows)

def eju(text):
    text=''.join(text.split())
    rows=[]
    for n,label in [('1','第一次'),('2','第二次')]:
        reg=re.search(r'（第'+n+r'回）2027年(\d+)月(\d+)日（.曜日）から(\d+)月(\d+)日（.曜日）17時',text)
        score=re.search(r'第'+n+r'回：2027年(\d+)月(\d+)日',text.partition('試験の成績を公表する。')[2])
        exam=re.search(r'第'+n+r'回2027年(\d+)月(\d+)日',text.partition('（2）試験日')[2])
        if not (reg and score and exam):return []
        for pair,title,note in [(reg.groups()[:2],'报名开放','日本国内报名窗口，海外考生请查当地承办机构。'),(reg.groups()[2:],'报名截止','日本国内截止时间为当地 17:00，海外考点另查。'),(exam.groups(),'考试日','按考点当地时间参加。'),(score.groups(),'预计出分','JASSO 预定公布日期，以实际发布为准。')]:
            day=datetime(2027,*map(int,pair))
            rows.append([day.strftime('%m-%d'),'EJU','考试','EJU 日本留学考试 · '+label+title,note])
    return rows

def sweden(text):
    text=' '.join(text.split()).partition('15 January 2027')[2]
    rows=[]
    for key,label in [('2027 Application round opens','开放申请'),('Application deadline','截止申请与志愿排序'),('Application fee deadline','缴费截止'),('Supporting documentation deadline','材料截止'),('Admissions results published','公布录取结果'),('Last day to reply','回复录取截止'),('Second admissions results','公布第二次录取结果')]:
        section=text.partition('15 March 2027')[2]
        if not section:return []
        date=re.search(r'(\d+ [A-Z][a-z]+)\** '+key,'15 March 2027'+section)
        if not date:return []
        rows.append([datetime.strptime(date[1]+' 2027','%d %B %Y').strftime('%m-%d'),'5','本科 / 硕士','瑞典秋季第二轮 · '+label,'仅限第二轮开放项目。需居留许可者优先考虑第一轮；部分学历材料另有期限。'])
    return rows
