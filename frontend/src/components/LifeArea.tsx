import { useMemo } from "react";
import { Blueprint } from "../lib/api";
import { careerReading, loveReading } from "../lib/lifeareas";
import { Locked } from "./Plans";

/** Career or Love tab: the basics, the fields that suit you, what is active now, then the full reading. */
export function LifeArea({ data, kind, paid }: { data: Blueprint; kind: "career" | "love"; paid: boolean }) {
  const r = useMemo(() => (kind === "career" ? careerReading(data) : loveReading(data)), [data, kind]);
  const icon = kind === "career" ? "💼" : "💞";
  return (
    <div className="life">
      <div className={`card reveal life-hero ${kind}`}>
        <span className="life-icon" aria-hidden="true">{icon}</span>
        <div>
          <span className="eyebrow">{kind === "career" ? "Career and work" : "Love and relationships"}</span>
          <h3>{r.headline}</h3>
          <ul className="life-basic">{r.basic.map((x) => <li key={x}>{x}</li>)}</ul>
          {r.fields && <div className="hd-tags">{r.fields.map((f) => <span key={f} className="pill">{f}</span>)}</div>}
        </div>
      </div>
      <div className="card reveal life-now">
        <h4 className="gold">Right now</h4>
        <ul>{r.now.map((x) => <li key={x}>{x}</li>)}</ul>
      </div>
      {!paid && (
        <div className="card reveal life-locked">
          <h4>Your full {kind} reading</h4>
          <ul className="teaser">{r.detail.map((d) => <li key={d.title}>{d.title}</li>)}</ul>
          <Locked what={kind === "career" ? "Career strength, D10 chart, the planets that shape your work and your working style" : "Your partner's nature, Navamsa, Manglik check and relationship timing"} />
        </div>
      )}
      {paid && <div className="life-detail">
        {r.detail.map((d) => (
          <div key={d.title} className="card reveal">
            <h4>{d.title}</h4>
            <ul>{d.items.map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
        ))}
      </div>}
    </div>
  );
}
