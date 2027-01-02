#!/usr/bin/env python3
"""Collect public education feeds and selected public international-school news pages."""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

BEIJING = timezone(timedelta(hours=8))
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data.json"
MAX_ITEMS = 50
USER_AGENT = "GMFENG-EDU-Intelligence/1.2 (+https://edu.gmfeng.com)"
TIMEOUT = 10

FEEDS = [
    {"name": "新加坡国立大学", "region": "新加坡", "url": "https://news.nus.edu.sg/feed/", "kind": "院校发布"},
    {"name": "英格兰考试与评估署 STA", "region": "英国", "url": "https://www.gov.uk/government/organisations/standards-and-testing-agency.atom", "kind": "官方发布"},
    {"name": "英国学生贷款公司 SLC", "region": "英国", "url": "https://www.gov.uk/government/organisations/student-loans-company.atom", "kind": "官方发布"},
    {"name": "英国教育部新闻", "region": "英国", "url": "https://www.gov.uk/search/news-and-communications.atom?organisations%5B%5D=department-for-education", "kind": "官方发布"},
    {"name": "英国教育研究协会 BERA", "region": "英国", "url": "https://www.bera.ac.uk/feed", "kind": "考试与研究机构"},
    {"name": "伦敦大学学院教育与社会研究所", "region": "英国", "url": "https://blogs.ucl.ac.uk/ioe/feed/", "kind": "院校发布"},
    {"name": "英格兰教育标准局督学博客", "region": "英国", "url": "https://educationinspection.blog.gov.uk/feed/", "kind": "官方发布"},
    {"name": "国际教育协会 IIE", "region": "全球", "url": "https://www.iie.org/feed/", "kind": "考试与研究机构"},
    {"name": "美国教育测量委员会", "region": "美国", "url": "https://www.ncme.org/feed", "kind": "考试与研究机构"},
    {"name": "普林斯顿大学", "region": "美国", "url": "https://www.princeton.edu/feed", "kind": "院校发布"},
    {"name": "哈佛大学新闻处", "region": "美国", "url": "https://news.harvard.edu/gazette/feed/", "kind": "院校发布"},
    {"name": "斯坦福大学", "region": "美国", "url": "https://news.stanford.edu/feed/", "kind": "院校发布"},
    {"name": "塔夫茨大学本科招生博客", "region": "美国", "url": "https://admissions.tufts.edu/blogs/inside-admissions/rss/", "kind": "院校发布"},
    {"name": "加拿大大学协会", "region": "加拿大", "url": "https://univcan.ca/feed/", "kind": "考试与研究机构"},
    {"name": "加拿大国际教育局 CBIE", "region": "加拿大", "url": "https://cbie.ca/feed/", "kind": "考试与研究机构"},
    {"name": "滑铁卢大学", "region": "加拿大", "url": "https://uwaterloo.ca/news/news/news.xml", "kind": "院校发布"},
    {"name": "澳大利亚八校联盟", "region": "澳大利亚", "url": "https://go8.edu.au/feed/", "kind": "考试与研究机构"},
    {"name": "澳大利亚教育研究协会", "region": "澳大利亚", "url": "https://blog.aare.edu.au/feed/", "kind": "考试与研究机构"},
    {"name": "新西兰大学协会", "region": "新西兰", "url": "https://www.universitiesnz.ac.nz/rss.xml", "kind": "考试与研究机构"},
    {"name": "欧洲大学基金会", "region": "欧洲", "url": "https://uni-foundation.eu/feed/", "kind": "考试与研究机构"},
    {"name": "世界教育服务 WES", "region": "全球", "url": "https://www.wes.org/feed/", "kind": "考试与研究机构"},
    {"name": "英国教育国际媒体 EL Gazette", "region": "全球", "url": "https://www.elgazette.com/feed/", "kind": "媒体与行业"},
    {"name": "加拿大高教观察 HESA", "region": "加拿大", "url": "https://higheredstrategy.com/feed/", "kind": "媒体与行业"},

    {"name": "英格兰考试监管局 Ofqual", "region": "英国", "url": "https://www.gov.uk/government/organisations/ofqual.atom"},
    {"name": "英格兰教育标准局 Ofsted", "region": "英国", "url": "https://www.gov.uk/government/organisations/ofsted.atom"},
    {"name": "英国教育部教育博客", "region": "英国", "url": "https://educationhub.blog.gov.uk/feed/"},
    {"name": "Ofqual 考试政策解读", "region": "英国", "url": "https://ofqual.blog.gov.uk/feed/"},
    {"name": "剑桥国际教育博客", "region": "全球", "url": "https://blog.cambridgeinternational.org/feed/"},
    {"name": "麻省理工本科招生博客", "region": "美国", "url": "https://mitadmissions.org/feed/"},
    {"name": "MIT 教育教学", "region": "美国", "url": "https://news.mit.edu/rss/topic/education"},
    {"name": "剑桥大学", "region": "英国", "url": "https://www.cam.ac.uk/news/feed"},
    {"name": "UBC 大学新闻", "region": "加拿大", "url": "https://news.ubc.ca/feed/"},
    {"name": "OECD 教育与技能", "region": "全球", "url": "https://oecdedutoday.com/feed/"},
    {"name": "英国高教观察 Wonkhe", "region": "英国", "url": "https://wonkhe.com/feed/"},
    {"name": "赫金格教育报道", "region": "美国", "url": "https://hechingerreport.org/feed/"},
    {"name": "美国教育媒体 The 74", "region": "美国", "url": "https://www.the74million.org/feed/"},
    {"name": "美国教育新闻 Chalkbeat", "region": "美国", "url": "https://www.chalkbeat.org/arc/outboundfeeds/rss/"},
    {"name": "Education Next", "region": "美国", "url": "https://www.educationnext.org/feed/"},
    {"name": "Higher Ed Dive", "region": "美国", "url": "https://www.highereddive.com/feeds/news/"},
    {"name": "K-12 Dive", "region": "美国", "url": "https://www.k12dive.com/feeds/news/"},
    {"name": "EdSurge", "region": "美国", "url": "https://www.edsurge.com/articles_rss"},
    {"name": "香港政府新闻网·教育与就业", "region": "中国香港", "url": "https://www.news.gov.hk/tc/categories/school_work/html/articlelist.rss.xml"},
    {"name": "美国大学招生咨询协会 NACAC", "region": "美国", "url": "https://www.nacacnet.org/feed/"},
    {"name": "佐治亚理工招生办", "region": "美国", "url": "https://sites.gatech.edu/admission-blog/feed/"},
    {"name": "佐治亚大学招生办", "region": "美国", "url": "https://www.admissions.uga.edu/feed/"},
    {"name": "南加州大学招生办", "region": "美国", "url": "https://www.admissionblog.usc.edu/feed/"},
    {"name": "加州大学伯克利分校", "region": "美国", "url": "https://news.berkeley.edu/feed/"},
    {"name": "香港教育局", "region": "中国香港", "url": "https://www.edb.gov.hk/sc/whats_new_rss.xml"},

    {"name":"中国新闻网教育","region":"中国内地","url":"https://www.chinanews.com.cn/rss/edu.xml"},
    {"name":"印度快报教育","region":"印度","url":"https://indianexpress.com/section/education/feed/"},
    {"name":"巴基斯坦教育资讯","region":"巴基斯坦","url":"https://propakistani.pk/category/education/feed/"},
    {"name":"海湾教育杂志","region":"中东","url":"https://teachmiddleeastmag.com/feed/"},
    {"name":"欧洲高教研究","region":"欧洲","url":"https://www.eurashe.eu/feed/"},
    {"name":"英国卫报教育","region":"英国","url":"https://www.theguardian.com/education/rss"},
    {"name":"大学事务","region":"加拿大","url":"https://universityaffairs.ca/feed/"},
    {"name":"澳大利亚教育评论","region":"澳大利亚","url":"https://www.educationreview.com.au/feed/"},
    {"name":"新西兰广播电台教育","region":"新西兰","url":"https://www.rnz.co.nz/rss/education.xml"},
    {"name":"尼日利亚先锋报教育","region":"尼日利亚","url":"https://www.vanguardngr.com/category/education/feed/"},
    {"name":"巴西国家通讯社教育","region":"巴西","url":"https://agenciabrasil.ebc.com.br/rss/educacao/feed.xml"},
    {"name":"拉美教育观察","region":"拉丁美洲","url":"https://observatory.tec.mx/feed/"},
    {"name":"联合国教科文组织全球教育监测报告","region":"全球","url":"https://world-education-blog.org/feed/"},
    {"name": "The PIE News", "url": "https://thepienews.com/feed/", "region": "全球"},
    {"name": "ICEF Monitor", "url": "https://monitor.icef.com/feed/", "region": "全球"},
    {"name": "Inside Higher Ed", "url": "https://www.insidehighered.com/rss.xml", "region": "美国"},
    {"name": "Department for Education", "url": "https://www.gov.uk/government/organisations/department-for-education.atom", "region": "英国"},
    {"name": "HEPI", "url": "https://www.hepi.ac.uk/feed/", "region": "英国"},
    {"name": "UK Visas and Immigration", "url": "https://www.gov.uk/government/organisations/uk-visas-and-immigration.atom", "region": "英国"},
]

# These organisations publish international-school market intelligence and school-network news.
# Their public article pages are collected directly because a stable public RSS endpoint is not exposed.
BULLETINS = [
    dict(name='教育部新闻通稿', region='中国内地', url='https://www.moe.gov.cn/jyb_xwfb/gzdt_gzdt/s5987/'),
    dict(name='广东省教育考试院', region='大湾区', url='https://eea.gd.gov.cn/tzgg/'),
    dict(name='英国大学招生服务中心 UCAS', region='英国', url='https://www.ucas.com/corporate/news-and-key-documents/news'),
]
# Selected university newsrooms, QS World University Rankings 2027.
FEEDS.extend([{"name":"英国 BBC 教育","region":"英国","url":"https://feeds.bbci.co.uk/news/education/rss.xml","kind":"媒体与行业"},{"name":"美国教育周刊 · 教学与学习","region":"美国","url":"https://www.edweek.org/teaching-learning.rss","kind":"媒体与行业"},{"name":"EdTechReview 教育科技","region":"印度","url":"https://www.edtechreview.in/feed/","kind":"媒体与行业"}])
CAMPUS_FEEDS = [
    {"name":"威斯康星大学麦迪逊分校","region":"美国","url":"https://news.wisc.edu/feed/","kind":"院校发布"},
    {"name":"俄勒冈大学","region":"美国","url":"https://news.uoregon.edu/rss.xml","kind":"院校发布"},
    {"name":"南加州大学新闻中心","region":"美国","url":"https://news.usc.edu/feed/","kind":"院校发布"},
    {
        "name": "加州理工学院 Caltech",
        "region": "美国",
        "url": "https://www.caltech.edu/about/news/rss",
        "kind": "院校发布"
    },
    {
        "name": "康奈尔大学",
        "region": "美国",
        "url": "https://news.cornell.edu/taxonomy/term/22/feed",
        "kind": "院校发布"
    },
    {
        "name": "加州大学洛杉矶分校 UCLA",
        "region": "美国",
        "url": "https://newsroom.ucla.edu/rss.xml",
        "kind": "院校发布"
    },
    {
        "name": "密歇根大学安娜堡分校",
        "region": "美国",
        "url": "https://news.umich.edu/feed/",
        "kind": "院校发布"
    },
    {
        "name": "洛桑联邦理工学院 EPFL",
        "region": "瑞士",
        "url": "https://actu.epfl.ch/feeds/rss/en/",
        "kind": "院校发布"
    },
    {
        "name": "曼彻斯特大学",
        "region": "英国",
        "url": "https://www.manchester.ac.uk/about/news/feed/",
        "kind": "院校发布"
    },
    {
        "name": "墨尔本大学",
        "region": "澳大利亚",
        "url": "https://www.unimelb.edu.au/newsroom/feed",
        "kind": "院校发布"
    }
]
KYOTO = {"name": "京都大学", "region": "日本", "url": "https://www.kyoto-u.ac.jp/en/news", "kind": "院校发布"}
FEEDS.extend([{'name': '伦敦政治经济学院学生博客', 'region': '英国', 'url': 'https://blogs.lse.ac.uk/studentsatlse/feed/', 'kind': '院校发布'}, {'name': '加拿大移民资讯 CIC News', 'region': '加拿大', 'url': 'https://www.cicnews.com/category/study/feed', 'kind': '媒体与行业'}, {'name': '国际教育资讯 Study International', 'region': '英国', 'url': 'https://studyinternational.com/feed/', 'kind': '媒体与行业'}, {'name': '弗吉尼亚大学招生办', 'region': '美国', 'url': 'https://uvaapplication.blogspot.com/feeds/posts/default', 'kind': '院校发布'}, {'name': '早稻田大学', 'region': '日本', 'url': 'https://www.waseda.jp/top/en/feed', 'kind': '院校发布'}, {'name': '美国教育委员会 ACE', 'region': '美国', 'url': 'https://www.higheredtoday.org/feed/', 'kind': '考试与研究机构'}, {'name': '美国高等教育政策研究所', 'region': '美国', 'url': 'https://www.ihep.org/feed/', 'kind': '考试与研究机构'}, {'name': '范德堡大学', 'region': '美国', 'url': 'https://news.vanderbilt.edu/feed/', 'kind': '院校发布'}])
FEEDS.extend(CAMPUS_FEEDS)
CAMPUS_NAMES = {f['name'] for f in CAMPUS_FEEDS+[KYOTO]} | {
    '新加坡国立大学','普林斯顿大学','哈佛大学新闻处','斯坦福大学','MIT 教育教学',
    '加州大学伯克利分校','剑桥大学','UBC 大学新闻','伦敦大学学院教育与社会研究所'}
KINDS = {f['name']:f['kind'] for f in FEEDS if 'kind' in f}
KINDS.update({f['name']:'官方发布' for f in BULLETINS})
HTML_PAGES = [KYOTO,
    {
        "name": "ISC Research",
        "url": "https://iscresearch.com/insights/",
        "region": "全球",
        "match": lambda path: path.startswith("/news-") or path.startswith("/insights/"),
        "limit": 12,
    },
    {
        "name": "COBIS",
        "url": "https://www.cobis.org.uk/our-network/blog",
        "region": "全球",
        "match": lambda path: "/our-network/blog/" in path and "/post/" in path,
        "limit": 10,
    },
]

XML_NAMED_ENTITIES = {"amp", "lt", "gt", "apos", "quot"}
ENTITY_RE = re.compile(r"&([A-Za-z][A-Za-z0-9]+);")

def clean(value):
    value = unescape(re.sub(r"<[^>]+>", " ", value or ""))
    return re.sub(r"\s+", " ", value).strip()

def sanitize_xml(payload):
    text = payload.decode("utf-8", errors="replace")
    # Some feeds contain HTML named entities (for example &nbsp;) inside XML text.
    # Escape unknown XML entities so ElementTree can parse the feed; clean() decodes them later.
    text = ENTITY_RE.sub(
        lambda match: match.group(0) if match.group(1) in XML_NAMED_ENTITIES
        else "&amp;" + match.group(1) + ";",
        text,
    )
    return text.encode("utf-8")

def child_text(element, names):
    for child in element.iter():
        tag = child.tag.rsplit("}", 1)[-1].lower()
        if tag in names and child.text:
            return child.text.strip()
    return ""

def item_link(element):
    for child in element:
        if child.tag.rsplit("}", 1)[-1].lower() == "link":
            href = child.attrib.get("href")
            if href:
                return href.strip()
            if child.text:
                return child.text.strip()
    return ""

def normalize_url(url):
    parts = urlsplit(url)
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                       if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid"}])
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/") or "/", query, ""))

def published_date(raw):
    if not raw:
        return ""
    raw = raw.strip()
    if re.fullmatch(r"\d{4}年\d{1,2}月\d{1,2}日", raw):
        try:
            return datetime.strptime(raw, "%Y年%m月%d日").date().isoformat()
        except ValueError:
            return ""
    try:
        dt = parsedate_to_datetime(raw)
    except Exception:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except Exception:
            # Accept date-only ISO values without guessing a day or timezone.
            try:
                return datetime.strptime(raw[:10], "%Y-%m-%d").date().isoformat()
            except Exception:
                return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(BEIJING).date().isoformat()

def relevant(x):
    name, title = x['source'], x['title']
    if name in ('麻省理工本科招生博客','弗吉尼亚大学招生办','伦敦政治经济学院学生博客','早稻田大学','范德堡大学','国际教育资讯 Study International'):
        return bool(re.search(r'admissions?|early decision|early action|deadlines?|applicants?|applications?|scholarships?|study abroad|studying abroad|international schools?|financial aid|tuition|visas?|exchange program|degree program|curriculum|entry requirements',title,re.I))
    if name == 'UK Visas and Immigration':
        return bool(re.search(r'student|graduate visa|study visa|education sponsor|child student',title,re.I))
    if name in CAMPUS_NAMES:
        if re.search(r'in memoriam|obituary|championship|vice.chancellor appointed',title,re.I):
            return False
        return bool(re.search(r'\b(students?|admissions?|tuition|applicants?|scholarships?|undergraduates?|graduates?|enro[l]+ments?|fellowships?|bursary|curricul(?:um|a)|teaching|education|educational|financial aid|degree programs?|study abroad|master.s|international exchange|doctoral|phd|class of 20\d\d)\b',title,re.I))
    if name == '滑铁卢大学':
        return bool(re.search(r'\b(students?|admissions?|tuition|applicants?|scholarships?|undergraduate|graduate admissions|enrolment|fellowship|bursary|curriculum|teaching|higher education|financial aid)\b', title,re.I))
    if name=='香港政府新闻网·教育与就业':
        return bool(re.search('學|教育|課程|院校|考試|文憑|升讀|教師',title))
    return not re.search('board meetings|transparency data:|corporate report:|meet (our|the team)|^meet [A-Z]|procurement|spending over|staff structure',title,re.I)

def classify(title, summary, source=""):
    text = (title + " " + summary).lower()
    source_lower = source.lower()
    if 'UCAS' in source or '本科招生博客' in source:
        return '全球升学申请'
    if source in ('广东省教育考试院','英格兰考试与评估署 STA','美国教育测量委员会'):
        return '考试与测评'
    if '招生办' in source or '本科招生' in source or re.search('招生|收生|入學|入学|申請入讀|admissions deadline|early action|university applications?',title,re.I):
        return "全球升学申请"
    if 'Ofqual' in source or re.search('文憑試|考試|評核',title):
        return "考试与测评"

    if source_lower in {"isc research", "cobis"}:
        return "国际学校情报"

    school_terms = [
        "international school", "international schools", "school admissions",
        "school enrolment", "school enrollment", "school group", "school groups",
        "school fees", "school market", "school operator", "school opening",
        "school development", "school recruitment", "school accreditation",
        "boarding school", "k-12", "k–12", "k–12 school", "international academy",
        "国际学校", "国际学校招生", "国际学校学费", "国际学校市场",
    ]
    if any(term in text for term in school_terms):
        return "国际学校情报"

    def has_term(term):
        return bool(re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text))

    rules = [
        ("全球升学申请", ["ucas", "common app", "student visa", "study permit", "admissions deadline", "university admissions", "university application", "college application"]),
        ("考试与测评", ["ielts", "toefl", "sat", "act test", "act exam", "esat", "tmua", "ucat", "map growth", "entrance exam", "admissions test", "exam results"]),
        ("国际课程研究", ["international baccalaureate", " ib diploma", "a-level", "alevel", "igcse", "curriculum", "ap course"]),
        ("AI与未来教育", ["artificial intelligence", "generative ai", "edtech", "education technology", "人工智能", "生成式ai"]),
        ("全球升学申请", ["university admissions", "university application", "college application", "student visa", "admissions deadline", "undergraduate admissions"]),
        ("教育行业研究", ["international student", "student mobility", "higher education", "tuition", "visa", "university sector"]),
    ]
    for category, terms in rules:
        if any(has_term(term) for term in terms):
            return category
    if re.search("考试|高考|中考|enem |jkbose|clat |thi đề", text):
        return "考试与测评"
    if re.search("招生|留学申请|奖学金|scholarship", text):
        return "全球升学申请"
    return "全球教育快讯"

def parse_feed(xml_bytes, feed):
    root = ET.fromstring(sanitize_xml(xml_bytes))
    entries = [e for e in root.iter() if e.tag.rsplit("}", 1)[-1].lower() in ("item", "entry")]
    results = []
    for entry in entries:
        title = clean(child_text(entry, {"title"}))
        link = item_link(entry)
        if not title or not link.startswith("http"):
            continue
        summary = clean(child_text(entry, {"description", "summary", "content", "encoded"}))
        date = published_date(child_text(entry, {"pubdate", "published", "updated", "date"}))
        results.append({
            "title": title[:240],
            "summary": (summary or "打开原文查看完整内容。")[:600],
            "source": feed["name"],
            "url": normalize_url(link),
            "category": classify(title, summary, feed["name"]),
            "region": feed["region"],
            "published": date,
        })
    return results

class LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.current_href = None
        self.current_text = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            attrs = dict(attrs)
            href = attrs.get("href")
            if href:
                self.current_href = href
                self.current_text = []

    def handle_data(self, data):
        if self.current_href:
            self.current_text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.current_href:
            self.links.append((self.current_href, clean(" ".join(self.current_text))))
            self.current_href = None
            self.current_text = []

class ArticleMetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.title_parts = []
        self.in_title = False
        self.h1_parts = []
        self.in_h1 = False
        self.jsonld_parts = []
        self.in_jsonld = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag.lower() == "meta":
            key = (attrs.get("property") or attrs.get("name") or "").lower()
            value = attrs.get("content", "")
            if key and value:
                self.meta[key] = value
        elif tag.lower() == "title":
            self.in_title = True
        elif tag.lower() == "h1":
            self.in_h1 = True
        elif tag.lower() == "script" and attrs.get("type", "").lower() == "application/ld+json":
            self.in_jsonld = True

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self.in_h1:
            self.h1_parts.append(data)
        if self.in_jsonld:
            self.jsonld_parts.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self.in_title = False
        elif tag.lower() == "h1":
            self.in_h1 = False
        elif tag.lower() == "script":
            self.in_jsonld = False

    def article(self):
        title = (
            self.meta.get("og:title")
            or self.meta.get("twitter:title")
            or clean(" ".join(self.h1_parts))
            or clean(" ".join(self.title_parts))
        )
        summary = (
            self.meta.get("og:description")
            or self.meta.get("description")
            or self.meta.get("twitter:description")
            or ""
        )
        date_raw = (
            self.meta.get("article:published_time")
            or self.meta.get("date")
            or self.meta.get("datepublished")
            or ""
        )
        if not date_raw and self.jsonld_parts:
            joined = " ".join(self.jsonld_parts)
            match = re.search(r'"datePublished"\s*:\s*"([^"]+)"', joined)
            if match:
                date_raw = match.group(1)
        return clean(title), clean(summary), published_date(date_raw)

def fetch_url(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.read(5_000_000)

def bulletin_entries(page, raw):
    text = raw.decode('utf-8',errors='replace')
    base = page['url']
    if 'ucas.com' in base:
        pattern = r'<h3[^>]*>\s*<a href="([^"]+)"[^>]*>([^<]+)</a></h3>\s*<p[^>]*><time datetime="([^"]+)"'
    else:
        pattern = r'<li[^>]*>\s*<a [^>]*href="([^"]+)"[^>]*>((?:(?!</a>).)+)</a>\s*<span[^>]*>([0-9-]+)</span>'
    entries=[]
    for href, label, date in re.findall(pattern,text,re.S|re.I):
        url=urljoin(base,unescape(href))
        day=published_date(date)
        if 5 <= len(clean(label)) <= 240 and day and urlsplit(url).netloc==urlsplit(base).netloc and url.startswith('https://'):
            entries.append(dict(source=page['name'],region=page['region'],url=url,
                                title=clean(label),summary='',published=day))
    return entries

def collect_html_page(page):
    if page == KYOTO:
        rows = []
        raw = fetch_url(page['url']).decode('utf8','replace')
        for block in raw.split('</article>'):
            link = re.search(r'<article about="(/en/news/[^"]+)"',block)
            date = re.search(r'<time datetime="([^"]+)"',block)
            heading = re.search(r'<h2 class="node-list__title">(.*?)</h2>',block,re.S)
            if link and date and heading and published_date(date[1]):
                rows.append(dict(title=clean(heading[1]),summary='打开原文查看完整内容。',
                    source=page['name'],region=page['region'],url=urljoin(page['url'],link[1]),
                    published=published_date(date[1])))
        return rows
    if page in BULLETINS:
        return bulletin_entries(page,fetch_url(page['url']))
    page_url = page["url"]
    parser = LinkCollector()
    parser.feed(fetch_url(page_url).decode("utf-8", errors="replace"))
    candidates = []
    seen = set()
    for href, anchor_text in parser.links:
        absolute = urljoin(page_url, href)
        parts = urlsplit(absolute)
        if parts.scheme != "https" or parts.netloc.lower() not in {
            urlsplit(page_url).netloc.lower(),
            "www." + urlsplit(page_url).netloc.lower(),
        }:
            continue
        if not page["match"](parts.path.lower()):
            continue
        normalized = normalize_url(absolute)
        if normalized in seen:
            continue
        seen.add(normalized)
        candidates.append((normalized, anchor_text))
    results = []
    for article_url, anchor_text in candidates[:page["limit"]]:
        try:
            meta_parser = ArticleMetaParser()
            meta_parser.feed(fetch_url(article_url).decode("utf-8", errors="replace"))
            title, summary, date = meta_parser.article()
            if not title:
                title = re.sub(r"^(read more about|read more)\s*", "", anchor_text, flags=re.I).strip()
            if not title:
                continue
            results.append({
                "title": title[:240],
                "summary": (summary or "打开原文查看完整内容。")[:600],
                "source": page["name"],
                "url": article_url,
                "category": "国际学校情报",
                "region": page["region"],
                "published": date,
            })
        except Exception as exc:
            print(f"[WARN] {page['name']} article {article_url}: {type(exc).__name__}: {exc}")
    return results

def translate_zh(text):
    if not text or len(re.findall(r'[\u4e00-\u9fff]', text)) >= max(1, len(text) * .3):
        return text
    query = urlencode(dict(client='gtx', sl='auto', tl='zh-CN', dt='t', q=text[:1200]))
    backup = urlencode(dict(client='dict-chrome-ex', sl='auto', tl='zh-CN', q=text[:1200]))
    for endpoint in ('https://translate.googleapis.com/translate_a/single?' + query,
                     'https://clients5.google.com/translate_a/t?' + backup):
        try:
            with urllib.request.urlopen(endpoint, timeout=5) as response:
                payload = json.load(response)
            if 'clients5.' in endpoint:
                result = payload[0] if isinstance(payload[0], str) else payload[0][0]
            else:
                result = ''.join(seg[0] for seg in payload[0] if seg and seg[0])
            if isinstance(result, str) and re.search('[一-鿿]', result):
                return result.strip()
        except (OSError, ValueError, TypeError, IndexError, KeyError):
            continue
    raise ValueError('No Chinese translation')


def localize(items, old):
    from concurrent.futures import ThreadPoolExecutor
    cache = {x['url']: x for x in old}
    def convert(item):
        prev = cache.get(item['url'], {})
        summary = re.sub(r' The post .* appeared first on The PIE News\s*\.$', '', item.get('summary') or '')
        if summary.startswith(item['title']) and 'Byline(s)' in summary:
            summary = re.sub(r'^.*?\d+:\d+ [AP]M\s*', '', summary[len(item['title']):]).split('Byline(s)')[0].strip()
        for key, raw in [('title_zh', item['title']), ('summary_zh', summary)]:
            field = key.removesuffix('_zh')
            if prev.get(field) == item.get(field) and re.search('[一-鿿]', prev.get(key) or ''):
                item[key] = prev[key]
                continue
            try:
                item[key] = translate_zh(raw)
            except Exception as exc:
                item.pop(key, None)
                print('[WARN] translation unavailable:', key, type(exc).__name__)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(convert, items))


def action_priority(x):
    title=(x['title']+' '+x.get('title_zh','')).casefold()
    if re.search(r'2-k|pre-k|balvatika|kindergarten|幼儿园|政府雇员|government employees|work visa|工作签证',title):
        return 0
    if re.search(r'student visa|study permit|licensed sponsors|study visa|签证|簽證|学签|留学许可|招生|录取|錄取|入学考试|申请截止|admissions?|application deadline|enrolment|applications? (?:open|close)',title):
        return 105
    if re.search(r'考试|考試|报名|報名|考期|分数线|高考|放榜|exam(?:s|ination)?\b|test dates?|\b(?:ielts|toefl|hkdse|ucas|tmua|esat|ucat)\b',title):
        return 98
    return 0

def priority_order(items):
    today = datetime.now(BEIJING).date()
    def score(x):
        title = (x['title']+' '+x.get('title_zh','')).casefold()
        age = (today - datetime.fromisoformat(x['published']).date()).days
        points = {'官方发布':12,'院校发布':9,'考试与研究机构':8}.get(x['source_type'],0)
        if re.search(r'happy holidays|season.s greetings|merry christmas|drama series|holiday greetings|节日快乐|圣诞快乐',title):
            return -500-age
        if re.search(r'管理办法|学位委员会|人才培养专项|学位政策|招生简章|延期|截止|deadline|entry requirements|application(s)? (open|close)',title):
            points += 78
        elif re.search(r'admission|apply|applications?|tuition|financial aid|visa|licensed sponsors|evaluation policy|scholarship|招生|报考|报名|学费|申请|签证|录取|奖学金|学历认证',title):
            points += 58
        elif re.search(r'考试|考期|分数线|高考|闭校|大学关闭|accreditation|accreditor|college closure|cut scores|exam(s|ination)?\b|state tests|thi lớp|sáp nhập',title):
            points += 45
        elif re.search(r'education policy|funding|tax credit|regulation|政策|资助|教育部|phone bans|scam warning',title):
            points += 25
        if re.search(r'childcare|early years|statistical release|webinar|revised direction|concert|winter break|alumni|graduation|year in review|校园生活|毕业典礼', title):
            points -= 34
        if re.search(r'大學城|大学城|招生政策|考试改革|学位认证|accreditor|cbt centre|机考中心', title):
            points+=65
        action=action_priority(x)
        if age<=7 and x['source_type']=='官方发布' and (action or re.search(r'deadline|截止|延期|考试院|放榜|成绩|资助',title)):
            points += 85
        if action and age<=7:
            points += action
        elif re.search(r'2-k|pre-k|government employees|幼儿园',title):
            points-=65
        return points - 26*age + (65 if age<=1 else 0)

    ordered=sorted(items,key=lambda x:(score(x),x['published']),reverse=True)
    lead, rest, seen = [], [], set()
    for x in ordered:
        source=x['source']
        if len(lead)<5 and source not in seen and score(x)>=10:
            lead.append(x)
            seen.add(source)
        else:
            rest.append(x)
    # Preserve source diversity among similarly important reports only.
    return sorted(lead + rest, key=lambda x: (x["published"][:4]==str(today.year), score(x)//15), reverse=True)

def balanced(items):
    from datetime import timedelta
    from collections import defaultdict
    today = datetime.now(BEIJING).date()
    cutoff = (today - timedelta(days=14)).isoformat()
    ordered = sorted((x for x in items if relevant(x) and x.get('published') and x['published'] <= today.isoformat()),
                     key=lambda x: x['published'], reverse=True)
    by_source = defaultdict(list)
    for x in ordered:
        if x['published'] >= cutoff:
            by_source[x['source']].append(x)
    picks = []
    used = set()
    def add(x):
        key = re.sub(r'[^\w]+', '', x['title'].casefold())
        if key and key not in used and len(picks) < MAX_ITEMS:
            picks.append(x)
            used.add(key)
    # Reserve a small share before publisher quotas can crowd out deadlines.
    urgent=[x for group in by_source.values() for x in group if action_priority(x) and x['published'] >= (today-timedelta(days=3)).isoformat()]
    for x in priority_order(urgent)[:8]:
        add(x)
    # Keep current primary announcements ahead of older campus news.
    for x in priority_order([x for x in ordered if x['published']==today.isoformat() and x['source_type']=='官方发布'])[:10]:
        add(x)
    # Reserve space for recent primary sources before high-volume feeds.
    for group in by_source.values():
        article = group[0]
        if article['source_type'] in ('官方发布','院校发布','考试与研究机构') and article['published'] >= (cutoff if article['source'] in {b['name'] for b in BULLETINS} else (today - timedelta(days=7)).isoformat()):
            add(article)
    # Give same-day reports priority, rotating publishers before backfilling.
    for i in range(6):
        for group in by_source.values():
            if len(group) > i and group[i]['published'] == today.isoformat():
                add(group[i])
    for i in range(6):
        for group in by_source.values():
            if len(group) > i:
                add(group[i])
    for x in ordered:
        add(x)
    return priority_order(picks)

def main():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    existing_sources = data.get("sources", [])
    collected = []
    errors = []
    successful_feeds = 0

    from concurrent.futures import ThreadPoolExecutor
    def read_feed(feed):
        return [x for x in parse_feed(fetch_url(feed["url"]), feed) if x["published"] and x["url"].startswith("https://")]
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = {pool.submit(read_feed, feed): feed for feed in FEEDS}
    for job in jobs:
        feed = jobs[job]
        try:
            entries = job.result()
            if not entries:
                raise ValueError("No dated HTTPS articles")
            collected.extend(entries)
            successful_feeds += 1
            print(f"[OK] {feed['name']}: {len(entries)} entries")
        except Exception as exc:
            errors.append(f"{feed['name']}: {type(exc).__name__}: {exc}")
            print(f"[WARN] {feed['name']}: {type(exc).__name__}: {exc}")

    successful_pages = 0
    for page in BULLETINS + HTML_PAGES:
        try:
            entries = collect_html_page(page)
            if not entries: raise ValueError("No dated announcements")
            collected.extend(entries)
            successful_pages += 1
            print(f"[OK] {page['name']} public page: {len(entries)} entries")
        except Exception as exc:
            errors.append(f"{page['name']} page: {type(exc).__name__}: {exc}")
            print(f"[WARN] {page['name']} page: {type(exc).__name__}: {exc}")

    if not collected:
        raise RuntimeError("No articles collected; existing data preserved. " + "; ".join(errors))

    seen = set()
    unique = []
    for item in sorted(collected, key=lambda x: x["published"], reverse=True):
        key = normalize_url(item["url"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)

    # Retain previously collected articles within the rolling display limit.
    merged = {normalize_url(item["url"]): item for item in data.get("items", []) if item.get("url")}
    for item in unique:
        merged[normalize_url(item["url"])] = item
    for item in merged.values():
        name=item['source']
        if name in ('Department for Education','UK Visas and Immigration','香港教育局','香港政府新闻网·教育与就业','英国教育部教育博客','英格兰考试监管局 Ofqual','英格兰教育标准局 Ofsted','Ofqual 考试政策解读'):
            kind='官方发布'
        elif '招生办' in name or name in ('剑桥大学','加州大学伯克利分校','UBC 大学新闻','MIT 教育教学','麻省理工本科招生博客'):
            kind='院校发布'
        elif name in ('OECD 教育与技能','剑桥国际教育博客','美国大学招生咨询协会 NACAC','联合国教科文组织全球教育监测报告','HEPI','COBIS','ISC Research','欧洲高教研究'):
            kind='考试与研究机构'
        else:
            kind='媒体与行业'
        item['featured_uni'] = name in CAMPUS_NAMES
        item['source_type'] = '院校发布' if item['featured_uni'] else KINDS.get(name,kind)
        item["category"] = classify(item.get("title", ""), item.get("summary", ""), item.get("source", ""))
    previous = data.get("items", [])
    data["items"] = balanced(merged.values())
    if not data["items"]:
        raise RuntimeError("No valid dated articles")
    localize(data["items"], previous)
    from terms import review
    for item in data["items"]:
        review(item)
    data["items"]=priority_order(data["items"])
    data.pop("supplemented_at", None)
    data["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    data["collection"] = {
        "feed_count": len(FEEDS),
        "successful_feed_count": successful_feeds,
        "page_count": len(HTML_PAGES)+len(BULLETINS),
        "successful_page_count": successful_pages,
        "collected_count": len(collected),
        "unique_count": len(unique),
        "displayed_count": len(data["items"]),
        "target_per_day": "30-50; actual count is not padded",
        "errors": errors,
    }
    data["sources"] = existing_sources
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] saved {len(data['items'])} unique items")

if __name__ == "__main__":
    main()
