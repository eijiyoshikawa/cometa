// Chart catalogue: every chart on the site, built at build time from the model export (data/model.json)
// and the research CSVs. Each entry: { title, help (how to read, for a first-time reader), source, config }.
import { model } from "./data.mjs";
import { readCsv, readText } from "./csv.mjs";

const toMan = (v) => Math.round((v ?? 0) / 1000) / 10;
const r1 = (v) => Math.round((v ?? 0) * 10) / 10;
const YEARS5 = model.years.slice(0, 5).map((y) => y.replace(/（.*）/, ""));
const a = model.annual;
const k = model.kpi;
const SRC_MODEL = "財務モデル（標準シナリオ・B案・公庫700万円）";
const byYear = (rows) => YEARS5.map((y, i) => ({ y, ...Object.fromEntries(rows.map(([name, arr, f]) => [name, (f ?? toMan)(arr[i])])) }));
const sens = (label) => model.sensitivity.find((c) => c.label.startsWith(label)) ?? {};

function monthsRange(from, to) {
  return model.months.slice(from, to).map((m, j) => ({ m, i: from + j }));
}

// ---------- model-based charts ----------
const modelCharts = () => ({
  annualRevOp: {
    title: "年ごとの売上と営業利益",
    help: "紺の棒が売上、緑の棒が営業利益（本業のもうけ）。赤は赤字の年です。売上が伸びるにつれて、3年目から利益がプラスに転じます。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", colorBySign: true, data: byYear([["売上高", a.revenue], ["営業利益", a.op_profit]]),
      series: [{ key: "売上高", name: "売上高", color: "navy" }, { key: "営業利益", name: "営業利益", color: "good" }] },
  },
  revMix: {
    title: "売上の内訳（何でお金をいただくか）",
    help: "売上を「入会時の費用」「月会費」「成婚料」に分けたものです。最初は入会時の費用が中心ですが、会員が積み上がると月会費が売上の柱になり、成婚が増えると成婚料も伸びます。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", data: byYear([["入会時の費用", a.rev_join], ["月会費", a.rev_monthly], ["成婚料", a.rev_seikon]]),
      series: [{ key: "入会時の費用", name: "入会時の費用", color: "sky", stack: "r" }, { key: "月会費", name: "月会費", color: "navy", stack: "r" }, { key: "成婚料", name: "成婚料", color: "brand", stack: "r" }] },
  },
  costMix: {
    title: "費用の内訳（何にお金を使うか）",
    help: "1年間の費用を種類ごとに積み上げたものです。2年目からは役員報酬（月35万円）がいちばん大きな費用になります。売上に比例する費用（原価）は小さく、固定費が中心の事業です。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", data: byYear([
      ["売上原価", a.cogs], ["役員報酬・法定福利", a.officer], ["業務委託", a.staff], ["広告費", a.ads],
      ["その他の固定費", a.other_fixed], ["開業準備・償却", a.onetime.map((v, i) => v + a.amort[i])], ["消費税", a.ct]]),
      series: [["売上原価", "sand"], ["役員報酬・法定福利", "navy"], ["業務委託", "teal"], ["広告費", "brand"], ["その他の固定費", "sky"], ["開業準備・償却", "plum"], ["消費税", "gray"]]
        .map(([key, color]) => ({ key, name: key, color, stack: "c" })) },
  },
  profitVsCash: {
    title: "利益とお金の動きの違い",
    help: "緑の棒が営業利益、紺の棒が本業で実際に増えたお金（営業CF）、折れ線が年度末の預金残高です。1年目は利益が赤字でも、融資で預金は増えています。利益とお金は別々に見る必要があります。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", data: byYear([["営業利益", a.op_profit], ["営業CF", a.op_cf], ["期末の預金", a.cash_end]]),
      series: [{ key: "営業利益", name: "営業利益", color: "good" }, { key: "営業CF", name: "営業CF（本業で増えたお金）", color: "navy" }, { key: "期末の預金", name: "期末の預金", type: "line", color: "brand" }] },
  },
  bep: {
    title: "売上と損益分岐点（黒字になるライン）",
    help: "紺の棒が売上、灰色の棒が損益分岐点売上（これだけ売れば赤字にならない額）。紺が灰色を上回る年が黒字です。折れ線（右の目盛り）は損益分岐点比率で、100%を下回れば黒字です。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", rightUnit: "pct", data: byYear([["売上高", a.revenue], ["損益分岐点売上高", k.bep_sales], ["損益分岐点比率", k.bep_ratio, (v) => r1(v * 100)]]),
      series: [{ key: "売上高", name: "売上高", color: "navy" }, { key: "損益分岐点売上高", name: "損益分岐点売上高", color: "sand" }, { key: "損益分岐点比率", name: "損益分岐点比率（右）", type: "line", color: "brand", axis: "r" }],
      refLines: [{ y: 100, axis: "r", label: "100%（これより下で黒字）", color: "bad" }] },
  },
  cfSplit: {
    title: "お金の出入りの3つの区分",
    help: "本業（営業CF）・投資（投資CF）・借入と返済（財務CF）に分けたお金の出入りです。1年目は加盟金の支払い（投資）を借入（財務）でまかない、4年目からは本業で増えたお金で返済しています。折れ線は累計のフリーキャッシュフロー（本業＋投資）で、5年目にプラスになります。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", data: YEARS5.map((y, i) => ({ y, 営業CF: toMan(a.op_cf[i]), 投資CF: toMan(a.invest_cf[i]),
      財務CF: toMan(a.loan_in[i] + a.loan_repay[i] + a.capital_in[i] + a.own_in[i] + a.prop_in[i] + a.topup_in[i]), 累計フリーCF: toMan(a.cum_fcf[i]) })),
      series: [{ key: "営業CF", name: "営業CF", color: "navy" }, { key: "投資CF", name: "投資CF", color: "plum" }, { key: "財務CF", name: "財務CF", color: "sky" }, { key: "累計フリーCF", name: "累計フリーCF", type: "line", color: "brand" }] },
  },
  cashMonthly: {
    title: "毎月末の手元のお金（資金繰り）",
    help: "紺の面が毎月末の預金残高、ピンクの点線が「これを下回らないようにする」最低ライン（固定支出の2ヶ月分）です。2027年4月の融資と、10月までの物件の売却（約500万円）で大きく増え、黒字になると再び増えていきます。点線を下回らないことが大事です。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "m", unit: "man", xInterval: 11, height: 340,
      data: monthsRange(0, 60).map(({ m, i }) => ({ m, 月末の預金: toMan(model.monthly.cash[i]), 最低維持ライン: toMan(model.monthly.cash_floor[i]) })),
      series: [{ key: "月末の預金", name: "月末の預金", type: "area", color: "navy" }, { key: "最低維持ライン", name: "最低維持ライン", type: "line", color: "brand", dash: "6 4" }],
      refLines: [{ x: "2027-04", label: "融資の実行" }, { x: "2027-10", label: "物件の売却", position: "insideTopLeft" }, { x: "2027-11", label: "役員報酬の開始" }, { x: "2029-05", label: "公庫の返済開始" }] },
  },
  fy1Monthly: {
    title: "今期（第6期）の月ごとの計画",
    help: "2026年11月〜2027年10月の1年間です。棒が売上と営業利益、折れ線（右の目盛り）が月末の預金です。2月の本格オープンから売上が立ち始め、4月の融資と10月の物件の売却で預金が増えます。営業利益には物件の家賃は含みません。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "m", unit: "man", rightUnit: "man",
      data: monthsRange(0, 12).map(({ m, i }) => ({ m, 売上: toMan(model.monthly.revenue[i]), 営業利益: toMan(model.monthly.op_profit[i]), 月末の預金: toMan(model.monthly.cash[i]) })),
      series: [{ key: "売上", name: "売上", color: "navy" }, { key: "営業利益", name: "営業利益", color: "good" }, { key: "月末の預金", name: "月末の預金（右）", type: "line", color: "brand", axis: "r" }],
      colorBySign: true, refLines: [{ x: "2027-02", label: "本格オープン" }] },
  },
  newJoinsGates: {
    title: "毎月の新規入会の計画と、判定ゲートの基準",
    help: "棒が毎月の新規入会の計画です。点線は判定ゲートの基準（直近3ヶ月の平均）で、Gate 1（2027年7月末）は月1.5名、Gate 2（2028年1月末）は月2.5名を下回ると黄信号です。計画の棒が点線を上回っていれば順調です。",
    source: `${SRC_MODEL}・経営指針書 第7章`,
    config: { kind: "xy", x: "m", unit: "people", xInterval: 5,
      data: monthsRange(3, 39).map(({ m, i }) => ({ m, 新規入会: r1(model.monthly.new[i]) })),
      series: [{ key: "新規入会", name: "新規入会（計画）", color: "navy" }],
      refLines: [{ y: 1.5, label: "Gate 1 の基準 月1.5名", color: "gold" }, { y: 2.5, label: "Gate 2 の基準 月2.5名", color: "brand" },
        { x: "2027-07", label: "Gate 1" }, { x: "2028-01", label: "Gate 2" }] },
  },
  members: {
    title: "会員数の推移",
    help: "ピンクの面が在籍している会員数、紺の棒（右の目盛り）が毎月の新規入会です。入会しても成婚や途中退会で会員は減るため、在籍数は少しずつ増えて5年目に約50名で落ち着きます。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "m", unit: "people", rightUnit: "people", xInterval: 11,
      data: monthsRange(0, 60).map(({ m, i }) => ({ m, 在籍会員: r1(model.monthly.members[i]), 新規入会: r1(model.monthly.new[i]) })),
      series: [{ key: "在籍会員", name: "在籍会員", type: "area", color: "brand" }, { key: "新規入会", name: "新規入会（右）", color: "navy", axis: "r" }] },
  },
  courseMix: {
    title: "コース別の新規入会（年間）",
    help: "1年間に入会する人数をコース別に積み上げたものです。松は定員12名のため、3年目以降は人数が頭打ちになり、あふれた方は竹で受け入れます。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "people", data: byYear([["松", a.new_matsu, r1], ["竹", a.new_take, r1], ["梅", a.new_ume, r1]]),
      series: [{ key: "松", name: "松", color: "brand", stack: "n" }, { key: "竹", name: "竹", color: "navy", stack: "n" }, { key: "梅", name: "梅", color: "sky", stack: "n" }] },
  },
  util: {
    title: "代表（カウンセラー体制）の稼働率",
    help: "使える時間（月120時間）に対して、面談・お見合い対応・移動にかかる時間の割合です。100%を超えると人手が足りません。110%を超えそうなら業務委託を前倒しする決定です。3年目の落ち込みは業務委託（0.5人）が入るためです。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "m", unit: "pct", xInterval: 11, height: 300,
      data: monthsRange(0, 60).map(({ m, i }) => ({ m, 稼働率: r1(model.monthly.util[i] * 100) })),
      series: [{ key: "稼働率", name: "稼働率", type: "line", color: "navy" }],
      refLines: [{ y: 100, label: "上限100%", color: "bad" }, { y: 110, label: "110%＝業務委託を検討", color: "gold", position: "insideTopRight" }] },
  },
  equity: {
    title: "会社全体の純資産",
    help: `会社の正味の財産（既存の純資産50万円＋Orbitsの利益の累計＋売却までの物件の家賃）です。赤はマイナス（債務超過）。${a.company_equity.slice(0, 5).map((v, i) => (v < 0 ? `${i + 1}` : null)).filter(Boolean).join("・")}年目はマイナスですが、黒字が続く4年目以降はプラスになる見込みです。物件を帳簿価額より高く売れれば、その分だけ改善します。`,
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", colorBySign: true, height: 300, data: byYear([["純資産", a.company_equity]]),
      series: [{ key: "純資産", name: "会社全体の純資産", color: "good" }] },
  },
  margins: {
    title: "利益率の推移",
    help: `売上のうち、どれだけが利益として残るかの割合です。粗利率（原価を引いた後）は80%台と高く、営業利益率は会員が積み上がる4年目に約${Math.round(k.op_margin[3] * 100)}%、5年目に約${Math.round(k.op_margin[4] * 100)}%になります。`,
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "pct", height: 300, data: byYear([["粗利率", k.gross_margin, (v) => r1(v * 100)], ["営業利益率", k.op_margin, (v) => r1(v * 100)]]),
      series: [{ key: "粗利率", name: "粗利率", type: "line", color: "navy" }, { key: "営業利益率", name: "営業利益率", type: "line", color: "good" }] },
  },
  loanBalance: {
    title: "借入の残高と返済の原資",
    help: "紺の棒が年度末の借入残高（公庫＋IBJ加盟金の分割）、緑の棒が返済の原資（純利益＋償却費）です。2029年5月から公庫の元金返済が始まり、残高が減っていきます。4年目からは返済の原資が十分にあります。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", colorBySign: true, data: byYear([["借入残高", a.loan], ["返済の原資", k.repay_source]]),
      series: [{ key: "借入残高", name: "借入残高", color: "navy" }, { key: "返済の原資", name: "返済の原資（純利益＋償却費）", color: "good" }] },
  },
  arDays: {
    title: "売上がお金になるまでの日数",
    help: "売上が実際に入金されるまでの平均日数です。カード払いは翌月入金のため、数日〜20日ほどお金が寝ています。日数が短いほど資金繰りが楽になります。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "days", height: 260, data: byYear([["売上債権回転日数", k.ar_days, r1]]),
      series: [{ key: "売上債権回転日数", name: "売上債権回転日数", color: "sky" }] },
  },
  ltvCac: {
    title: "会員1人の利益（LTV）と獲得費用（CAC）",
    help: "紺の棒が会員1人が在籍中にもたらす利益（LTV）、ピンクの棒が1人を集めるのにかかった費用（CAC）です。折れ線（右の目盛り）はその倍率で、3倍以上なら集客にお金をかけても採算が合う目安です。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", rightUnit: "times", data: byYear([["LTV", k.ltv], ["CAC", k.cac], ["LTV÷CAC", k.ltv_cac, r1]]),
      series: [{ key: "LTV", name: "LTV（1人の利益）", color: "navy" }, { key: "CAC", name: "CAC（1人の獲得費用）", color: "brand" }, { key: "LTV÷CAC", name: "LTV÷CAC（右）", type: "line", color: "good", axis: "r" }],
      refLines: [{ y: 3, axis: "r", label: "目安3倍", color: "gold", position: "insideTopRight" }] },
  },
  cumFcf: {
    title: "累計のフリーキャッシュフロー（投じたお金の回収）",
    help: "本業と投資で増減したお金の累計です。最初は加盟金と赤字でマイナスですが、線が0を上回った時点が「元が取れた」時点です。5年目にプラスになります。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "y", unit: "man", colorBySign: true, height: 300, data: byYear([["累計フリーCF", a.cum_fcf]]),
      series: [{ key: "累計フリーCF", name: "累計フリーCF", color: "good" }] },
  },
  fundingSources: {
    title: "立ち上げ資金の集め方",
    help: "開業から2年目までの資金を、どこから集めるかの内訳です。いちばん大きいのは日本政策金融公庫の融資（700万円）で、次が第5期までダンススタジオに使っていた自社物件の売却代金（約500万円）です。IBJ加盟金は分割払いにしています。",
    source: "財務モデル『前提条件』・代表回答（Q6・Q37）",
    config: { kind: "hbar", x: "label", unit: "man", labelWidth: 210, data: [
      ["日本政策金融公庫の融資（10年・据置2年）", model.prices.funding.loan1_amount],
      ["IBJ加盟金の分割払い（信販）", model.prices.funding.loan2_amount],
      ["所有物件の売却代金（2027年10月までに）", model.prices.funding.prop_sale_amount],
      ["自己資金（他社への貸付金の回収）", model.prices.funding.own_funds],
      ["会社の預金", model.prices.funding.capital_in],
    ].map(([label, v]) => ({ label, 金額: toMan(v) })), series: [{ key: "金額", name: "金額", color: "navy" }] },
  },
  jfcMonthlyAvg: {
    title: "月平均の売上と利益の見通し",
    help: "公庫向け計画書の「事業の見通し」をグラフにしたものです。本格オープン当初（2027年2〜10月）、2年目、3年目、4年目の月平均を並べています。売上が月100万円を超える4年目から、利益が安定してプラスになります。",
    source: SRC_MODEL,
    config: { kind: "xy", x: "p", unit: "man", colorBySign: true, data: [["当初（27/2〜10）", 3, 12], ["2年目", 12, 24], ["3年目", 24, 36], ["4年目", 36, 48]].map(([p, f, t]) => {
      const avg = (arr) => toMan(arr.slice(f, t).reduce((s, v) => s + v, 0) / (t - f));
      return { p, 売上: avg(model.monthly.revenue), 営業利益: avg(model.monthly.op_profit) };
    }), series: [{ key: "売上", name: "売上（月平均）", color: "navy" }, { key: "営業利益", name: "営業利益（月平均）", color: "good" }] },
  },
  sensitivity: {
    title: "前提が外れたら、5年間の利益はどうなるか",
    help: "計画の前提を1つだけ変えたときの「5年間の営業利益の合計」です。ピンクが今の計画、緑はプラス、赤はマイナス。棒の差が大きい前提ほど、結果を大きく左右します。「入会の数」と「価格」がいちばん効きます。",
    source: "財務モデル『感度分析』",
    config: { kind: "hbar", x: "label", unit: "man", colorBySign: true, data: [
      ["シナリオ：楽観", "うまくいった場合"], ["新規入会全体 +30%", "入会 3割増"], ["価格 +20%", "価格 2割上げ"], ["中途退会率 −30%", "途中退会 3割減"],
      ["梅の追加申込 1人月1件", "梅の追加申込 月1件"], ["成婚率 +20%", "成婚 2割増"], ["基準", "標準（今の計画）"], ["成婚率 −20%", "成婚 2割減"],
      ["梅の追加申込なし", "梅の追加申込 0件"], ["中途退会率 +30%", "途中退会 3割増"],
      ["価格 −20%", "価格 2割下げ"], ["自然流入 −30%", "紹介・SNSの入会 3割減"], ["新規入会全体 −30%", "入会 3割減"], ["シナリオ：悲観", "悪いことが重なった場合"],
    ].map(([key, label]) => ({ label, 五年累計: toMan(sens(key).op_sum), highlight: key === "基準" })), series: [{ key: "五年累計", name: "5年間の営業利益の合計", color: "good" }] },
  },
  utilOptions: {
    title: "稼働の対策ごとの稼働率と利益（D1）",
    help: "代表の稼働を抑える方法ごとに、2年目と5年目の稼働率を比べたものです（100%以下が目標）。業務委託の前倒しは稼働を大きく下げますが、利益も減ります。",
    source: "財務モデル『感度分析』",
    config: { kind: "xy", x: "label", unit: "pct", height: 320, data: [
      ["対面エリアを巡回", "参考：移動を半減しない"], ["今の計画（拠点運用）", "基準"], ["＋松の一部オンライン化", "運用：松の対面"], ["＋業務委託の前倒し", "運用：業務委託"],
    ].map(([label, key]) => ({ label, "2年目": r1(sens(key).util2 * 100), "5年目": r1(sens(key).util5 * 100) })),
      series: [{ key: "2年目", name: "2年目の稼働率", color: "navy" }, { key: "5年目", name: "5年目の稼働率", color: "sky" }],
      refLines: [{ y: 100, label: "上限100%", color: "bad" }] },
  },
  financingOptions: {
    title: "借入額ごとの、いちばん少ないときの手元のお金（D5）",
    help: `公庫からいくら借りると、融資後の手元のお金がいちばん少ないときにいくら残るかの比較です（物件の売却代金 約500万円を含む）。700万円（採用）なら約${Math.round(toMan(model.financing.find((f) => f.label.includes("700万"))?.cash_min ?? 0))}万円残ります。`,
    source: "財務モデル『感度分析』（資金調達案の比較）",
    config: { kind: "xy", x: "label", unit: "man", height: 300, data: model.financing.map((f) => ({
      label: f.label.replace("価格B × ", "").replace(/・10年.*$/, "").replace("（基準・代表回答）", ""), 最低の手元資金: toMan(f.cash_min) })),
      series: [{ key: "最低の手元資金", name: "融資後の最低の手元資金", color: "navy" }] },
  },
  priceCases: {
    title: "料金案ごとの5年間の営業利益",
    help: "料金の案ごとに、ほかの前提は同じにして5年間の営業利益の合計を比べたものです。原案（A）と関西の相場に合わせた案（C）は赤字、採用したB案は黒字です。",
    source: "財務モデル『感度分析』",
    config: { kind: "hbar", x: "label", unit: "man", colorBySign: true, height: 220, data: [
      ["A案（代表の原案）", "価格ケースA"], ["B案（採用）", "基準"], ["C案（関西の中央値に合わせた案）", "価格ケースC"],
    ].map(([label, key]) => ({ label, 五年累計: toMan(sens(key).op_sum), highlight: key === "基準" })), labelWidth: 220,
      series: [{ key: "五年累計", name: "5年間の営業利益の合計", color: "good" }] },
  },
  priceCompare12m: {
    title: "1年在籍して成婚した場合の総額（原案と現在）",
    help: "お客様が1年間活動して成婚した場合に払う総額（入会時の費用＋月会費12ヶ月＋成婚料）を、原案と現在の計画で比べたものです。点線は関西のIBJ加盟店の中央値（約43万円）です。",
    source: "財務モデル『前提条件』・調査02（関西53社）",
    config: { kind: "xy", x: "c", unit: "man", height: 300, data: [["松", "matsu"], ["竹", "take"], ["梅", "ume"]].map(([c, key]) => {
      const t = (p) => toMan(p[`join_${key}`] + p[`monthly_${key}`] * 12 + p[`seikon_${key}`]);
      return { c, 原案: t(model.prices.draft), 現在の計画: t(model.prices.adopted) };
    }), series: [{ key: "原案", name: "原案", color: "sand" }, { key: "現在の計画", name: "現在の計画（B案）", color: "brand" }],
      refLines: [{ y: 43.3, label: "関西の中央値 約43万円", color: "navy" }] },
  },
  planTotals: {
    title: "各コースの1年間の総額と、その内訳",
    help: "1年間活動して成婚した場合にお客様が払う総額を、入会時の費用・月会費12ヶ月分・成婚料に分けたものです。点線は関西のIBJ加盟店の中央値（約43万円）。竹は相場の近く、松は外見のフルサポート込みの上の価格帯、梅は相場より安い位置にあります。",
    source: "財務モデル『前提条件』（B案・税込）・調査02（関西53社）",
    config: { kind: "xy", x: "c", unit: "man", height: 320, data: [["松", "matsu"], ["竹", "take"], ["梅", "ume"]].map(([c, key]) => {
      const p = model.prices.adopted;
      return { c, 入会時の費用: toMan(p[`join_${key}`]), 月会費12ヶ月: toMan(p[`monthly_${key}`] * 12), 成婚料: toMan(p[`seikon_${key}`]) };
    }), series: [{ key: "入会時の費用", name: "入会時の費用", color: "sky", stack: "t" }, { key: "月会費12ヶ月", name: "月会費12ヶ月分", color: "navy", stack: "t" }, { key: "成婚料", name: "成婚料", color: "brand", stack: "t" }],
      refLines: [{ y: 43.3, label: "関西の中央値 約43万円", color: "gold" }] },
  },
  priceComponents: {
    title: "総額の中身（何にいくら払うか）",
    help: "1年間の総額を「入会時の費用」「月会費12ヶ月分」「成婚料」に分けたものです。原案は入会時の費用が大きく、現在の計画は月会費と成婚料の割合が増えています（関西の相場に近い形）。",
    source: "財務モデル『前提条件』",
    config: { kind: "xy", x: "c", unit: "man", height: 320, data: [["松", "matsu"], ["竹", "take"], ["梅", "ume"]].flatMap(([c, key]) =>
      [["原案", model.prices.draft], ["現在", model.prices.adopted]].map(([w, p]) => ({ c: `${c}（${w}）`,
        入会時の費用: toMan(p[`join_${key}`]), 月会費12ヶ月: toMan(p[`monthly_${key}`] * 12), 成婚料: toMan(p[`seikon_${key}`]) }))),
      series: [{ key: "入会時の費用", name: "入会時の費用", color: "sky", stack: "p" }, { key: "月会費12ヶ月", name: "月会費12ヶ月分", color: "navy", stack: "p" }, { key: "成婚料", name: "成婚料", color: "brand", stack: "p" }] },
  },
  reviewHistory: {
    title: "見直しのたびに変わった5年間の営業利益",
    help: "計画を見直すたびに、5年間の営業利益の見込みがどう変わったかの記録です。成婚率を関西の実績に合わせて厳しめに直したことで一度下がり、代表の決定（簡易課税・拠点運用）で上がりました。梅の月会費を下げて一度下がり、月10件を超える申込を1件5,500円にしたことで現在の値になっています（追加申込は1人月0.5件と仮置き）。",
    source: "レビュー記録（第10章）・財務モデル",
    config: { kind: "xy", x: "s", unit: "man", height: 280, data: [
      ["原案の料金", toMan(sens("価格ケースA").op_sum)], ["レビュー時点", 456], ["成婚率を関西の実績で較正", 367], ["簡易課税・拠点運用（第4回）", 435], ["梅の月会費を4,950円に", 299], ["梅の追加申込料を追加（現在）", toMan(model.annual.op_profit.slice(0, 5).reduce((s, v) => s + v, 0))],
    ].map(([s, v]) => ({ s, 五年累計: v })), colorBySign: true, series: [{ key: "五年累計", name: "5年間の営業利益の合計", color: "good" }] },
  },
});

// ---------- research-based charts ----------
function researchCharts() {
  const macro = readCsv("research/data/01_market_macro.csv");
  const num = (s) => Number(String(s).replace(/,/g, ""));
  const marriages = macro.filter((r) => r.category === "a_全国_婚姻" && r.metric === "婚姻件数（確定数）")
    .filter((r) => Number.isFinite(num(r.value)) && r.value !== "")
    .map((r) => ({ y: r.data_year, 婚姻件数: Math.round(num(r.value) / 1000) / 10 })).sort((x, y) => x.y.localeCompare(y.y));
  const ages = ["25-29", "30-34", "35-39", "40-44", "45-49"];
  const prefs = ["大阪府", "京都府", "兵庫県"];
  const kansai = ages.map((ag) => ({ ag: `${ag}歳`, ...Object.fromEntries(prefs.map((p) => {
    const r = macro.find((x) => x.category === "b_関西_未婚者" && x.metric === "未婚者数（不詳按分推計）" && x.region === p && x.segment === `女性 ${ag}`);
    return [p, r ? Math.round(num(r.value) / 100) / 100 : 0];
  })) }));
  const som = ["低位", "中位", "高位"].map((s) => ({ s: `市場推計（${s}）`, 会員: num(macro.find((r) => r.category === "TAM_SAM_SOM" && r.metric === "SOM 定常在籍会員" && r.segment === s)?.value ?? 0) }));
  som.splice(2, 0, { s: "Orbits の計画（5年目）", 会員: Math.round(model.annual.members[4]), highlight: true });

  const insights = readCsv("research/data/05_customer_insights.csv");
  const seikonAge = insights.filter((r) => r.theme === "2_segment" && /^女性.*\(IBJ 2024\)$/.test(r.segment) && r.unit === "%")
    .map((r) => ({ ag: r.segment.replace(/\(IBJ 2024\)/, "").replace("女性", ""), 成婚率: num(r.metric_value) }));
  const imagecon = insights.filter((r) => r.theme === "4_imagecon" && r.unit === "円" && !Number.isNaN(num(r.metric_value)))
    .map((r) => ({ label: `${r.segment}`, 価格: num(r.metric_value) / 10000 }));
  imagecon.push({ label: "Orbits 松の初期プロデュース（診断＋撮影＋買物同行）", 価格: model.prices.adopted.join_matsu / 10000 - 3.3, highlight: true });
  imagecon.sort((x, y) => x.価格 - y.価格);
  const CRITERIA = [[/信頼度・安心度/, "女性（20〜40代）が最重視：信頼・安心"], [/規模・実績・成婚率/, "女性（20〜40代）が最重視：規模・実績・成婚率"],
    [/セキュリティを最重視/, "30代女性が最重視：セキュリティ"], [/安心度を最重視/, "40代女性が最重視：安心度"], [/サポート内容/, "男女の重視点：サポート内容"]];
  const criteria = insights.filter((r) => r.theme === "1_insight_criteria" && r.unit === "%" && !Number.isNaN(num(r.metric_value)))
    .map((r) => ({ label: CRITERIA.find(([re]) => re.test(r.finding))?.[1] ?? r.finding.slice(0, 20), 割合: num(r.metric_value) }))
    .sort((x, y) => y.割合 - x.割合);

  const comp = readCsv("research/data/02_competitor_pricing.csv").filter((r) => r.tax_included === "税込"
    && !/全国|東京|愛知|東海|福岡|名古屋/.test(r.area) && !Number.isNaN(num(r.total_12m_with_seikon)) && num(r.total_12m_with_seikon) > 0);
  const pts = comp.filter((r) => r.initial_fee_total !== "" && !Number.isNaN(num(r.initial_fee_total)))
    .map((r) => ({ x: num(r.initial_fee_total) / 10000, y: num(r.total_12m_with_seikon) / 10000, label: `${r.name} ${r.plan_name}` }));
  const orbits = (p, tag) => [["松", "matsu"], ["竹", "take"], ["梅", "ume"]].map(([c, key]) => ({
    x: p[`join_${key}`] / 10000, y: (p[`join_${key}`] + p[`monthly_${key}`] * 12 + p[`seikon_${key}`]) / 10000, label: `Orbits ${c}（${tag}）` }));

  const legal = readCsv("research/data/03_legal_checklist.csv");
  const areas = [...new Set(legal.map((r) => r.area))];
  const legalData = areas.map((ar) => ({ ar, ...Object.fromEntries(["高", "中", "低"].map((p) => [p, legal.filter((r) => r.area === ar && r.priority === p).length])) }))
    .sort((x, y) => (y.高 + y.中 + y.低) - (x.高 + x.中 + x.低));

  const cost = readCsv("research/data/04_cost_benchmarks.csv");
  const fee = (item) => num(cost.find((r) => r.item.startsWith(item))?.mid ?? 0) / 10000;
  const ibjFee = [["個人契約（参考）", "IBJ加盟金（個人契約プラン）"], ["小規模法人（2022〜24年）", "IBJ加盟金 過去値"], ["小規模法人（現在・Cometa）", "IBJ加盟金（小規模法人"], ["法人契約", "IBJ加盟金（法人契約プラン）"]]
    .map(([label, item]) => ({ label, 加盟金: fee(item), highlight: label.includes("Cometa") }));

  const ver = readText("research/verification_2026-11-26.md").split("\n").filter((l) => /^\|/.test(l) && !/^\|\s*-/.test(l));
  const verCount = { 一致: 0, 修正した: 0, 新規に確認: 0, 未確認: 0 };
  for (const l of ver) {
    const cells = l.split("|").map((s) => s.trim());
    const j = cells[4] ?? "";
    if (/^一致/.test(j)) verCount.一致 += 1;
    else if (/不一致|誤り/.test(j)) verCount.修正した += 1;
    else if (/^新規/.test(j)) verCount.新規に確認 += 1;
    else if (/未確認/.test(j)) verCount.未確認 += 1;
  }

  return {
    marriages: {
      title: "全国の婚姻件数の推移", source: "厚生労働省 人口動態統計（確定数）／調査01",
      help: "1年間に結婚したカップルの数（万組）です。年々減っていて、結婚する人そのものは少なくなっています。一方で、結婚相談所（IBJ）の成婚数は増えており、「出会いを探す手段」として相談所を選ぶ人が増えています。",
      config: { kind: "xy", x: "y", unit: "plain", height: 300, data: marriages, series: [{ key: "婚姻件数", name: "婚姻件数（万組）", type: "line", color: "navy" }] },
    },
    kansaiAge: {
      title: "関西3府県の未婚女性の数（年齢別）", source: "総務省 国勢調査2020（不詳按分推計）／調査01",
      help: "25〜49歳の未婚女性の数（万人）を、年齢と府県別に積み上げたものです。3府県で約79万人います。Orbits の中心のお客様（33〜42歳）にあたる30代にも、多くの方がいます。",
      config: { kind: "xy", x: "ag", unit: "plain", data: kansai, series: prefs.map((p, i) => ({ key: p, name: `${p}（万人）`, color: ["navy", "brand", "sky"][i], stack: "k" })) },
    },
    ibjSeikonAge: {
      title: "IBJ 女性会員の年齢別の成婚率", source: "IBJ 成婚白書2024（一次資料で照合済み）／調査05",
      help: "IBJで活動を終えた女性のうち、成婚して退会した人の割合です。年齢が上がるほど成婚率は下がります。入会時に年齢ごとの見通しを正直に伝える方針の根拠です。",
      config: { kind: "xy", x: "ag", unit: "pct", height: 300, data: seikonAge, series: [{ key: "成婚率", name: "成婚率", color: "brand" }] },
    },
    somVsPlan: {
      title: "市場から見込める会員数と、計画の会員数", source: "調査01（TAM・SAM・SOM推計）・財務モデル",
      help: "関西の市場の大きさから推計した「Orbits が獲得できそうな在籍会員数」（低位・中位・高位）と、計画の5年目の在籍会員数を比べたものです。計画は市場推計の低位と中位の間にあり、無理のない水準です。",
      config: { kind: "hbar", x: "s", unit: "people", height: 230, data: som, labelWidth: 190, series: [{ key: "会員", name: "在籍会員数", color: "navy" }] },
    },
    competitorScatter: {
      title: "関西の結婚相談所の料金（初期費用と1年の総額）", source: "調査02（関西のIBJ加盟店などの公開料金・税込）",
      help: "点1つが1つの料金プランです。横が入会時の費用、縦が1年在籍して成婚した場合の総額です。ピンクが Orbits（現在の計画）、黄色が原案。松は外見のフルサポート込みで、競合の少ない上の価格帯にいます。",
      config: { kind: "scatter", xLabel: "入会時の費用（万円）", yLabel: "1年の総額（万円）", unit: "plain", xUnit: "plain", height: 380,
        groups: [{ name: "関西の相談所", points: pts, color: "#9aa3c7" }, { name: "Orbits（原案）", points: orbits(model.prices.draft, "原案"), color: "gold", shape: "diamond" },
          { name: "Orbits（現在の計画）", points: orbits(model.prices.adopted, "現在"), color: "brand", shape: "star" }],
        refLines: [{ y: 43.3, label: "関西の中央値 約43万円", color: "navy" }] },
    },
    legalCounts: {
      title: "守るべきルールの数（分野・優先度別）", source: "調査03（法務チェックリスト）",
      help: "開業前に確認した法律・規約のチェック項目を、分野と優先度で数えたものです。特定商取引法（契約書面・クーリング・オフ・中途解約）の項目がいちばん多く、優先度も高くなっています。",
      config: { kind: "xy", x: "ar", unit: "count", data: legalData,
        series: [{ key: "高", name: "優先度 高", color: "brand", stack: "l" }, { key: "中", name: "優先度 中", color: "gold", stack: "l" }, { key: "低", name: "優先度 低", color: "sand", stack: "l" }] },
    },
    ibjFee: {
      title: "IBJ加盟金の比較（税抜）", source: "IBJ 開業ページ・出展資料／調査04",
      help: "IBJに加盟するときの加盟金（万円・税抜）です。Cometa が契約した小規模法人の区分は、2022〜24年の190万円から250万円に上がっています（税込275万円）。",
      config: { kind: "hbar", x: "label", unit: "man", height: 230, labelWidth: 200, data: ibjFee, series: [{ key: "加盟金", name: "加盟金", color: "navy" }] },
    },
    imageconPrices: {
      title: "イメージコンサルティングの市場価格", source: "調査05（各サロンの公開価格）",
      help: "顔タイプ・骨格診断などの単体サービスの価格（万円）です。Orbits の松の初期プロデュース（13.2万円）は、診断・撮影・買物同行2時間・カメラマン選択をまとめた内容で、単体で買うより割安感を出せる設計です。",
      config: { kind: "hbar", x: "label", unit: "man", labelWidth: 260, data: imagecon, series: [{ key: "価格", name: "価格", color: "sky" }] },
    },
    criteria: {
      title: "女性が相談所選びで重視すること", source: "調査05（各種アンケート）",
      help: "相談所を選ぶときに「最も重視すること」の割合です。信頼・安心やセキュリティを重視する人が多く、成婚率を最重視する人はわずか3%です。人柄と安心感で選ばれる、というOrbitsの戦略の根拠です。",
      config: { kind: "hbar", x: "label", unit: "pct", labelWidth: 280, data: criteria, series: [{ key: "割合", name: "割合", color: "brand" }] },
    },
    verificationCounts: {
      title: "数値の照合結果", source: "一次資料での数値照合（2026-11-26）",
      help: "調査で使った数字を、国やIBJの公式資料で確かめ直した結果の件数です。食い違っていた数字は、計画に反映して直してあります。",
      config: { kind: "hbar", x: "label", unit: "count", height: 220, labelWidth: 140,
        data: Object.entries(verCount).map(([label, v]) => ({ label, 件数: v, color: label === "一致" ? "good" : label === "修正した" ? "brand" : label === "未確認" ? "gray" : "sky" })),
        series: [{ key: "件数", name: "件数", color: "navy" }] },
    },
  };
}

let cache;
export function charts() {
  cache ??= { ...modelCharts(), ...researchCharts() };
  return cache;
}

export const chart = (id) => {
  const c = charts()[id];
  if (!c) throw new Error(`unknown chart: ${id}`);
  return c;
};
