import { useMemo } from "react";
import { Blueprint, LifeKind, LifeReading, LifeTeaser, LifeWindow } from "../lib/api";
import { careerReading, loveReading } from "../lib/lifeareas";
import { Collapse } from "./Collapse";
import { Locked } from "./Plans";

const ICON: Record<LifeKind, string> = { career: "💼", money: "💰", love: "💞" };
const EYEBROW: Record<LifeKind, string> = { career: "Career and work", money: "Money and wealth", love: "Love and relationships" };
const LOCKED_WHAT: Record<LifeKind, string> = {
  career: "Careers ranked for you with reasons, job or business, dated windows for promotions and job changes, and your 12-year career timeline",
  money: "Where your money comes from and where it goes, investments that suit you, dated earning and property windows, and your 12-year money timeline",
  love: "Your partner's nature, look, age, background and field, how you meet, love or arranged, dated marriage windows and the Mangal dosha check",
};
const TIMELINE_TITLE: Record<LifeKind, string> = {
  career: "Your career over the next 12 years", money: "Your money over the next 12 years", love: "Love and family over the next 12 years",
};
const WINDOWS_TITLE: Record<LifeKind, string> = {
  career: "Your best career windows", money: "Your best money windows", love: "Your best windows for love and marriage",
};

const dmy = (iso: string) => new Date(`${iso.slice(0, 10)}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
const my = (iso: string) => new Date(`${iso.slice(0, 10)}T00:00:00`).toLocaleDateString("en-GB", { month: "short", year: "numeric" });
const cls = (s: string) => s.replace(/\s+/g, "-");

/** Career, Money or Love tab. The reading is computed on the server; the free plan receives a teaser only. */
export function LifeArea({ data, kind, paid }: { data: Blueprint; kind: LifeKind; paid: boolean }) {
  const r = data.life?.[kind];
  if (!r) return kind === "money" ? null : <ClientLifeArea data={data} kind={kind} paid={paid} />;
  return r.locked ? <Teaser r={r} paid={paid} /> : <Full r={r} />;
}

function Hero({ kind, headline, summary }: { kind: LifeKind; headline: string; summary: string[] }) {
  return (
    <div className={`card reveal life-hero ${kind}`}>
      <span className="life-icon" aria-hidden="true">{ICON[kind]}</span>
      <div>
        <span className="eyebrow">{EYEBROW[kind]}</span>
        <h3>{headline}</h3>
        <ul className="life-basic">{summary.map((x) => <li key={x}>{x}</li>)}</ul>
      </div>
    </div>
  );
}

function Teaser({ r, paid }: { r: LifeTeaser; paid: boolean }) {
  return (
    <div className="life">
      <Hero kind={r.area} headline={r.headline} summary={r.summary} />
      <div className="card reveal life-locked">
        <h4>{r.ranked_title}</h4>
        <div className="hd-tags">{r.ranked.map((x) => <span key={x.name} className="pill">{x.name}</span>)}</div>
        {r.next_window && (r.next_window.open_now
          ? <p className="life-next">A window for <b>{r.next_window.label.toLowerCase()}</b> is <b>open right now</b>. The exact dates, and every window after it, are in the full reading.</p>
          : <p className="life-next">Your next window for <b>{r.next_window.label.toLowerCase()}</b> opens in <b>{r.next_window.month}</b>. The exact dates are in the full reading.</p>)}
        <h4>Your full reading also covers</h4>
        <ul className="teaser">{r.sections.map((s) => <li key={s.title}>{s.title}</li>)}</ul>
        {paid
          ? <p className="notice">Your plan includes the full reading. Reload this chart to see it.</p>
          : <Locked what={LOCKED_WHAT[r.area]} />}
      </div>
    </div>
  );
}

function Full({ r }: { r: LifeReading }) {
  return (
    <div className="life">
      <Hero kind={r.area} headline={r.headline} summary={r.summary} />
      <Ranked r={r} />
      {r.type && (
        <div className="card reveal">
          <h4 className="life-h">{r.type.title}</h4>
          <WorkType items={r.type.items} />
        </div>
      )}
      <Windows kind={r.area} ws={r.windows} />
      <Timeline kind={r.area} rows={r.timeline} />
      <div className="life-detail">
        {r.sections.map((s) => (
          <div key={s.title} className="card reveal">
            <h4>{s.title}</h4>
            <ul>{s.items.map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
        ))}
      </div>
      {r.married_note && <p className="muted life-note">{r.married_note}</p>}
      <div className="card reveal">
        <Collapse label="the astrology behind this" summary="the exact placements this reading uses">
          <div className="behind">
            <p className="muted">Computed from your birth chart with Swiss Ephemeris (Lahiri), Vimshottari periods, KP cusps and classical Parashari and Jaimini rules.</p>
            <ul>{r.evidence.map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
        </Collapse>
      </div>
    </div>
  );
}

function Ranked({ r }: { r: LifeReading }) {
  if (r.area === "love") {
    return (
      <div className="card reveal">
        <h4 className="life-h">{r.ranked_title}</h4>
        <dl className="profile">
          {r.ranked.map((x) => <div key={x.name}><dt>{x.name}</dt><dd>{x.text}</dd></div>)}
        </dl>
      </div>
    );
  }
  return (
    <div className="card reveal">
      <h4 className="life-h">{r.ranked_title}</h4>
      <ol className="ranked">
        {r.ranked.map((x, i) => (
          <li key={x.name} className={i === 0 ? "top" : ""}>
            <div className="ranked-head">
              <b>{x.name}</b>
              {x.fit && <span className={`fit f-${cls(x.fit.toLowerCase())}`}>{x.fit}</span>}
            </div>
            {x.pct !== undefined && <div className="fitbar" aria-hidden="true"><span style={{ width: `${Math.max(8, Math.min(100, x.pct))}%` }} /></div>}
            {x.examples && <p className="muted">Roles: {x.examples}.</p>}
            {!!x.why?.length && <ul className="why">{x.why.map((w) => <li key={w}>{w}</li>)}</ul>}
          </li>
        ))}
      </ol>
    </div>
  );
}

function WorkType({ items }: { items: { key: string; label: string; score: number; why: string[] }[] }) {
  const top = Math.max(...items.map((i) => i.score), 0.1);
  return (
    <ol className="ranked">
      {items.map((x, i) => (
        <li key={x.key} className={i === 0 ? "top" : ""}>
          <div className="ranked-head"><b>{x.label}</b>{i === 0 && <span className="fit f-excellent-fit">Best fit</span>}</div>
          <div className="fitbar" aria-hidden="true"><span style={{ width: `${Math.max(6, (100 * Math.max(0, x.score)) / top)}%` }} /></div>
          {!!x.why.length && <ul className="why">{x.why.map((w) => <li key={w}>{w[0].toUpperCase() + w.slice(1)}.</li>)}</ul>}
        </li>
      ))}
    </ol>
  );
}

function Windows({ kind, ws }: { kind: LifeKind; ws: LifeWindow[] }) {
  return (
    <div className="card reveal">
      <h4 className="life-h">{WINDOWS_TITLE[kind]}</h4>
      {ws.length === 0 && <p className="muted">No standout window in the coming years by your planetary periods. The steadier chapters in the timeline below are the ones to use.</p>}
      <ul className="windows">
        {ws.map((w) => (
          <li key={w.start}>
            <div className="w-when">
              <b>{w.open_now ? "Now" : dmy(w.start)} – {dmy(w.end)}</b>
              <small className="muted">age {w.age}</small>
            </div>
            <div className="w-tags">
              {w.items.map((i) => <span key={i.kind} className={`fit s-${cls(i.strength)}`}>{i.label} · {i.strength}</span>)}
            </div>
            <p>{w.why ?? w.text}</p>
          </li>
        ))}
      </ul>
      <p className="muted w-foot">Windows are the planetary sub-periods (weeks to a few months) when your chart switches a matter on. Act inside them for the best odds; nothing is guaranteed.</p>
    </div>
  );
}

function Timeline({ kind, rows }: { kind: LifeKind; rows: LifeReading["timeline"] }) {
  return (
    <div className="card reveal">
      <h4 className="life-h">{TIMELINE_TITLE[kind]}</h4>
      <ol className="chapters">
        {rows.map((t) => (
          <li key={t.start} className={`r-${t.rating}`}>
            <div className="c-when"><b>{my(t.start)} – {my(t.end)}</b><span className={`fit r-${t.rating}`}>{t.label}</span></div>
            <p>{t.text}</p>
            <small className="muted">{t.lords} periods</small>
          </li>
        ))}
      </ol>
    </div>
  );
}

/** Older servers send no life readings: the basic reading is computed in the browser. */
function ClientLifeArea({ data, kind, paid }: { data: Blueprint; kind: "career" | "love"; paid: boolean }) {
  const r = useMemo(() => (kind === "career" ? careerReading(data) : loveReading(data)), [data, kind]);
  return (
    <div className="life">
      <div className={`card reveal life-hero ${kind}`}>
        <span className="life-icon" aria-hidden="true">{ICON[kind]}</span>
        <div>
          <span className="eyebrow">{EYEBROW[kind]}</span>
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
          <Locked what={LOCKED_WHAT[kind]} />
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
