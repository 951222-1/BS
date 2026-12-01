import unittest
from datetime import datetime, timezone, timedelta

from update import eligible, extract_competitions, parse_deadline, classify, build_entries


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
        self.assertEqual(eligible('歡迎學生報名'), '資格待確認')

    def test_only_relevant_technology_competitions(self):
        self.assertFalse(classify('長照影音徵件', '拍片紀錄照護故事'))
        self.assertTrue(classify('AI智慧照護創新競賽', '居家照護系統'))
        self.assertFalse(classify('AI for Pets', '寵物創意徵件'))
        self.assertFalse(classify('AI 日語創意行銷競賽', '網站推薦長照比賽'))
        self.assertFalse(classify('氫能教育競賽', 'AI智慧照護相關推薦'))
        self.assertTrue(classify('2028 全國 AI 專題創新競賽', '歡迎各類 AI 應用提案'))
        self.assertFalse(classify('2028 AI 新詩創意競賽', 'AI 生成詩詞'))

    def test_closed_or_unknown_not_presented_as_open(self):
        now = datetime(2026, 12, 2, tzinfo=timezone(timedelta(hours=8)))
        entries = build_entries([{'title':'AI智慧照護競賽','url':'https://x.test/a','text':'含五專一至三年級，報名截止115年12月1日23:59','source':'測試'}, {'title':'AI長照創新競賽','url':'https://x.test/b','text':'歡迎學生報名','source':'測試'}], now)
        self.assertEqual([e['status'] for e in entries], ['已截止', '期限待確認'])

    def test_auto_discovery_does_not_claim_eligibility(self):
        now=datetime(2026,12,1,tzinfo=timezone(timedelta(hours=8)))
        item={'title':'AI 智慧照護競賽','url':'https://x.test/c','text':'五專一至三年級可參加，報名截止115年12月30日23:59','source':'自動擷取'}
        self.assertEqual(build_entries([item],now)[0]['status'],'資格待確認')


if __name__ == '__main__':
    unittest.main()
