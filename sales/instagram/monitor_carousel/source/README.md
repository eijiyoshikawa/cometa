# Instagram カルーセル（松コースのモニター会員・6枚）

- `carousel.html` … デザインの元。1080×1350（縦長 4:5）を6枚。見本は社内システムの初回面談の資料「モニター会員」のページ（2026-12-21・代表の依頼）。
- **金額は載せない**（代表の指示）。残りの枠の数も画像に入れない（古くなるため。「10名さま」は募集の総数）。
- 事実は orbits の `apps/system/src/content/orbits-facts.ts`（MONITOR・松の内容）と `first-meeting-deck.ts`（MONITOR_NOTES）から。
- 文言は agents の Legal と Devil's Advocate が独立して読み、指摘を反映済み（2026-12-21）。
- 写真：代表の写真（`representative-hero` / `representative-4`）と、松コースのイメージ写真（生成。「写真はイメージです」を入れてある）。
- 6枚目で、公式LINE に「モニター」と送るよう案内する（LINE のキーワード応答の言葉。orbits の `apps/system/docs/line-kit/data.mjs` の MONITOR_SHORT_WORD と同じにする）。
- 書き出し：Chromium（Playwright）で各 `.slide` を撮って `../Orbitsモニター_01〜06.png`。
- モニターの条件・締切・松の内容が変わったら、ここも直す。締切を過ぎたら、投稿のキャプションに「募集は終了しました」と書き足すか、アーカイブする。
