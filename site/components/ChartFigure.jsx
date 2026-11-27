import GenericChart from "./GenericChart.jsx";
import { chart } from "@/lib/charts.mjs";

// A chart with its title, "how to read" note and source. Server component; the chart itself renders on the client.
export default function ChartFigure({ id, compact = false }) {
  const c = chart(id);
  return (
    <figure className={`chart-card chart-figure${compact ? " chart-figure--compact" : ""}`}>
      <figcaption>
        <p className="chart-card__title">{c.title}</p>
        <p className="chart-card__help"><strong>見方：</strong>{c.help}</p>
      </figcaption>
      <GenericChart config={c.config} />
      <p className="chart-card__source">出典：{c.source}</p>
    </figure>
  );
}

export function ChartGrid({ ids }) {
  return (
    <div className={ids.length > 1 ? "chart-grid" : undefined}>
      {ids.map((id) => <ChartFigure key={id} id={id} compact={ids.length > 1} />)}
    </div>
  );
}
