import "./globals.css";
import Link from "next/link";
import Nav from "@/components/Nav.jsx";
import { model } from "@/lib/data.mjs";

export const metadata = {
  title: { default: "Orbits 事業計画", template: "%s｜Orbits 事業計画" },
  description: "株式会社Cometa「女性限定 婚活サロン Orbits」の事業計画・分析・財務書類を見やすくまとめたサイト",
  robots: { index: false, follow: false, nocache: true },
};

export default function RootLayout({ children }) {
  return (
    <html lang="ja">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&display=swap" rel="stylesheet" />
      </head>
      <body>
        <header className="topbar">
          <div className="topbar__inner" style={{ position: "relative" }}>
            <Link href="/" className="brand">
              <span className="brand__mark">Orbits</span>
              <span className="brand__sub">株式会社Cometa 事業計画</span>
            </Link>
            <details className="mobile-nav">
              <summary>メニュー</summary>
              <div className="mobile-nav__panel"><Nav /></div>
            </details>
          </div>
        </header>
        <div className="shell">
          <aside className="sidenav"><Nav /></aside>
          <main className="main">{children}</main>
        </div>
        <footer className="footer">
          社外秘 — 株式会社Cometa 事業計画（女性限定 婚活サロン Orbits）。数値は財務モデル（{model.generated} 時点）から自動で反映しています。
        </footer>
      </body>
    </html>
  );
}
