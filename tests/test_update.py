import unittest
from datetime import datetime, timezone, timedelta

from update import eligible, extract_competitions, parse_deadline, classify, build_entries, extract_source_links, dedupe_entries, SOURCES


class UpdateTests(unittest.TestCase):
    def test_listing_only_real_competition_links(self):
        html = '<a href="/tw/competitions/abc123">智慧照護AI競賽</a><a href="/tw/competitions?keyword=AI">搜尋</a>'
        self.assertEqual(extract_competitions(html, 'https://bhuntr.com'), [('智慧照護AI競賽', 'https://bhuntr.com/tw/competitions/abc123')])

    def test_date_requires_explicit_deadline(self):
        self.assertEqual(parse_deadline('報名截止時間為115年12月1日23:59'), '2026-12-01T23:59:00+08:00')
        self.assertEqual(parse_deadline('報名截止日期⎮即日起至2027年03月11日(週四)下午17:00截止'), '2027-03-11T17:00:00+08:00')
        self.assertIsNone(parse_deadline('2027年4月頒獎，歡迎參加'))

    def test_student_eligibility(self):
        self.assertEqual(eligible('高中職（含五專一至三年級）'), '五專一至三年級')
        self.assertEqual(eligible('大專校院（含五專四至五年級）'), '五專四至五年級')
        self.assertEqual(eligible('參賽企業須繳費'), '不適合')
        self.assertEqual(eligible('學生組：專科四年級以上可報名；企業組：需具公司登記'), '五專四至五年級')
        self.assertEqual(eligible('歡迎學生報名'), '資格待確認')

    def test_only_relevant_technology_competitions(self):
        self.assertFalse(classify('長照影音徵件', '拍片紀錄照護故事'))
        self.assertTrue(classify('AI智慧照護創新競賽', '居家照護系統'))
        self.assertFalse(classify('AI for Pets', '寵物創意徵件'))
        self.assertFalse(classify('AI 日語創意行銷競賽', '網站推薦長照比賽'))
        self.assertFalse(classify('氫能教育競賽', 'AI智慧照護相關推薦'))
        self.assertTrue(classify('2028 全國 AI 專題創新競賽', '歡迎各類 AI 應用提案'))
        self.assertFalse(classify('2028 AI 新詩創意競賽', 'AI 生成詩詞'))
        self.assertTrue(classify('【InnoServe競賽須知公告】2027第32屆大專校院資訊應用服務創新競賽', '智慧照護組開放報名'))

    def test_closed_or_unknown_not_presented_as_open(self):
        now = datetime(2026, 12, 2, tzinfo=timezone(timedelta(hours=8)))
        entries = build_entries([{'title':'AI智慧照護競賽','url':'https://x.test/a','text':'含五專一至三年級，報名截止115年12月1日23:59','source':'測試'}, {'title':'2027 AI長照創新競賽','url':'https://x.test/b','text':'歡迎學生報名','source':'測試'}], now)
        self.assertEqual([e['status'] for e in entries], ['已截止', '期限待確認'])

    def test_auto_discovery_does_not_claim_eligibility(self):
        now=datetime(2026,12,1,tzinfo=timezone(timedelta(hours=8)))
        item={'title':'AI 智慧照護競賽','url':'https://x.test/c','text':'五專一至三年級可參加，報名截止115年12月30日23:59','source':'自動擷取'}
        self.assertEqual(build_entries([item],now)[0]['status'],'資格待確認')

    def test_undated_old_or_generic_posts_are_not_active_candidates(self):
        now=datetime(2027,1,2,tzinfo=timezone(timedelta(hours=8)))
        candidates=[{'title':'智策AI：2026資策會AI創新實戰大賽','url':'https://x.test/old','text':'過去活動','source':'資策會'}, {'title':'智慧創新大賞 Best AI Awards','url':'https://x.test/generic','text':'首頁','source':'經濟部'}, {'title':'2027智慧照護黑客松','url':'https://x.test/future','text':'報名資訊待公告','source':'測試'}]
        self.assertEqual([e['title'] for e in build_entries(candidates,now)],['2027智慧照護黑客松'])
        dec=datetime(2026,12,22,tzinfo=timezone(timedelta(hours=8)))
        self.assertEqual(build_entries([{'title':'智策AI：2026資策會AI創新實戰大賽徵件至10/11止','url':'https://x.test/old','text':'未載明截止','source':'資策會'}],dec),[])

    def test_organizer_news_table_uses_row_title_not_read_more(self):
        html='<table><tr><td>【報名開始】2027 資訊應用服務創新競賽</td><td>2027/01/01</td><td><a href="/News/Details/99">閱讀更多</a></td></tr><tr><td>【得獎名單】2026 智慧照護競賽</td><td><a href="/News/Details/88">閱讀更多</a></td></tr></table>'
        self.assertEqual(extract_source_links('資服競賽',html,'https://innoserve.tca.org.tw/News'), [('【報名開始】2027 資訊應用服務創新競賽','https://innoserve.tca.org.tw/News/Details/99')])

    def test_school_announcements_ignore_results(self):
        html='<a href="/Front/3000/3500/News.aspx?Sn=1">2027智慧健康照護競賽開放報名</a><a href="/Front/3000/3500/News.aspx?Sn=2">2027智慧健康照護競賽決賽結果</a>'
        self.assertEqual(extract_source_links('臺南護專',html,'https://rd.ntin.edu.tw/'), [('2027智慧健康照護競賽開放報名','https://rd.ntin.edu.tw/Front/3000/3500/News.aspx?Sn=1')])

    def test_organizer_only_deadline_formats(self):
        self.assertEqual(parse_deadline('報名截止：115年10月5日（星期一）中午12時'), '2026-10-05T12:00:00+08:00')
        self.assertEqual(parse_deadline('報名日期(線上)：115年8月3日開放報名至115年10月5日(一)4:00pm截止'), '2026-10-05T16:00:00+08:00')
        self.assertEqual(parse_deadline('報名日期(線上)：115年8月3日(一)9:00am開放報名至115年10月5日(一)4:00pm截止，請於截止日下午3時59分59秒前完成報名。'), '2026-10-05T16:00:00+08:00')
        self.assertEqual(parse_deadline('報名日期 ( 線上 ) ： 115 年 8 月 3 日 ( 一 )9:00am 開放報名至 115 年 10 月 5 日 ( 一 )4:00pm 截止'), '2026-10-05T16:00:00+08:00')
        self.assertEqual(parse_deadline('報名截止：2026年10月5日（一）中午12:00'), '2026-10-05T12:00:00+08:00')

    def test_same_contest_announcement_keeps_registration_page(self):
        old={'title':'2026全國智慧健康照護創新創業競賽活動簡章與相關訊息','url':'https://school.test/a','source':'臺南護專'}
        sign_up={'title':'2026全國智慧健康照護創新創業競賽開放報名','url':'https://school.test/b','source':'臺南護專'}
        self.assertEqual(dedupe_entries([old,sign_up]),[sign_up])

    def test_curated_hackathon_and_award_dedupe_secondary_posts(self):
        primary={'title':'HSIL Hackathon 2027 臺灣站・健康與醫療系統創新黑客松','url':'https://host.test/'}
        secondary={'title':'HSIL Hackathon 2027 臺灣站 健康與醫療系統創新黑客松','url':'https://aggregator.test/'}
        self.assertEqual(dedupe_entries([primary,secondary]),[primary])

    def test_moea_award_and_hackathon_discovery(self):
        self.assertIn('經濟部產業技術司', SOURCES)
        self.assertIn('資策會數轉院', SOURCES)
        self.assertIn('資策會 iEvents', SOURCES)
        self.assertIn('總統盃黑客松', SOURCES)
        self.assertTrue(classify('2027智慧創新大賞', 'AI應用類與學生組'))
        self.assertTrue(classify('HSIL Hackathon 2027 健康醫療黑客松', '運用 AI 改善照護'))
        self.assertFalse(classify('2026總統盃黑客松：智慧農業', '農業韌性與災害'))

    def test_official_source_listing_filters_non_contests(self):
        html='<a href="/Mns/doit/news/News.aspx?news_id=1">2027智慧創新大賞徵件中</a><a href="/Mns/doit/news/News.aspx?news_id=2">2027智慧創新大賞得獎名單</a>'
        self.assertEqual(extract_source_links('經濟部產業技術司',html,'https://www.moea.gov.tw/Mns/doit/news/News.aspx'),[('2027智慧創新大賞徵件中','https://www.moea.gov.tw/Mns/doit/news/News.aspx?news_id=1')])


if __name__ == '__main__':
    unittest.main()
