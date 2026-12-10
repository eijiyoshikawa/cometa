"""Generate analysis/financial_analysis.md from the recalculated workbook and sensitivity results.

Usage: python3 report.py   (run after build_model.py + sensitivity.py so the workbook has cached values)
"""
import json
import tempfile
from datetime import date
from pathlib import Path

from openpyxl import load_workbook

import assumptions as A
import build_model
from annual import KPI, UNIT
from inputs import ANNUAL
from monthly import CF, MEMBERS, PL
from unit import BEP

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "finance" / "orbits_financial_model.xlsx"
OUT = ROOT / "analysis" / "financial_analysis.md"
CACHE = Path(__file__).resolve().parent / "sensitivity_results.json"
YEARS = ["1年目", "2年目", "3年目", "4年目", "5年目"]


def param(key):
    for p in A.PARAMS:
        if isinstance(p, dict) and p["key"] == key:
            return p.get("value", (p.get("values") or [None])[min(1, len(p.get("values", [0])) - 1)])
    raise KeyError(key)


def price_value(key):
    case = param("price_case")
    for p in A.PARAMS:
        if isinstance(p, dict) and p["key"] == key:
            return p["values"][case - 1]
    raise KeyError(key)


def man(v, sign=False, digits=0):
    """Yen -> 万円 string."""
    x = (v or 0) / 10000
    if abs(x) < 0.5 * 10 ** -digits:
        x = 0.0  # avoid "−0" from floating-point residue
    s = f"{x:+,.{digits}f}" if sign else f"{x:,.{digits}f}"
    return s.replace("+", "+").replace("-", "−")


def pct(v, digits=1):
    return f"{(v or 0) * 100:.{digits}f}%".replace("-", "−")


class Book:
    def __init__(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, self.reg = build_model.build(Path(tmp) / "r.xlsx", return_registry=True)
        self.wb = load_workbook(MODEL, data_only=True)

    def fy(self, sheet, key, n=6):
        r = self.reg.row(sheet, key)
        return [self.wb[sheet].cell(row=r, column=3 + i).value or 0 for i in range(n)]

    def scalar(self, sheet, key, col=3):
        return self.wb[sheet].cell(row=self.reg.row(sheet, key), column=col).value or 0

    def monthly(self, sheet, key):
        r = self.reg.row(sheet, key)
        return [self.wb[sheet].cell(row=r, column=3 + i).value or 0 for i in range(72)]

    def unit(self, key):
        r = self.reg.row(UNIT, key)
        return [self.wb[UNIT].cell(row=r, column=c).value or 0 for c in (3, 4, 5, 6)]


def row(label, values, fmt=man, **kw):
    return f"| {label} | " + " | ".join(fmt(v, **kw) for v in values) + " |"


def header(cols):
    return "| 項目 | " + " | ".join(cols) + " |\n|------|" + "|".join("-----:" for _ in cols) + "|"


def first_positive(values):
    for i, v in enumerate(values):
        if v > 0:
            return i
    return None


def _cash_phrase(v):
    if v["topup"] > 0:
        return f"資金が不足する（追加調達 約{man(v['topup'])}万円）"
    return f"2〜6年目の最低現預金は約{man(v['cash_min'])}万円で資金は尽きない"


def build_sections(b, sens):
    an = lambda k: b.fy(ANNUAL, k)[:5]  # noqa: E731
    kp = lambda k: b.fy(KPI, k)[:5]  # noqa: E731
    op, rev = an("op_profit"), an("revenue")
    fcf, cash = an("fcf"), an("cash_end")
    comp = an("company_equity")
    bep_ratio = kp("bep_ratio")
    util = b.fy(ANNUAL, "util_peak")[:5]
    first_profit = first_positive(op)
    cash_min_after1 = min(b.fy(ANNUAL, "cash_min")[1:5])
    topup = b.fy(ANNUAL, "bs_topup")[4]
    loan = param("loan1_amount")
    neg_comp = [YEARS[i] for i, v in enumerate(comp) if v < 0]
    last_neg = max((i for i, v in enumerate(comp) if v < 0), default=None)
    recover = YEARS[last_neg + 1] if last_neg is not None and last_neg + 1 < 5 else None
    base = dict(sens["results"][0][1])
    s = {}
    s["head"] = f"""# 財務分析10 — 女性限定 婚活サロン Orbits（自動生成・{date.today():%Y-%m-%d}）

> このファイルは `finance/model/report.py` が財務モデルから自動生成しています。直接編集せず、前提（`finance/model/assumptions.py`）を変えてから
> `python3 build_model.py && python3 sensitivity.py && python3 report.py` を実行してください。

| 項目 | 内容 |
|------|------|
| 作成 | Finance（統括）／Data Analyst（数値の妥当性）／Devil's Advocate（ストレス耐性）— `/financial-analysis` スキル |
| モデル | `finance/orbits_financial_model.xlsx`（数式で再計算） |
| 基準ケース | 価格ケース{'ABC'[param('price_case') - 1]}（B案＝登録料＋明細化した初期パッケージ・成婚料一律{man(price_value('seikon_take'))}万円・税込）× 標準シナリオ。**2026-12-16 リリース**（HP・SNS・事前相談）→ **2027-02-01 本格オープン**。役員報酬は **2027-11 から**。公庫 **{man(loan)}万円**・年{pct(param('loan1_rate'))}・{param('loan1_term') // 12}年・据置{param('loan1_grace') // 12}年（{param('loan1_date'):%Y-%m}実行と仮定）。IBJ加盟金は分割払い（{param('loan2_term')}回・年{pct(param('loan2_rate'), 0)}【仮】）。自己資金{man(param('own_funds'))}万円（{param('own_funds_date'):%Y-%m}）。消費税は課税事業者（1年目は本則課税、2年目から簡易課税・第5種）。松の定員{param('matsu_cap')}名 |
| 期の表記 | 1年目＝第6期（2026/11〜2027/10）… 5年目＝第10期（2030/11〜2031/10） |
| 単位 | 税込経理（売上・費用は消費税込み）。表の金額は万円 |
"""
    fp = YEARS[first_profit] if first_profit is not None else "5年以内に黒字化しない"
    s["summary"] = f"""## 結論（先に）
1. **5年間の営業利益の累計は約{man(sum(op), sign=True)}万円**（{'／'.join(f'{y} {man(v, sign=True)}万' for y, v in zip(YEARS, op))}）。営業黒字は**{fp}**から。投資回収は{('本格オープンから約' + format(max(0, b.scalar(KPI, 'payback') - 0.25), '.1f') + '年') if b.scalar(KPI, 'payback') > 0 else '計画の期間内（6年）では回収しない'}（NPV 5年 {man(b.scalar(KPI, 'npv5'), sign=True)}万円、IRR {pct(b.scalar(KPI, 'irr5'), 0)}）。
2. **最初の山場は役員報酬が始まる2年目**。損益分岐点比率は2年目{pct(bep_ratio[1], 0)}・3年目{pct(bep_ratio[2], 0)}・4年目{pct(bep_ratio[3], 0)}。
3. **資金**：借入{man(loan)}万円で、2年目以降の現預金の最低は約{man(cash_min_after1)}万円。{'追加調達は不要' if topup <= 0 else f'追加調達が約{man(topup)}万円必要'}。
4. **会社全体の純資産**（既存の純資産{man(param('existing_net_assets'))}万円【仮】＋Orbitsの累計損益＋売却までの物件の家賃・維持費）は{('、'.join(neg_comp) + 'がマイナス（債務超過）') if neg_comp else '期間中プラス'}。{(f'{recover}に解消する見込み。融資審査では立上り期と役員報酬開始（2年目）による一時的な債務超過として説明が必要' if recover else '5年以内に解消しない') if neg_comp else ''}。
5. **最大のリスクは新規入会数**。新規入会全体が3割下振れすると5年累計{man(dict(sens['results'])['新規入会全体 −30%（自然流入−30%・広告効率−30%）']['op_sum'], sign=True)}万円・{_cash_phrase(dict(sens['results'])['新規入会全体 −30%（自然流入−30%・広告効率−30%）'])}。次に中途退会率と価格。金利・コストのストレスより需要の影響がはるかに大きい。
6. **代表の稼働**：松の定員{param('matsu_cap')}名を入れても、稼働率は2年目{pct(util[1], 0)}・5年目{pct(util[4], 0)}で100%を超える（曜日ごとの拠点運用で移動を半減した後の値）。Gate 1（2027-07末）で110%超が見込まれたら業務委託を前倒しする（代表決定。効果は第10章「代表の稼働の対策比較」）。
"""
    cfs = {k: an(k) for k in ("cf_op", "cf_inv", "cf_loan_in", "cf_repay", "cf_capital", "cf_own", "cf_prop", "cf_topup")}
    fin = [cfs["cf_loan_in"][i] + cfs["cf_repay"][i] + cfs["cf_capital"][i] + cfs["cf_own"][i] + cfs["cf_prop"][i] + cfs["cf_topup"][i]
           for i in range(5)]
    cum = an("cum_fcf")
    s["s1"] = f"""---

# 1. キャッシュフロー計算書（3区分・資金繰り確認）
［モデル: 年次計画「キャッシュフロー」］（万円）

{header(YEARS)}
{row('営業CF', cfs['cf_op'], sign=True)}
{row('投資CF（IBJ加盟金）', cfs['cf_inv'], sign=True)}
{row('財務CF（借入・返済・自己資金など）', fin, sign=True)}
{row('**フリーCF（営業＋投資）**', fcf, sign=True)}
{row('累計フリーCF', cum, sign=True)}
{row('期末現預金', cash)}

- **営業キャッシュフロー（Operating CF）**: 本業の取引で生み出した現金（利益＋減価償却費－売掛金増・在庫増など）
  - 実績・見込み：{', '.join(f'{y} {man(v, sign=True)}万' for y, v in zip(YEARS, cfs['cf_op']))}。売掛金（カード決済の翌月入金分）の増加で毎年10万円前後の資金が拘束される
- **投資キャッシュフロー（Investing CF）**: 設備投資、有価証券や事業・不動産の取得・売却による現金の増減
  - 実績・見込み：IBJ加盟金275万円（2026-11契約・繰延資産5年償却）のみ。信販の分割払いと頭金で賄うため、同額が財務CFに入る
- **財務キャッシュフロー（Financing CF）**: 借入金の調達・返済、増資、配当による現金の増減
  - 実績・見込み：1年目に公庫{man(loan)}万円・IBJ分割264万円・自己資金{man(param('own_funds'))}万円・既存預金{man(b.fy(ANNUAL, 'cf_capital')[0])}万円・所有物件の売却代金{man(param('prop_sale_amount'))}万円（{param('prop_sale_date'):%Y-%m}、第5期までダンススタジオに使っていた自社物件）。返済はIBJ分割（{param('loan2_term')}回）と公庫（据置{param('loan1_grace')}ヶ月後から）
- **フリーキャッシュフロー（FCF = 営業CF ＋ 投資CF）**: 事業が生み出し、借入返済や内部留保・再投資に自由に使える現金
  - 数値・評価：累計FCFは{next((YEARS[i] for i, v in enumerate(cum) if v >= 0), '5年以内に')}{'にプラス転換' if any(v >= 0 for v in cum) else 'プラスに届かない'}。4年目以降は年間の元金返済をFCFで賄える
"""
    cash_m, burn = b.monthly(CF, "cash_end"), b.monthly(CF, "burn")
    runway = b.monthly(CF, "runway")
    s["s2"] = f"""
# 2. 資金繰り表・ランウェイ分析（生存期間と資金ショート対策）
［モデル: 月次CF「資金繰り表（直接法）」「バーンレート・ランウェイ・最低維持ライン」］

| 時期 | 月末残高（万円） | バーンレート（万円/月） | ランウェイ（ヶ月） |
|------|-------------:|------------------:|-------------:|
""" + "\n".join(f"| {label} | {man(cash_m[i], digits=1)} | {man(burn[i], digits=1)} | {'—' if runway[i] == 0 else f'{runway[i]:.1f}'} |"
               for label, i in (("2026-12（リリース）", 1), ("2027-01（自己資金入金）", 2), ("2027-02（本格オープン）", 3),
                                ("2027-03", 4), (f"{param('loan1_date'):%Y-%m}（融資着金）", 5), ("2027-11（役員報酬開始）", 12),
                                ("2028-10（2年目末）", 23), ("2029-05（公庫返済開始）", 30), ("2031-10（5年目末）", 59))) + f"""

- **前月繰越現預金残高**: 2026-11-01 時点は0円（前提P6）。会社の預金{man(b.fy(ANNUAL, 'cf_capital')[0])}万円を頭金・立替に充当
- **月次入金予定（売上入金・融資着金・助成金入金など）**: 売上回収は本格オープン月から立ち上がり、5年目に月約{man(rev[4] / 12)}万円。融資は公庫{man(loan)}万円（{param('loan1_date'):%Y-%m}）。補助金は基本計画に含めない（持続化補助金は第22回以降で調整）
- **月次出金予定（仕入・外注費・人件費・家賃・借入返済・税金など）**: 1年目は月20〜30万円（IBJ分割・月会費・広告・ツール等）。2年目から役員報酬35万円が加わる
- **月次収支（入金 － 出金）**: 2年目まではおおむねマイナス、3年目からプラス
- **月末現預金残高**: 2年目以降の最低 約{man(cash_min_after1)}万円
- **バーンレート（月次純資金減少額）**: 上表。本格オープン直後と、役員報酬が始まる2年目初めが高い
- **ランウェイ（現預金残高 ÷ 月次バーンレート）**: 融資着金前の2027-02〜03が最も薄い。着金後は長期にわたり資金ショートの懸念なし
- **最低維持したい現預金ライン（例：固定費・返済の〇ヶ月分）**: 固定支出（固定費＋元利返済）の{param('min_cash_months'):.0f}ヶ月分。モデルの『警告』行で月次に確認
"""
    vc, fc = an("cogs"), kp("fixed")
    s["s3"] = f"""
# 3. 損益分岐点分析（BEP：黒字化ラインの把握）
［モデル: 経営指標「② 損益分岐点」／損益分岐シート］（万円）

{header(YEARS)}
{row('売上高（S）', rev)}
{row('変動費（VC）', vc)}
{row('変動費率', kp('vr'), fmt=pct)}
{row('限界利益率', kp('cm_rate'), fmt=pct)}
{row('固定費（販管費＋支払利息）', fc)}
{row('損益分岐点売上高', kp('bep'))}
{row(f'目標利益{man(param("target_profit"))}万円に必要な売上高', kp('target_sales'))}
{row('損益分岐点比率', bep_ratio, fmt=pct)}

- **売上高（S）**: 上表（1年目は本格オープンの2月から9ヶ月分）
- **変動費（VC）**: IBJ会員費（登録2,200円・活動費825円/月）、松の撮影原価、会場費・交通費（大阪の対面）、決済手数料
  - 変動費率（VC ÷ S）：約{pct(min(kp('vr')[1:]), 0)}〜{pct(max(kp('vr')), 0)}
- **限界利益（CM = S － VC）**: 売上の約85%が固定費の回収原資
  - 限界利益率（CM ÷ S）：約{pct(min(kp('cm_rate')), 0)}〜{pct(max(kp('cm_rate')), 0)}
- **固定費（FC）**: 2年目から役員報酬・法定福利420万円/年、3年目から業務委託カウンセラー180万円/年
- **損益分岐点売上高（FC ÷ 限界利益率）**: 上表
- **目標利益達成に必要な売上高（（FC ＋ 目標利益）÷ 限界利益率）**: 目標営業利益{man(param('target_profit'))}万円（代表回答）
- **損益分岐点比率（損益分岐点売上高 ÷ 実際売上高）**: 4年目{pct(bep_ratio[3], 0)}・5年目{pct(bep_ratio[4], 0)}
- **会員数に置き換えると**［損益分岐シート］: 損益分岐に必要な新規入会は月{min(b.fy(BEP, 'need_new')[1:5]):.1f}〜{max(b.fy(BEP, 'need_new')[1:5]):.1f}名、計画は月{b.fy(BEP, 'plan_new')[1]:.1f}〜{max(b.fy(BEP, 'plan_new')[:5]):.1f}名
"""
    s["s4"] = f"""
# 4. 収益性指標（PL・試算表から見る儲ける力）
［モデル: 経営指標「① 収益性」］

{header(YEARS)}
{row('売上総利益率', kp('gm'), fmt=pct)}
{row('営業利益率', kp('om'), fmt=pct)}
{row('経常利益率', kp('rm'), fmt=pct)}
{row('EBITDAマージン', kp('ebitda_m'), fmt=pct)}
{row('ROE（Orbits事業）', kp('roe'), fmt=pct)}
{row('ROA', kp('roa'), fmt=pct)}

- **売上総利益率（粗利率 = 売上総利益 ÷ 売上高）**: 約85%（無店舗・在庫なし）
- **営業利益率（本業の儲け率 = 営業利益 ÷ 売上高）**: 5年目{pct(kp('om')[4])}
- **経常利益率（営業外損益・支払利息込みの収益力 = 経常利益 ÷ 売上高）**: 5年目{pct(kp('rm')[4])}
- **EBITDAマージン（（営業利益 ＋ 減価償却費）÷ 売上高）**: 5年目{pct(kp('ebitda_m')[4])}
- **ROE（自己資本利益率 = 当期純利益 ÷ 自己資本）**: 純資産が小さい・マイナスの年は意味をなさない（0表示＝算定不能）
- **ROA（総資産利益率 = 当期純利益（または事業利益）÷ 総資産）**: 5年目{pct(kp('roa')[4])}
"""
    s["s5"] = f"""
# 5. 安全性指標（BS・貸借対照表から見る財務耐久力）
［モデル: 経営指標「③ 安全性」／年次計画「貸借対照表」］

{header(YEARS)}
{row('会社全体の純資産（万円）', comp, sign=True)}
{row('自己資本比率（Orbits事業）', kp('equity_ratio'), fmt=pct)}
{row('流動比率', kp('current_ratio'), fmt=pct, digits=0)}
{row('有利子負債（万円）', kp('debt'))}
{row('借入金月商倍率（ヶ月）', kp('debt_months'), fmt=lambda v: f"{v:.1f}")}
{row('債務償還年数（年・0=償還不能）', kp('debt_years'), fmt=lambda v: f"{v:.1f}")}

- **自己資本比率（純資産 ÷ 総資産）**: 会社全体の純資産は{('、'.join(neg_comp) + 'がマイナス') if neg_comp else '期間中プラス'}。第5期でダンススタジオ事業を終えたため、第6期以降は Orbits の損益と所有物件の家賃・維持費（売却まで）が会社の純資産を動かす。物件は帳簿価額で売却する前提【仮】で、売却益が出れば純資産はその分改善する
- **流動比率（流動資産 ÷ 流動負債 × 100）**: 借入資金を手元に置くため高い水準
- **当座比率（（現金預金 ＋ 売上債権など）÷ 流動負債 × 100）**: 流動比率と同値（棚卸資産なし）
- **D/Eレシオ（有利子負債 ÷ 自己資本）**: 4年目{kp('de')[3]:.1f}倍・5年目{kp('de')[4]:.1f}倍（0＝算定不能）
- **ネットD/Eレシオ（（有利子負債 － 現預金）÷ 自己資本）**: 5年目{kp('net_de')[4]:.1f}倍（マイナス＝実質無借金）
- **借入金月商倍率（有利子負債 ÷ 月商）**: 5年目{kp('debt_months')[4]:.1f}ヶ月
"""
    s["s6"] = f"""
# 6. 効率性・回転期間分析（資金の滞留・回収スピード）
［モデル: 経営指標「④」。入金サイト：売上の{pct(param('collection_lag'), 0)}が翌月入金【仮】］

- **売上債権回転期間（（受取手形 ＋ 売掛金 ＋ 契約資産）÷ 月商）**: 約{kp('ar_months')[2]:.1f}ヶ月（{kp('ar_days')[2]:.0f}日）
- **棚卸資産回転期間（棚卸資産 ÷ 月間売上原価（または月商））**: 0（在庫を持たない）
- **仕入債務回転期間（（支払手形 ＋ 買掛金）÷ 月間仕入高）**: 0（当月払いと仮定）
- **CCC（キャッシュ・コンバージョン・サイクル = 売上債権回転日数 ＋ 棚卸資産回転日数 － 仕入債務回転日数）**: 約{kp('ccc')[2]:.0f}日
  - 評価・改善ポイント：月会費は口座振替の前月払い、初期費用は振込中心、外注は月末締め翌月払いにすれば更に短縮。前受けした初期費用は中途解約時の返金債務になりうる（特商法）ため、資金繰り上は分けて管理する
"""
    u = {k: b.unit(k) for k in ("p_seikon", "months", "r_total", "c_total", "ltv", "hours", "ltv_cpa")}
    s["s7"] = f"""
# 7. ユニットエコノミクス・LTV/CAC（サブスク・継続・新規事業KPI）
［モデル: ユニットエコノミクス／経営指標「⑤」］

| 指標 | 松 | 竹 | 梅 | 加重平均 |
|------|---:|---:|---:|------:|
{row('成婚退会する確率', u['p_seikon'], fmt=pct)}
{row('期待在籍月数', u['months'], fmt=lambda v: f"{v:.1f}")}
{row('売上LTV（万円）', u['r_total'], digits=1)}
{row('変動費（万円）', u['c_total'], digits=1)}
{row('**貢献利益LTV（万円）**', u['ltv'], digits=1)}
{row('対応時間（時間・移動含む）', u['hours'], fmt=lambda v: f"{v:.0f}")}
{row(f'LTV ÷ 広告CPA（{man(param("cpa"))}万円）', u['ltv_cpa'], fmt=lambda v: f"{v:.1f}倍")}

- **ARPU / ARPC（1ユーザー・1顧客あたり平均売上）**: 月{man(kp('arpu')[4], digits=1)}万円（5年目）
- **粗利率（%）**: 約85%
- **チャーンレート（解約率：月次 / 年次）**: 月次総退会率 約{pct(kp('churn_m')[3])}（うち中途 {pct(kp('dropout_m')[3])}）
- **LTV（顧客生涯価値 = ARPU × 粗利率 ÷ 解約率、または平均継続期間ベース）**: 貢献利益LTV {man(u['ltv'][3], digits=1)}万円（加重平均）
- **CAC（顧客獲得コスト = 広告宣伝費 ＋ 営業人件費・販促費 ÷ 新規獲得顧客数）**: ブレンド{man(kp('cpa_actual')[2], digits=1)}万円（3年目）。広告経由の限界CPA 10万円【仮】
- **LTV / CAC 比率**: ブレンド{kp('ltv_cac')[2]:.1f}倍、広告経由だけでは{u['ltv_cpa'][3]:.1f}倍（3倍の目安を下回る）
- **CACペイバック期間（CAC ÷（月次ARPU × 粗利率））**: ブレンド{kp('cac_payback')[2]:.1f}ヶ月
- **評価**: Web・SNSのグループ内製でブレンドCACは低いが、広告で買う入会は採算ぎりぎり。自然流入が生命線。梅は広告で集めない
"""
    s["s8"] = f"""
# 8. 予算実績差異分析（予実管理・試算表レビュー）
［モデル: 予実管理シート — C4 に対象月、実績入力表に試算表の数値を入力すると自動計算］

| 項目 | 1年目予算 |
|------|--------:|
| 新規入会（人） | {an('new_total')[0]:.1f} |
| 売上高（万円） | {man(rev[0])} |
| 変動費（万円） | {man(vc[0])} |
| 販管費（万円） | {man(an('sga')[0])} |
| 営業利益（万円） | {man(op[0], sign=True)} |

- **売上高（予算 / 実績 / 差異・達成率）**: 2027-02 から実績と比較（当月・年度累計）
  - 数量・件数要因：（実績件数−予算件数）×予算単価（新規入会・課金会員・成婚の3区分で自動分解）
  - 単価・客単価要因：（実績単価−予算単価）×実績件数（コース構成、値引き、返金の影響）
  - タイミング・計上時期要因：当月と年度累計の達成率の差で判定
- **売上原価・変動費（予算 / 実績 / 差異）**: 月次PLを参照
- **販管費（人件費・広告費・外注費・その他）**: 1年目は役員報酬なし、2年目から月35万円が加わる
- **営業利益（予算 / 実績 / 差異・達成率）**: 上表
- **翌月以降のアクション・修正方針**: 差異±20%超の項目は OODA（business_frameworks 第16章）で原因を特定。Gate 1（2027-07末）で新規入会が月1.5名未満なら黄信号
"""
    s["s9"] = f"""
# 9. 投資採算性評価（NPV・IRR・回収期間）
［モデル: 経営指標「⑥」。FCFは支払利息・税金控除後、2026-11＝0年］

| 項目 | 値 |
|------|---:|
| 各期のFCF（1〜5年目・万円） | {'／'.join(man(v, sign=True) for v in fcf)} |
| 割引率 | {pct(param('discount_rate'), 0)} |
| NPV（5年・残存価値なし） | {man(b.scalar(KPI, 'npv5'), sign=True)}万円 |
| NPV（残存価値込み） | {man(b.scalar(KPI, 'npv_tv'), sign=True)}万円 |
| IRR（5年） | {pct(b.scalar(KPI, 'irr5'), 0)} |
| 投資回収期間 | {('2026-11から' + format(b.scalar(KPI, 'payback'), '.1f') + '年（本格オープンから約' + format(max(0, b.scalar(KPI, 'payback') - 0.25), '.1f') + '年）') if b.scalar(KPI, 'payback') > 0 else '計画の期間内（6年）では回収しない'} |

- **評価**: NPV・IRRが割引率を上回れば投資基準を満たす。新規入会が3割下振れした場合のNPVは第10章を参照
"""
    s["s10"] = _sensitivity_section(sens, loan)
    return s


def _sensitivity_section(sens, loan):
    res = dict(sens["results"])
    pick = [("ベース（採用シナリオ）", "基準（採用シナリオ・採用価格）"),
            ("アップサイド（楽観）", "シナリオ：楽観"), ("ダウンサイド（悲観）", "シナリオ：悲観（アップサイド/ダウンサイドの総合）"),
            ("新規入会全体 −30%", "新規入会全体 −30%（自然流入−30%・広告効率−30%）"), ("自然流入 −30%（新規全体 約−22%）", "自然流入 −30%（新規全体で約−22%）"),
            ("価格 −20%", "価格 −20%（初期費用・月会費・成婚料）"),
            ("中途退会率 +30%", "中途退会率 +30%"), ("複合ダウンサイド", "複合ダウンサイド（新規−30%・成婚−20%・CPA+50%）"),
            ("コスト・金利ストレス", "コスト・金利ストレス（変動費＋売上の5%・金利＋2%）"),
            ("入金遅延（全額翌月）", "入金遅延（売上の全額が翌月入金）"), ("価格ケースA（原案）", "価格ケースA（代表原案）"),
            ("返金率10%（上振れ）", "返金率10%（初期パッケージが提供済み役務と認められた場合の上振れ）")]
    lines = ["| ケース | 5年目売上 | 1年目営業利益 | 2年目営業利益 | 5年目営業利益 | 5年累計営業利益 | 2〜6年目の最低現預金 | 追加調達 |",
             "|-------|--------:|-----------:|-----------:|-----------:|-------------:|----------------:|-------:|"]
    for label, key in pick:
        v = res[key]
        lines.append(f"| {label} | {man(v['rev5'])} | {man(v['op1'], sign=True)} | {man(v['op2'], sign=True)} | "
                     f"{man(v['op5'], sign=True)} | **{man(v['op_sum'], sign=True)}** | {man(v['cash_min'])} | {man(v['topup'])} |")
    fin = ["| 公庫の借入 | 2〜6年目の最低現預金 | 5年目末 現預金 | 5年累計営業利益 |", "|-----------|----------------:|------------:|-------------:|"]
    fin.append(f"| 借入なし（参考） | {man(res['参考：借入なし（＝必要資金の総額を把握）']['cash_min'])} | "
               f"{man(res['参考：借入なし（＝必要資金の総額を把握）']['cash5'])} | {man(res['参考：借入なし（＝必要資金の総額を把握）']['op_sum'], sign=True)} |")
    for label, v in sens.get("financing", []):
        fin.append(f"| {label.replace('価格B × ', '')} | {man(v['cash_min'])} | {man(v['cash5'])} | {man(v['op_sum'], sign=True)} |")
    cons = ["| ケース | 5年累計営業利益 | 2〜6年目の最低現預金 | 追加調達 |", "|-------|-------------:|----------------:|-------:|"]
    for label, v in sens.get("conservative", []):
        cons.append(f"| {label} | {man(v['op_sum'], sign=True)} | {man(v['cash_min'])} | {man(v['topup'])} |")
    util = ["| 運用 | 代表の稼働率 2年目 | 代表の稼働率 5年目 | 5年累計営業利益 |", "|------|------:|------:|------:|"]
    for label, key in (("参考：対面エリアを巡回（移動0.5h）", "参考：移動を半減しない（対面エリアを巡回・移動0.5h）"),
                       ("**現在の計画**（曜日ごとの拠点運用・移動0.25h、代表決定）", "基準（採用シナリオ・採用価格）"),
                       ("＋松の対面を一部オンライン化", "運用：松の対面を月1回→オンライン併用（対面0.5h）"),
                       ("＋業務委託カウンセラーを2年目から前倒し（Gate 1 の判定で実施）", "運用：業務委託カウンセラーを2年目から前倒し")):
        if key in res and "util2" in res[key]:
            v = res[key]
            util.append(f"| {label} | {pct(v['util2'], 0)} | {pct(v['util5'], 0)} | {man(v['op_sum'], sign=True)} |")
    base, down = res["基準（採用シナリオ・採用価格）"], res["シナリオ：悲観（アップサイド/ダウンサイドの総合）"]
    stress = res["コスト・金利ストレス（変動費＋売上の5%・金利＋2%）"]
    return f"""
# 10. 感度分析・ストレス耐性（ワースト／ベース／ベストケース）
［モデル: 感度分析シート — 1項目ずつ変えて全シートを再計算した結果］（万円）

{chr(10).join(lines)}

※ 集計期間：「最低現預金」は2〜6年目（参考の6年目を含む）の月末残高の最小値、「追加調達」は5年目末までに必要になった累計額。資金が尽きると、モデルは不足額を「追加調達」として自動で補い現預金を0に保つ。**最低現預金が0なのに追加調達が0のケースは、6年目（2031-11〜、公庫の返済期間中）に資金が尽きる**ことを意味する。

**資金調達案の比較（標準シナリオ・10年・据置2年）**

{chr(10).join(fin)}

**保守ケース（Devil's Advocate 指摘の反映）**

{chr(10).join(cons)}

**代表の稼働（時間）の対策比較**（稼働率100%＝カウンセラー1人が月120時間）

{chr(10).join(util)}

- **ベースケース（想定シナリオ）**: 売上：5年目 {man(base['rev5'])}万円／営業利益：5年目 {man(base['op5'], sign=True)}万円・5年累計 {man(base['op_sum'], sign=True)}万円／月末現預金：5年目末 {man(base['cash5'])}万円
- **アップサイドケース（好調シナリオ）**: 5年累計 {man(res['シナリオ：楽観']['op_sum'], sign=True)}万円
- **ダウンサイドケース（売上▲20〜30%・単価下落など）**: 悲観シナリオで5年累計 {man(down['op_sum'], sign=True)}万円・追加調達 {man(down['topup'])}万円。最大許容損失900万円（代表決定）と比べて判断する
- **コスト・金利ストレスケース（原価率＋5%・金利上昇など）**: 5年累計 {man(stress['op_sum'], sign=True)}万円。需要（新規入会・退会）の方が影響ははるかに大きい
- **借入額の評価**: 現在の借入{man(loan)}万円。表の「2〜6年目の最低現預金」が下振れケースでもプラスを保てるかで判断する
- **資金ショート・赤字転落を防ぐための事前打ち手**:
  1. リリース〜本格オープンの事前相談・LINE登録数を測り、Gate 0（2027-01末）で集客の立ち上がりを確認する
  2. 公庫は本格オープン直後に申込み、下振れへの備えとして確保する
  3. 広告は成果連動。CPAが12万円を超える月は止めてSNS・紹介に振り替える
  4. 2年目（役員報酬開始）の前に、Gate 1（2027-07末）で入会ペースを判定する
  5. 代表の稼働上限への対応（松の定員・曜日ごとの拠点運用・Gate 1 の判定による業務委託の前倒し）
  6. 撤退基準（最大許容損失900万円・方針転換の判断2028-01末・撤退の判断2029-01末）を守る
"""


PERIODS = ["第6期", "第7期", "第8期", "第9期", "第10期"]


def _by_fy(key):
    for p in A.BY_FY:
        if isinstance(p, dict) and p["key"] == key:
            return p["values"]
    raise KeyError(key)


def _five_year_table(b):
    an = lambda k: b.fy(ANNUAL, k)[:5]  # noqa: E731
    kp = lambda k: b.fy(KPI, k)[:5]  # noqa: E731
    flows = [("売上高", "revenue"), ("売上総利益", "gross"), ("販管費", "sga"), ("　うち役員報酬・法定福利", "sga_officer"),
             ("営業利益", "op_profit"), ("経常利益", "ordinary"), ("当期純利益", "net_income")]
    lines = ["| 項目 | " + " | ".join(PERIODS) + " | 5年計 |", "|------|" + "|".join("-----:" for _ in range(6)) + "|"]
    for label, key in flows:
        v = an(key)
        sign = key in ("op_profit", "ordinary", "net_income")
        lines.append(f"| {label} | " + " | ".join(man(x, sign=sign) for x in v) + f" | {man(sum(v), sign=sign)} |")
    people = [("新規入会数（人）", "new_total", True), ("成婚退会数（人）", "seikon_total", True), ("期末在籍会員数（人）", "end_total", False)]
    for label, key, total in people:
        v = an(key)
        lines.append(f"| {label} | " + " | ".join(f"{x:.0f}" for x in v) + f" | {sum(v):.0f} |" if total else
                     f"| {label} | " + " | ".join(f"{x:.0f}" for x in v) + " | — |")
    lines.append("| カウンセラー体制（常勤換算） | " + " | ".join(f"{x:g}名" for x in _by_fy("counselors")[:5]) + " | — |")
    lines.append("| カウンセラー体制の稼働率ピーク（面談等。発信・事務は別） | " + " | ".join(pct(x, 0) for x in an("util_peak")) + " | — |")
    lines.append("| 損益分岐点比率 | " + " | ".join(pct(x, 0) for x in kp("bep_ratio")) + " | — |")
    for label, key in (("期末現預金", "cash_end"), ("借入金残高（公庫＋IBJ分割）", "bs_loan"), ("会社全体の純資産", "company_equity")):
        lines.append(f"| {label} | " + " | ".join(man(x, sign=key == "company_equity") for x in an(key)) + " | — |")
    return "\n".join(lines)


def _fy1_monthly_table(b):
    from xlsx_helpers import month_date
    rows = [("新規入会（人）", MEMBERS, "new_total", "n"), ("月末在籍（人）", MEMBERS, "end_total", "n"),
            ("売上高（万円）", PL, "revenue", "m"), ("営業利益（万円）", PL, "op_profit", "s"),
            ("月末現預金（万円）", CF, "cash_end", "m")]
    months = [month_date(i).strftime("%y/%m") for i in range(12)]
    lines = ["| 項目 | " + " | ".join(months) + " |", "|------|" + "|".join("----:" for _ in months) + "|"]
    for label, sheet, key, kind in rows:
        v = b.monthly(sheet, key)[:12]
        fmt = {"n": lambda x: f"{x:.1f}", "m": lambda x: man(x, digits=0), "s": lambda x: man(x, sign=True)}[kind]
        lines.append(f"| {label} | " + " | ".join(fmt(x) for x in v) + " |")
    return "\n".join(lines)


def _risk_table(sens):
    res = dict(sens["results"])
    items = [("新規入会全体 −30%", "新規入会全体 −30%（自然流入−30%・広告効率−30%）", "事前相談・紹介の強化、Gate 1 で集客チャネルを見直す"),
             ("自然流入 −30%", "自然流入 −30%（新規全体で約−22%）", "代表の発信頻度・紹介制度の強化"),
             ("中途退会率 +30%", "中途退会率 +30%", "最初の90日に支援を集中、3・6・9ヶ月目の面談"),
             ("価格 −20%", "価格 −20%（初期費用・月会費・成婚料）", "値引きキャンペーンに頼らず、初期パッケージの価値を明細で示す"),
             ("悲観（同時に悪化）", "シナリオ：悲観（アップサイド/ダウンサイドの総合）", "Gate 2（2028-01末）で方針転換を判断"),
             ("コスト・金利ストレス", "コスト・金利ストレス（変動費＋売上の5%・金利＋2%）", "固定費の見直し、広告の停止基準")]
    lines = ["| 下振れ | 5年累計営業利益 | 2〜6年目の最低現預金 | 追加調達 | 備え |", "|------|------:|------:|------:|------|"]
    for label, key, act in items:
        v = res[key]
        lines.append(f"| {label} | {man(v['op_sum'], sign=True)}万円 | {man(v['cash_min'])}万円 | {man(v['topup'])}万円 | {act} |")
    return "\n".join(lines)


def _tokens(b, sens):
    an = lambda k: b.fy(ANNUAL, k)  # noqa: E731
    kp = lambda k: b.fy(KPI, k)  # noqa: E731
    res = dict(sens["results"])
    op = an("op_profit")[:5]
    comp = an("company_equity")[:5]
    neg = [i for i, v in enumerate(comp) if v < 0]
    first = first_positive(op)
    loan, own, cap0 = param("loan1_amount"), param("own_funds"), an("cf_capital")[0]
    downpay = 110000
    fund_total = downpay + param("loan2_amount") + own + loan + (cap0 - downpay)
    ibj_bal = param("loan2_amount") - param("loan2_amount") / param("loan2_term") * 2
    pl = {k: b.monthly(PL, k) for k in ("revenue", "cogs", "s_officer", "s_welfare", "s_staff", "sga", "interest", "ordinary",
                                        "prop_rent", "prop_upkeep")}

    def avg(key, lo, hi):
        if key == "people":
            v = [pl["s_officer"][i] + pl["s_welfare"][i] + pl["s_staff"][i] for i in range(lo, hi)]
        elif key == "other":
            v = [pl["sga"][i] - pl["s_officer"][i] - pl["s_welfare"][i] - pl["s_staff"][i] for i in range(lo, hi)]
        elif key == "ordinary":  # Orbits only: exclude the owned property's rent and upkeep (until its sale)
            v = [pl["ordinary"][i] - pl["prop_rent"][i] + pl["prop_upkeep"][i] for i in range(lo, hi)]
        else:
            v = pl[key][lo:hi]
        return man(sum(v) / len(v), digits=1)

    cf = {k: b.monthly(CF, k) for k in ("out_debt",)}
    plm = {k: b.monthly(PL, k) for k in ("sga", "s_amort", "s_ct", "s_onetime", "s_ads", "interest")}
    fixed_m2 = sum(plm["sga"][i] - plm["s_amort"][i] - plm["s_ct"][i] - plm["s_onetime"][i] - plm["s_ads"][i]
                   + plm["interest"][i] for i in range(12, 24)) / 12
    jfc_fixed6 = fixed_m2 * 6
    jfc_ads = sum(plm["s_ads"][i] for i in range(5, 24))
    jfc_debt = sum(cf["out_debt"][i] for i in range(5, 24))
    jfc_total = jfc_fixed6 + jfc_ads + jfc_debt
    fin = dict(sens.get("financing", []))
    util_case = lambda key, f: res.get(key, {}).get(f, 0)  # noqa: E731
    tk = {
        "generated": f"{date.today():%Y-%m-%d}", "end5": f"{an('end_total')[4]:.0f}", "seikon5": f"{an('seikon_total')[4]:.0f}",
        "rev5": man(an("revenue")[4]), "om5": pct(kp("om")[4], 0), "op5": man(an("op_profit")[4]),
        "op_sum": man(sum(op), sign=True), "capital0": man(cap0), "own": man(own), "loan": man(loan),
        "prop_sale": man(param("prop_sale_amount")), "prop_date": f"{param('prop_sale_date'):%Y-%m}",
        "prop_rent_net": man(param("prop_rent_monthly") - param("prop_upkeep_annual") / 12, digits=1),
        "prop_upkeep": man(param("prop_upkeep_annual")),
        "new1": f"{an('new_total')[0]:.0f}", "end1": f"{an('end_total')[0]:.0f}", "rev1": man(an("revenue")[0]),
        "op1": man(op[0], sign=True), "cash1": man(an("cash_end")[0]),
        "down_new": man(res["新規入会全体 −30%（自然流入−30%・広告効率−30%）"]["op_sum"], sign=True),
        "down_new_cash_phrase": _cash_phrase(res["新規入会全体 −30%（自然流入−30%・広告効率−30%）"]),
        "down_org": man(res["自然流入 −30%（新規全体で約−22%）"]["op_sum"], sign=True),
        "down_org_cash_phrase": _cash_phrase(res["自然流入 −30%（新規全体で約−22%）"]),
        "down_churn": man(res["中途退会率 +30%"]["op_sum"], sign=True),
        "pess": man(res["シナリオ：悲観（アップサイド/ダウンサイドの総合）"]["op_sum"], sign=True),
        "first_profit": YEARS[first] if first is not None else "5年以内には黒字化しない見込み",
        "bep2": pct(kp("bep_ratio")[1], 0), "bep3": pct(kp("bep_ratio")[2], 0), "bep4": pct(kp("bep_ratio")[3], 0),
        "need_new2": f"{b.fy(BEP, 'need_new')[1]:.1f}", "plan_new2": f"{b.fy(BEP, 'plan_new')[1]:.1f}",
        "ltv": man(b.unit("ltv")[3], digits=1), "ltv_cpa": f"{b.unit('ltv_cpa')[3]:.1f}",
        "opcf4": man(an("cf_op")[3]), "debt_years4": f"{kp('debt_years')[3]:.1f}", "debt_years5": f"{kp('debt_years')[4]:.1f}",
        "neg_years": "、".join(YEARS[i] for i in neg) if neg else "（なし）",
        "comp_min": man(min(comp), sign=True),
        "recover": (YEARS[max(neg) + 1] if neg and max(neg) + 1 < 5 else "5年以内") if neg else "—",
        "cash_min": man(min(an("cash_min")[1:5])), "util2": pct(an("util_peak")[1], 0), "util5": pct(an("util_peak")[4], 0),
        "util_nohalf2": pct(util_case("参考：移動を半減しない（対面エリアを巡回・移動0.5h）", "util2"), 0),
        "util_nohalf5": pct(util_case("参考：移動を半減しない（対面エリアを巡回・移動0.5h）", "util5"), 0),
        "util_contract2": pct(util_case("運用：業務委託カウンセラーを2年目から前倒し", "util2"), 0),
        "op_contract": man(util_case("運用：業務委託カウンセラーを2年目から前倒し", "op_sum"), sign=True),
        "jfc_fixed_m2": man(fixed_m2, digits=1), "jfc_fixed6": man(jfc_fixed6), "jfc_ads": man(jfc_ads),
        "jfc_debt": man(jfc_debt), "jfc_total": man(jfc_total), "jfc_own_part": man(max(0, jfc_total - loan)),
        "cash_min_500": man(fin.get("価格B × 500万・10年・据置24ヶ月", {}).get("cash_min", 0)),
        "topup_500": man(fin.get("価格B × 500万・10年・据置24ヶ月", {}).get("topup", 0)),
        "ibj_balance": man(ibj_bal), "downpay": man(downpay), "deposit_other": man(cap0 - downpay),
        "working": man(fund_total - 2750000 - 300000), "need_total": man(fund_total), "fund_total": man(fund_total),
        "repay_short3": man(max(0, -(kp("repay_cover")[2] or 0))), "debt_years3": f"{kp('debt_years')[2]:.1f}",
        "op_matsu_flat": man(dict(sens.get("conservative", [])).get("B × 松の成婚上振れなし（竹と同率）", {}).get("op_sum", 0), sign=True),
        "m_rev_y2": avg("revenue", 12, 24), "m_rev_y3": avg("revenue", 24, 36),
        "m_cogs_y2": avg("cogs", 12, 24), "m_cogs_y3": avg("cogs", 24, 36),
        "m_people_y2": avg("people", 12, 24), "m_people_y3": avg("people", 24, 36),
        "m_int_y2": avg("interest", 12, 24), "m_int_y3": avg("interest", 24, 36),
        "m_other_y2": avg("other", 12, 24), "m_other_y3": avg("other", 24, 36),
        "m_profit_y2": avg("ordinary", 12, 24), "m_profit_y3": avg("ordinary", 24, 36),
        "m_rev_a": avg("revenue", 3, 12), "m_rev_b": avg("revenue", 36, 48),
        "m_cogs_a": avg("cogs", 3, 12), "m_cogs_b": avg("cogs", 36, 48),
        "m_people_a": avg("people", 3, 12), "m_people_b": avg("people", 36, 48),
        "m_int_a": avg("interest", 3, 12), "m_int_b": avg("interest", 36, 48),
        "m_other_a": avg("other", 3, 12), "m_other_b": avg("other", 36, 48),
        "m_profit_a": avg("ordinary", 3, 12), "m_profit_b": avg("ordinary", 36, 48),
        "five_year_table": _five_year_table(b), "risk_table": _risk_table(sens), "fy1_monthly_table": _fy1_monthly_table(b),
    }
    return tk


def render_templates(b, sens):
    tokens = _tokens(b, sens)
    out = []
    for tmpl in sorted((ROOT / "plan" / "templates").glob("*.tmpl.md")):
        text = tmpl.read_text()
        for k, v in tokens.items():
            text = text.replace("{{" + k + "}}", v)
        missing = sorted(set(part.split("}}")[0] for part in text.split("{{")[1:]))
        assert not missing, f"unfilled tokens in {tmpl.name}: {missing}"
        dest = ROOT / "plan" / tmpl.name.replace(".tmpl.md", ".md")
        dest.write_text(text)
        out.append(dest)
        docx = _to_docx(dest)
        if docx:
            out.append(docx)
    return out


def _to_docx(md_path):
    """Printable Word version (for association meetings / the bank). Skipped if pandoc is missing."""
    import shutil
    import subprocess
    if not shutil.which("pandoc"):
        return None
    import re
    dest = md_path.with_suffix(".docx")
    lines = []
    for line in md_path.read_text().split("\n"):
        if re.match(r"^\| (作成|根拠|モデル|状態) \|", line):
            continue
        line = re.sub(r"［[^］]*］", "", line)
        line = re.sub(r"`[^`]*(\.md|\.xlsx|\.py|\.csv|/)[^`]*`", "", line)
        lines.append(line)
    tmp = md_path.with_suffix(".print.md")
    tmp.write_text("\n".join(lines))
    try:
        subprocess.run(["pandoc", str(tmp), "-f", "gfm", "-o", str(dest)], check=True)
    finally:
        tmp.unlink()
    return dest


def main():
    b = Book()
    sens = json.loads(CACHE.read_text())
    s = build_sections(b, sens)
    OUT.write_text("\n".join(s[k] for k in ("head", "summary", "s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9", "s10")))
    print(OUT)
    for path in render_templates(b, sens):
        print(path)


if __name__ == "__main__":
    main()
