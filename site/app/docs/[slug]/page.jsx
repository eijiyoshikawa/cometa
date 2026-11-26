import Link from "next/link";
import { notFound } from "next/navigation";
import { DOCS, GROUPS, docBySlug } from "@/lib/docs.mjs";
import { renderMarkdownFile } from "@/lib/content.mjs";

export const dynamicParams = false;

export function generateStaticParams() {
  return DOCS.map((d) => ({ slug: d.slug }));
}

export async function generateMetadata({ params }) {
  const { slug } = await params;
  const doc = docBySlug(slug);
  return doc ? { title: doc.title, description: doc.short } : {};
}

function Toc({ toc }) {
  return toc.map((t) => (
    <a key={t.id} href={`#${t.id}`} className={t.depth > 1 ? "lv2" : undefined}>{t.text}</a>
  ));
}

export default async function DocPage({ params }) {
  const { slug } = await params;
  const doc = docBySlug(slug);
  if (!doc) notFound();
  const { html, toc } = renderMarkdownFile(doc.file, { notes: doc.notes });
  const group = GROUPS.find((g) => g.id === doc.group);
  const siblings = DOCS.filter((d) => d.group === doc.group && d.slug !== doc.slug);
  const tocTop = toc.length > 40 ? toc.filter((t) => t.depth === 1) : toc;

  return (
    <>
      <div className="page-head">
        <span className="eyebrow">{group?.label}</span>
        <h1>{doc.title}</h1>
        <p className="lead">{doc.short}</p>
      </div>

      <section className="intro-card" aria-label="この書類について">
        <dl>
          <dt>この書類は何？</dt><dd>{doc.intro.what}</dd>
          <dt>何のため？</dt><dd>{doc.intro.why}</dd>
          <dt>読み方</dt>
          <dd><ol>{doc.intro.how.map((s) => <li key={s}>{s}</li>)}</ol></dd>
        </dl>
      </section>

      {tocTop.length > 2 && (
        <details className="toc-mobile">
          <summary>目次を開く</summary>
          <div className="toc-mobile__list"><Toc toc={tocTop} /></div>
        </details>
      )}

      <div className="doc-layout">
        <article className="prose" dangerouslySetInnerHTML={{ __html: html }} />
        {tocTop.length > 2 && (
          <nav className="toc" aria-label="目次">
            <p className="toc__title">目次</p>
            <Toc toc={tocTop} />
          </nav>
        )}
      </div>

      {siblings.length > 0 && (
        <section className="section" style={{ marginTop: 48 }}>
          <h2 style={{ fontSize: "1.15rem" }}>同じ「{group?.label}」の書類</h2>
          <div className="doc-grid">
            {siblings.map((d) => (
              <Link key={d.slug} href={`/docs/${d.slug}/`} className="doc-tile"><strong>{d.title}</strong><span>{d.short}</span></Link>
            ))}
          </div>
        </section>
      )}
    </>
  );
}
