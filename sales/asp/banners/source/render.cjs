// banners.html の各バナー（.b）を、そのままの大きさ（../png/）と2倍（../png@2x/）で書き出す。一覧（../一覧.png）も作る。
// 実行: node render.cjs（このフォルダで）
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
(async () => {
  const browser = await chromium.launch();
  for (const [scale, dir] of [[1, "png"], [2, "png@2x"]]) {
    const out = path.join(__dirname, "..", dir);
    fs.mkdirSync(out, { recursive: true });
    const page = await browser.newPage({ viewport: { width: 1400, height: 1800 }, deviceScaleFactor: scale });
    await page.goto("file://" + path.join(__dirname, "banners.html"));
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(800);
    for (const el of await page.locator(".b").all()) {
      const id = (await el.getAttribute("id")).slice(1); // A_300x250 など
      await el.screenshot({ path: path.join(out, `orbits_${id}.png`) });
    }
    if (scale === 1) await page.screenshot({ path: path.join(__dirname, "..", "一覧.png"), fullPage: true });
    await page.close();
  }
  await browser.close();
})();
