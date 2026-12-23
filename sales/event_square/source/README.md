# Orbits 紹介のスクエア画像（イベントのスライド用・2案）

- `square.html` … デザインの元。1080×1080 を、2倍の 2160×2160 で書き出す（`../Orbits紹介_スクエア_A.png`・`_B.png`）。2026-12-23・代表の依頼。
- A：左に文字、右に代表の写真（初回面談の資料と同じ組み方）。B：上に代表の写真、下に白いカード。
- 文言は公式サイト（orbits の `src/content/site.ts` の tagline）と `apps/system/src/content/orbits-facts.ts` の BRAND から。金額は入れていない。
- 書き出し：Chromium（Playwright）で各 `.sq` を deviceScaleFactor 2 で撮る。
