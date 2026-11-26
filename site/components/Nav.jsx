"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { NAV } from "@/lib/nav.mjs";

export default function Nav() {
  const path = usePathname();
  const norm = (p) => (p.endsWith("/") ? p : `${p}/`);
  return (
    <nav aria-label="サイト内メニュー">
      {NAV.map((group) => (
        <div className="nav-group" key={group.label}>
          <p className="nav-group__label">{group.label}</p>
          {group.items.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="nav-link"
              aria-current={path && norm(path) === item.href ? "page" : undefined}
            >
              {item.label}
            </Link>
          ))}
        </div>
      ))}
    </nav>
  );
}
