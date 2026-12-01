# 照護創新雷達

為五專學生整理智慧長照、AI、健康科技與機器人相關競賽：[公開網站](https://951222-1.github.io/BS/)。

## 更新方式

- GitHub Actions 於**每月 1 日台灣時間 08:00**執行，也可在 Actions 頁面手動啟動。
- `update.py` 檢查獎金獵人、數位發展部數位產業署、資策會、臺南護專技術合作組、資訊應用服務創新競賽（InnoServe）及中華資訊與科技教育學會的公開列表，以及 `SEEDS` 中的主辦官網；JavaScript 列表使用 Playwright。掃描後產生 `data.json` 並部署 GitHub Pages。
- 「可報名」只用於**有明確截止日且明列五專資格**的比賽。未明列五專年級、無期限、已截止，均分開標示。網頁開啟時會重新計算是否截止。
- `curated.json` 保存已核對主辦官網的比賽；自動掃描新項目只能作為候選，請以官網為準。新增資料來源可在 `update.py` 的 `SOURCES` 增加網址及對應解析方式。
- 各站若改版或阻擋自動訪問，來源錯誤會在頁面呈現。GitHub Actions 排程可能延遲；若超過 40 天沒有更新，網站會顯示警告。

## 本機驗證

```bash
python -m unittest discover -s tests -v
python update.py
python -m http.server 8000
```

瀏覽 `http://localhost:8000`；要完整測試 JavaScript 網站擷取，先安裝 `playwright` 與 Chromium，再設 `USE_BROWSER=1` 執行。由於來源頁面不保證穩定，資格與日期有疑義時必須查看原始公告。

## 目前人工核對的原始公告

- [國立臺南大學：2026 全國 AI 專題創意競賽](https://phpweb4.nutn.edu.tw/ilt/wordpress/?page_id=4308)：明列五專一至三年級；2026-12-01 23:59 截止。
- [中華資訊與科技教育學會：2027 全國創意與智慧科技競賽](https://www.cacet.org/web/2027creation/)：[資格頁](https://www.cacet.org/web/2027creation/eligibility.html)尚未明列五專如何分組；2027-03-11 17:00 截止，參賽費 NT$800。請先詢問主辦方。
