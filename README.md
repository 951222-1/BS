# 照護創新雷達

為五專學生整理智慧長照、AI、健康科技與機器人相關競賽：[公開網站](https://951222-1.github.io/BS/)。

## 更新方式

- GitHub Actions 於**每月 1 日台灣時間 08:00**執行，也可在 Actions 頁面手動啟動。
- `update.py` 檢查獎金獵人、數位發展部、資策會、臺南護專、InnoServe、中華資訊與科技教育學會，以及**經濟部產業技術司、智慧創新大賞官網、資策會數轉院／iEvents、總統盃黑客松**等公開頁面；JavaScript 列表使用 Playwright。掃描後產生 `data.json` 並部署 GitHub Pages。
- 「可報名」只用於**有明確截止日且明列五專資格**的比賽。未明列五專年級、無期限、已截止，均分開標示。網頁開啟時會重新計算是否截止。
- `curated.json` 保存已核對主辦官網的比賽；自動掃描新項目只能作為候選，請以官網為準。新增資料來源可在 `update.py` 的 `SOURCES` 增加網址及對應解析方式。
- 黑客松須符合智慧健康／照護主題才收錄；總統盃黑客松若當年度主題不符（例如 2026 智慧農業）不會顯示為適合的比賽。官網只有截止日期、沒有時間的比賽會標示「時間未公告」。
- 各站若改版或阻擋自動訪問，來源錯誤會在頁面呈現。GitHub Actions 排程可能延遲；若超過 40 天沒有更新，網站會顯示警告。

## 本機驗證

```bash
python -m unittest discover -s tests -v
node tests/test_site.js
python update.py
python -m http.server 8000
```

瀏覽 `http://localhost:8000`；要完整測試 JavaScript 網站擷取，先安裝 `playwright` 與 Chromium，再設 `USE_BROWSER=1` 執行。由於來源頁面不保證穩定，資格與日期有疑義時必須查看原始公告。

## 目前人工核對的原始公告

- [國立臺南大學：2026 全國 AI 專題創意競賽](https://phpweb4.nutn.edu.tw/ilt/wordpress/?page_id=4308)：明列五專一至三年級；2026-12-01 23:59 截止。
- [中華資訊與科技教育學會：2027 全國創意與智慧科技競賽](https://www.cacet.org/web/2027creation/)：[資格頁](https://www.cacet.org/web/2027creation/eligibility.html)尚未明列五專如何分組；2027-03-11 17:00 截止，參賽費 NT$800。請先詢問主辦方。
- [經濟部：2027 智慧創新大賞](https://bestaiawards.tca.org.tw/index.php?act=article&code=detail&ids=167)：學生組明定專科四年級以上；專一至專三不可報名。2027-03-11 16:00 截止。
- [臺大 HEAL：2027 HSIL 健康與醫療系統創新黑客松](https://www.hsilhackathontaiwan.com/)：年滿 15 歲可申請；未滿 18 歲須監護人同意。2027-03-07 截止，官網未列具體時刻。
