import re

def review(row):
    if row.get('title')=='HEC Opens USAT and HAT Tests Registration for Stipendium Hungaricum Scholarship':
        row['title_zh']='巴基斯坦高等教育委员会开放匈牙利政府奖学金 USAT 和 HAT 考试报名'
    for key in ('title','summary'):
        src=row.get(key) or ''
        dest=key+'_zh'
        if not row.get(dest): continue
        if re.search(r'\bmatric(?:ulation)? to (?:phd|ph\.d\.)',src,re.I) and ('AIOU' in src or '巴基斯坦' in row.get('source','')):
            row[dest]=re.sub('从?硕士(?:阶段)?[到至]博士(?:阶段)?','从中学阶段到博士阶段',row[dest])
            if src=='AIOU Opens Spring 2027 Admissions From Matric to PhD':
                row[dest]='阿拉马·伊克巴尔开放大学开启2027年春季招生，涵盖中学至博士阶段'
            if src.startswith('Allama Iqbal Open University (AIOU) has opened admissions for the Spring 2027 semester') and 'The post AIOU Opens' in src:
                row[dest]='该校已开放2027年春季学期申请，招生范围涵盖中学至博士阶段。'
        if 'sponsor migrant students' in src and 'Student and Child Student routes' in src:
            if src=='List of institutions licensed to sponsor migrant students under the Student and Child Student routes.':
                row[dest]='英国公布获准为国际学生提供学生签证及儿童学生签证担保的机构名单。'
            else:
                row[dest]=row[dest].replace('资助移民学生','为国际学生提供签证担保')
