import { DOCS, GROUPS } from "./docs.mjs";

// Sidebar structure: fixed pages first, then documents grouped by category.
export const NAV = [
  { label: "はじめに", items: [
    { href: "/", label: "ホーム（全体のまとめ）" },
    { href: "/service/", label: "事業の内容と料金プラン" },
    { href: "/guide/", label: "経営計画書の読み方・用語集" },
    { href: "/changes/", label: "原案からの変更点" },
  ] },
  { label: "数字を見る", items: [
    { href: "/finance/", label: "財務ダッシュボード（グラフ）" },
  ] },
  ...GROUPS.map((g) => ({
    label: g.label,
    items: DOCS.filter((d) => d.group === g.id).map((d) => ({ href: `/docs/${d.slug}/`, label: d.title })),
  })),
  { label: "ファイル", items: [{ href: "/downloads/", label: "ダウンロード（Excel・Word・CSV）" }] },
];
