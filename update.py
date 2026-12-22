"""Monthly public-source discovery; uncertain items are never marked eligible."""
from __future__ import annotations
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse
from urllib.request import Request, urlopen

TZ = timezone(timedelta(hours=8))
ROOT = Path(__file__).resolve().parent
SOURCES = {
    '獎金獵人': ['https://bhuntr.com/tw/competitions?keyword=' + quote(q) for q in ('AI', '照護', '醫療', '高齡', '黑客松', '健康')],
    '數位發展部': ['https://moda.gov.tw/ADI/news/events/772', 'https://moda.gov.tw/ADI/news/bulletin-board/953'],
    '資策會': ['https://www.iii.org.tw/zh-TW/news/events-and-classes', 'https://www.iii.org.tw/zh-TW/news/newsroom'],
    '臺南護專': ['https://rd.ntin.edu.tw/Front/3000/3500/News.aspx?id=Tcnx67x3qlU='],
    '資服競賽': ['https://innoserve.tca.org.tw/News', 'https://innoserve.tca.org.tw/News?page=2'],
    '中華資訊與科技教育學會': ['https://www.cacet.org/news-zh/recent-events-zh'],
    '經濟部產業技術司': ['https://www.moea.gov.tw/Mns/doit/news/News.aspx?kind=1&menu_id=13419'],
    '經濟部智慧創新大賞': ['https://bestaiawards.tca.org.tw/index.php?act=article&code=list&ids=2'],
    '資策會數轉院': ['https://ideas-dtri.iii.org.tw/category/%E6%B4%BB%E5%8B%95%E8%B3%87%E8%A8%8A/'],
    '資策會 iEvents': ['https://ievents.iii.org.tw/EventList.aspx'],
    '總統盃黑客松': ['https://presidential-hackathon.taiwan.gov.tw/news'],
}
SEEDS = [
    {'title':'2026 全國 AI 專題創意競賽', 'url':'https://phpweb4.nutn.edu.tw/ilt/wordpress/?page_id=4308', 'source':'主辦單位・臺南大學', 'hint':'可將智慧長照科技專題作為作品；五專一至三年級參加高中職組。'},
    {'title':'2027 全國創意與智慧科技競賽暨 AI 協作挑戰賽', 'url':'https://www.cacet.org/web/2027creation/', 'source':'主辦單位・中華資訊與科技教育學會', 'hint':'AI 應用或機器人主題可用於智慧照護；五專組別尚待主辦方確認。'},
]
CARE = re.compile(r'長照|照護|高齡|銀髮|樂齡|健康|醫療|復健|輔具|居家照顧')
TECH = re.compile(r'AI|人工智慧|智慧|科技|數位|程式|機器人|IoT|物聯網|資訊|創新', re.I)
CONTEST = re.compile(r'競賽|比賽|大賽|大賞|黑客松|Hackathon|創新獎|徵選|挑戰賽|創意賽',re.I)

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.href=None; self.chunks=[]; self.text=[]; self.skip=0
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style','noscript'): self.skip+=1
        if tag == 'a': self.href=dict(attrs).get('href'); self.chunks=[]
    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)
            if self.href is not None: self.chunks.append(data)
    def handle_endtag(self, tag):
        if tag in ('script','style','noscript') and self.skip: self.skip-=1
        if tag == 'a' and self.href is not None:
            self.links.append((' '.join(' '.join(self.chunks).split()), self.href)); self.href=None

def parsed(html):
    p=Links(); p.feed(html); return p

class NewsRows(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows=[]; self.active=False; self.text=[]; self.href=None; self.cell=0; self.in_cell=False
    def handle_starttag(self,tag,attrs):
        if tag=='tr': self.active=True; self.text=[]; self.href=None; self.cell=0
        if tag=='td' and self.active: self.cell+=1; self.in_cell=True
        if self.active and tag=='a': self.href=dict(attrs).get('href')
    def handle_data(self,data):
        if self.active and self.in_cell and self.cell==1: self.text.append(data)
    def handle_endtag(self,tag):
        if tag=='td': self.in_cell=False
        if tag=='tr' and self.active:
            self.rows.append((' '.join(' '.join(self.text).split()),self.href)); self.active=False

def extract_source_links(name,html,base):
    if name=='資服競賽':
        rows=NewsRows(); rows.feed(html); links=rows.rows
    elif name=='獎金獵人': return extract_competitions(html,base)
    else: links=parsed(html).links
    result=[]; seen=set()
    for title,href in links:
        if not title or not href or not CONTEST.search(title): continue
        if re.search(r'得獎|獲獎|結果|決賽|入圍|頒獎|複賽|成果|名單|工作坊|觀賽|報導|研討會|說明會|課程|培訓',title): continue
        if name in ('資服競賽','臺南護專') and not re.search(r'報名|徵件|須知|簡章|公告事項',title): continue
        if not (CARE.search(title) or TECH.search(title)): continue
        url=urljoin(base,href).split('#')[0]
        if urlparse(url).netloc!=urlparse(base).netloc or url in seen: continue
        seen.add(url); result.append((title,url))
    return result

def fetch(url):
    req=Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; StudentCareContestTracker/1.0)'})
    with urlopen(req, timeout=25) as response:
        charset=response.headers.get_content_charset() or 'utf-8'
        return response.read(2_500_000).decode(charset, errors='replace')

def render_js(url):
    """Render JavaScript listings when Playwright is available in CI."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        try:
            page=browser.new_page(locale='zh-TW')
            page.goto(url,wait_until='domcontentloaded',timeout=35000)
            page.wait_for_timeout(4000)
            return page.content()
        finally: browser.close()

def extract_competitions(html, base):
    result=[]; seen=set()
    for title,href in parsed(html).links:
        url=urljoin(base,href).split('#')[0]
        if re.fullmatch(r'https://bhuntr\.com/tw/competitions/[A-Za-z0-9_-]+',url) and title and url not in seen:
            seen.add(url); result.append((title,url))
    return result

def eligible(text):
    if re.search(r'五專.{0,6}一.{0,4}三年級|五專[1-3]年級',text): return '五專一至三年級'
    if re.search(r'五專.{0,6}四.{0,4}五年級|五專[4-5]年級|專科四年級以上',text): return '五專四至五年級'
    if re.search(r'五專|專科生',text): return '五專可參加（組別待確認）'
    if re.search(r'學生組|學生參賽|大專校院',text): return '資格待確認'
    if re.search(r'參賽企業|限企業|公司法人|需具公司登記',text): return '不適合'
    return '資格待確認'

def parse_deadline(text):
    # Only explicit submission/registration deadlines, not award or event dates.
    special=re.search(r'報名日期.{0,80}?開放報名至\s*(\d{3,4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日\s*(?:\([^)]*\))?\s*(\d{1,2}):?(\d{2})\s*(am|pm)',text,re.I|re.S)
    if special:
        y,mo,d,h,minute,period=special.groups(); hour=int(h)%12+(12 if period.lower()=='pm' else 0)
        return datetime(int(y)+(1911 if int(y)<1911 else 0),int(mo),int(d),hour,int(minute),tzinfo=TZ).isoformat()
    midday=re.search(r'報名截止[：:\s]*(\d{3,4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日\s*(?:[（(][^）)]*[）)])?\s*中午\s*(\d{1,2})\s*(?:時|:(\d{2}))',text)
    if midday:
        y,mo,d,h,minute=midday.groups(); y=int(y); return datetime(y+(1911 if y<1911 else 0),int(mo),int(d),int(h),int(minute or 0),tzinfo=TZ).isoformat()
    for pattern in (r'報名截止日期[^\d]{0,15}至\s*(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日\s*(?:\([^)]*\))?\s*下午\s*(\d{1,2}):?(\d{2})',
                    r'(?:報名截止(?:時間|日期|日)?|徵件(?:截止|至)|投稿(?:截止|期限)|報名期間.{0,30}?至)\s*[：:為]?\s*(?:民國)?\s*(\d{3,4})\s*[年/.-]\s*(\d{1,2})\s*[月/.-]\s*(\d{1,2})\s*日?\s*(?:\(.*?\))?\s*(?:(?:下午|上午)?\s*(\d{1,2})\s*[時:]\s*(\d{1,2}))?',
                    r'徵件期間\s*\d{4}-\d\d-\d\d\s+\d\d:\d\d\s+至\s+(\d{4})-(\d\d)-(\d\d)\s+(\d\d):(\d\d)'):
        m=re.search(pattern,text,re.S)
        if m:
            y,mo,d,h,mi=m.groups(); y=int(y); y+=1911 if y<1911 else 0
            try:
                # The first pattern is a local Taiwan time. Directory UTC offsets vary; prefer the prose deadline.
                return datetime(y,int(mo),int(d),int(h or 23),int(mi or 59),tzinfo=TZ).isoformat()
            except ValueError: continue
    return None

def classify(title,text):
    if not CONTEST.search(title): return False
    # Listing detail pages embed unrelated recommendations: only the title can prove topicality.
    if re.search(r'寵物|Pets|梗圖|攝影|短影音|微電影|小論文|行銷|氫能|新詩|圖文|出題|日語|農業|棒球',title,re.I): return False
    if '資訊應用服務創新競賽' in title: return True
    if '智慧創新大賞' in title or '智策AI' in title: return True
    if CARE.search(title) and TECH.search(title+' '+text[:500]): return True
    return bool(re.search(r'(?:全國|大專|校園).{0,16}(?:AI|人工智慧|智慧科技).{0,16}(?:專題|創意|創新|應用|挑戰)',title,re.I))

def build_entries(candidates, now):
    entries=[]; seen=set()
    for c in candidates:
        url=c['url']
        if url in seen or not classify(c['title'],c.get('text','')): continue
        seen.add(url); text=c.get('text',''); deadline=parse_deadline(text)
        if deadline is None:
            year=re.search(r'20\d{2}',c['title'])
            if year is None or int(year.group())<now.year: continue
            short_date=re.search(r'徵件至\s*(\d{1,2})/(\d{1,2})\s*止',c['title'])
            if short_date and (int(year.group()),int(short_date[1]),int(short_date[2]))<(now.year,now.month,now.day): continue
        qualification=eligible(text)
        if qualification=='不適合': continue
        status=('期限待確認' if not deadline else '已截止' if datetime.fromisoformat(deadline)<now else '資格待確認')
        entries.append({'title':c['title'], 'url':url, 'source':c['source'], 'deadline':deadline, 'eligibility':qualification, 'status':status, 'note':c.get('hint','依主辦單位簡章確認長照主題、組別與報名條件。')})
    return sorted(entries,key=lambda e:(e['status'] not in ('可報名','資格待確認'),e['deadline'] or '9999',e['title']))

def dedupe_entries(entries):
    """Collapse multiple announcements for the same edition; curated records win."""
    result={}
    for entry in entries:
        title=re.sub(r'[\s【】「」_~｜・、，,（）()·]', '', entry['title'])
        match=re.search(r'20\d{2}.{0,55}?(?:競賽|大賽|大賞|黑客松|挑戰賽)',title)
        key=match.group(0) if match else entry['url']
        previous=result.get(key)
        if previous is None or ('開放報名' in entry['title'] and '開放報名' not in previous['title'] and previous['source']==entry['source']):
            result[key]=entry
    return list(result.values())

def discover():
    candidates=[]; health={}; seen=set()
    for seed in SEEDS:
        try:
            html=fetch(seed['url']); p=parsed(html)
            candidates.append({**seed,'text':' '.join(p.text)})
        except Exception as exc: health[seed['source']]=str(exc)
    for name,urls in SOURCES.items():
        health[name]={'checked':0,'failed':[],'candidates':0}
        for url in urls:
            try:
                html=render_js(url) if name in ('獎金獵人','資策會') and os.environ.get('USE_BROWSER')=='1' else fetch(url)
                health[name]['checked']+=1; p=parsed(html)
                links=extract_source_links(name,html,url)
                for title,link in links[:25]:
                    if link in seen or not CONTEST.search(title) or not (CARE.search(title) or TECH.search(title)): continue
                    seen.add(link); health[name]['candidates']+=1
                    try:
                        detail=parsed(render_js(link) if name=='獎金獵人' and os.environ.get('USE_BROWSER')=='1' else fetch(link)); body=' '.join(detail.text)
                        candidates.append({'title':title,'url':link,'source':name,'text':body})
                    except Exception: pass
            except Exception as exc: health[name]['failed'].append({'url':url,'reason':str(exc)[:180]})
    return candidates, health

def main():
    now=datetime.now(TZ); candidates,health=discover(); entries=build_entries(candidates,now)
    curated=json.loads((ROOT/'curated.json').read_text(encoding='utf-8'))
    curated_titles={item['title'].replace(' ','') for item in curated}
    entries=[e for e in entries if e['title'].replace(' ','') not in curated_titles]
    entries=dedupe_entries(curated+entries)
    # Fail closed: don't overwrite a previously useful index on complete source failure.
    if not any(v.get('checked',0) for v in health.values() if isinstance(v,dict)) and not entries:
        print('No reachable source; preserving previous data',file=sys.stderr); return 1
    payload={'updated_at':now.isoformat(timespec='seconds'),'frequency':'每月 1 日（台灣時間 08:00）','entries':entries,'sources':health}
    (ROOT/'data.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('sources',health,'entries',len(entries),'open',sum(e['status']=='可報名' for e in entries))
    return 0

if __name__=='__main__': raise SystemExit(main())
