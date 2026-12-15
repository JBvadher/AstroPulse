import { ReactNode, useMemo, useState } from "react";
import { LOSHU_LAYOUT, LOSHU_MEANING, NUMBER_INFO, loShu } from "../lib/numerology";
import {
  KUA_DIRS, Num, PLANET, PYTH, Profile, Rel, chaldeanOf, checkNumber, cheiroKey, enemiesOf, fmt, friendsOf, isMaster, kua,
  match, neutralsOf, pair, profile, single, view,
} from "../lib/numero";
import {
  BALANCE, BRIDGE, CAP, CHALLENGE, CORNER, CYCLE_TEXT, DEBT, DIR_NAME, HARMONY_TEXT, LESSON, PASSION, PLANET_INFO, PLANE_TEXT,
  VOWEL, YEAR, cheiro, numText, subconsciousText,
} from "../lib/numeroText";
import { Locked } from "./Plans";
import { MULANK, MULANK_DAYS, dayFlavour, mulankWorking, yearForMulank } from "../lib/mulank";

type Sec = "core" | "time" | "name" | "loshu" | "match";
const SECS: { id: Sec; label: string; icon: string }[] = [
  { id: "core", label: "Core numbers", icon: "✦" },
  { id: "time", label: "Life timeline", icon: "⏳" },
  { id: "name", label: "Name secrets", icon: "🔤" },
  { id: "loshu", label: "Lo Shu & Kua", icon: "▦" },
  { id: "match", label: "Match & check", icon: "💞" },
];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const plain = (t: string) => t.replace(/ \(master number\)$/, "");
const ord = (n: number) => `${n}${[11, 12, 13].includes(n % 100) ? "th" : ["th", "st", "nd", "rd"][n % 10] ?? "th"}`;
const planetOf = (n: number) => PLANET[single(n)];
const lc = (t: string) => t.charAt(0).toLowerCase() + t.slice(1);
const REL_WORD: Record<Rel, string> = { friend: "a friend", neutral: "neutral", enemy: "at odds" };

/** The numerology tab: everything shows straight away, in five sections. Plus and Pro see every section in full. */
export function Numerology({ date, name, paid }: { date: string; name?: string | null; paid: boolean }) {
  const [nm, setNm] = useState(name ?? "");
  const [sec, setSec] = useState<Sec>("core");
  const p = useMemo(() => profile(date, nm), [date, nm]);
  const jump = (s: Sec, id?: string) => {
    setSec(s);
    if (id) setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "center" }), 80);
  };
  return (
    <div className="nm">
      <Hero p={p} onJump={jump} />
      <div className="nm-secs" role="tablist" aria-label="Numerology sections">
        {SECS.map((s) => (
          <button key={s.id} role="tab" aria-selected={sec === s.id} className={sec === s.id ? "on" : ""} onClick={() => setSec(s.id)}>
            <span aria-hidden="true">{s.icon}</span> {s.label}
          </button>
        ))}
      </div>
      {sec === "core" && <Core p={p} paid={paid} />}
      {sec === "time" && <Timeline p={p} paid={paid} />}
      {sec === "name" && <NameSecrets p={p} paid={paid} nm={nm} setNm={setNm} />}
      {sec === "loshu" && <div className="card reveal nm-card"><LoShu date={date} /><Kua date={date} /></div>}
      {sec === "match" && <MatchCheck p={p} paid={paid} />}
      <p className="muted nm-foot">Numerology describes tendencies and timing; it doesn't decide your future. Methods: Pythagorean core numbers and cycles, Cheiro's Chaldean name numbers, and the Indian planetary rulers of 1 to 9.</p>
    </div>
  );
}
export default Numerology;

// ------------------------------------------------------------------ hero
function Hero({ p, onJump }: { p: Profile; onJump: (s: Sec, id?: string) => void }) {
  const lp = numText(p.lifePath.value);
  const n = p.name;
  const orbs: { k: string; v: Num | number; id: string; sec: Sec }[] = [
    { k: "Life Path", v: p.lifePath, id: "nm-lp", sec: "core" },
    ...(n ? [
      { k: "Expression", v: n.expression, id: "nm-exp", sec: "core" as Sec },
      ...(n.soul ? [{ k: "Soul Urge", v: n.soul, id: "nm-soul", sec: "core" as Sec }] : []),
      ...(n.personality ? [{ k: "Personality", v: n.personality, id: "nm-pers", sec: "core" as Sec }] : []),
    ] : []),
    { k: "Birthday", v: p.birthday, id: "nm-bday", sec: "core" },
    { k: "Mulank", v: p.mulank, id: "nm-indian", sec: "core" },
    { k: "Bhagyank", v: p.bhagyank, id: "nm-indian", sec: "core" },
    { k: `Year ${p.today.getFullYear()}`, v: p.personalYear.value, id: "nm-now", sec: "time" },
  ];
  return (
    <div className="card reveal nm-hero">
      <span className="eyebrow">Your numerology</span>
      <h3>Life Path {fmt(p.lifePath)}: {lp.title}</h3>
      <p className="nm-sig">
        {n ? <>At your core you are <b>{plain(lp.title)}</b>. You express it as <b>{plain(numText(n.expression.value).title)}</b> (Expression {n.expression.value}){n.soul && <>, and your heart is <b>{plain(numText(n.soul.value).title).replace(/^The /, "the ")}</b> (Soul Urge {n.soul.value})</>}.</>
          : <>At your core you are <b>{plain(lp.title)}</b>. Add your full birth name in Name secrets to see how you express it, what your heart wants and how others see you.</>}
      </p>
      <div className="nm-orbs">
        {orbs.map((o, i) => {
          const v = typeof o.v === "number" ? o.v : o.v.value;
          return (
            <button key={o.k} className={`nm-orb ${isMaster(v) ? "master" : ""}`} style={{ animationDelay: `${0.08 * i}s` }} onClick={() => onJump(o.sec, o.id)}>
              <b>{v}</b><small>{o.k}</small>
            </button>
          );
        })}
      </div>
      {p.debts.length > 0 && <p className="nm-debt-line">Karmic debt {[...new Set(p.debts.map((d) => d.n))].join(" and ")} in your chart. <button className="link" onClick={() => onJump("core", "nm-debt")}>What it means</button></p>}
    </div>
  );
}

// ------------------------------------------------------------------ core numbers
function Big({ n, label, sub }: { n: Num | number; label: string; sub?: string }) {
  const num = typeof n === "number" ? { value: n, compound: n } as Num : n;
  return (
    <div className={`nm-big ${isMaster(num.value) ? "master" : ""}`}>
      <b>{num.value}</b>
      <span>{label}</span>
      {num.compound !== num.value && <small>{fmt(num)}</small>}
      {sub && <small>{sub}</small>}
    </div>
  );
}

function Chips({ items, tone = "" }: { items: string[]; tone?: string }) {
  return <div className={`nm-chips ${tone}`}>{items.map((x) => <span key={x}>{x}</span>)}</div>;
}

function NumberCard({ id, n, label, what, body, calc, full = true }: { id: string; n: Num | number; label: string; what: string; body: ReactNode; calc?: string; full?: boolean }) {
  const v = typeof n === "number" ? n : n.value;
  const t = numText(v);
  return (
    <div id={id} className={`card reveal nm-card nm-num ${full ? "" : "slim"}`}>
      <Big n={n} label={label} />
      <div className="nm-num-body">
        <span className="nm-what">{what}</span>
        <h4>{t.title}</h4>
        {body}
        {calc && <details className="nm-calc"><summary>How it's calculated</summary><p>{calc}</p></details>}
      </div>
    </div>
  );
}

function Core({ p, paid }: { p: Profile; paid: boolean }) {
  const lp = numText(p.lifePath.value);
  const n = p.name;
  const yr = String(p.y);
  return (
    <div className="nm-sec">
      <NumberCard id="nm-lp" n={p.lifePath} label="Life Path" what="Your life's main road, from your full date of birth"
        calc={`Month ${p.m} → ${p.lpParts.month}, day ${p.d} → ${p.lpParts.day}, year ${yr} → ${p.lpParts.year}. ${p.lpParts.month} + ${p.lpParts.day} + ${p.lpParts.year} = ${p.lifePath.chain.join(" → ")}. Master numbers 11, 22 and 33 are kept.`}
        body={<>
          <p>{lp.core}</p>
          <div className="nm-two">
            <div><h5>Your gifts</h5><Chips items={lp.gifts} tone="good" /></div>
            <div><h5>Watch out for</h5><Chips items={lp.shadow} tone="warn" /></div>
          </div>
          <h5>Work that fits you</h5><Chips items={lp.work} />
          <p><b>In love:</b> {lp.love}</p>
          <p className="nm-lesson">Life lesson: {lp.lesson}</p>
        </>} />

      {n ? <>
        <NumberCard id="nm-exp" n={n.expression} label="Expression" what="Also called Destiny: your talents, from every letter of your full name"
          calc={`Each name is added letter by letter (A J S = 1, B K T = 2, C L U = 3, D M V = 4, E N W = 5, F O X = 6, G P Y = 7, H Q Z = 8, I R = 9), reduced on its own, then the names are added: ${n.parts.map((w) => `${w} ${sumOf(w)}`).join(", ")} → ${n.expression.chain.join(" → ")}.`}
          body={<><p>{numText(n.expression.value).talent}</p><h5>Where it shines</h5><Chips items={numText(n.expression.value).work} /></>} />
        {n.soul && <NumberCard id="nm-soul" n={n.soul} label="Soul Urge" what="Heart's desire: what you really want, from the vowels of your name"
          calc={`Vowels only (A, E, I, O, U, and Y when no vowel stands next to it): ${n.soul.chain.join(" → ")}.`}
          body={<p>{numText(n.soul.value).soul}</p>} />}
        {n.personality && <NumberCard id="nm-pers" n={n.personality} label="Personality" what="The face you show: how others see you, from the consonants"
          calc={`Consonants only: ${n.personality.chain.join(" → ")}.`}
          body={<p>{numText(n.personality.value).outer}</p>} />}
        <NumberCard id="nm-mat" n={n.maturity} label="Maturity" what="What you grow into from your late thirties onward (Life Path + Expression)"
          calc={`${p.lifePath.value} + ${n.expression.value} = ${n.maturity.chain.join(" → ")}.`}
          body={<p>From your late thirties onward you grow into <b>{plain(numText(n.maturity.value).title).replace(/^The /, "the ")}</b>. {numText(n.maturity.value).talent} The older you get, the more this becomes your natural way.</p>} />
      </> : <div className="card reveal nm-card nm-ask"><b>Your name holds four more numbers.</b> Add your full name as on your birth certificate in <b>Name secrets</b> to see your Expression, Soul Urge, Personality and Maturity numbers.</div>}

      <NumberCard id="nm-bday" n={p.birthday} label="Birthday" what={`Born on the ${ord(p.d)}: a gift you carry all your life`} full={false}
        body={<p>Your birthday gives you {numText(p.birthday.value).birthday}. Two strengths come naturally: {numText(p.birthday.value).gifts.slice(0, 2).map(lc).join(", and ")}.</p>} />
      <NumberCard id="nm-att" n={p.attitude} label="Attitude" what="First impressions: how you come across when people meet you (month + day)" full={false}
        calc={`${p.m} + ${p.d} = ${p.attitude.chain.join(" → ")}.`}
        body={<p>{numText(p.attitude.value).outer}</p>} />

      {p.debts.length > 0 && (
        <div id="nm-debt" className="card reveal nm-card nm-debt">
          <h4>Karmic debt</h4>
          <p className="muted">Numbers 13, 14, 16 and 19 are read as lessons carried over. They show up as recurring tests that ease once the lesson is learned.</p>
          {[...new Map(p.debts.map((d) => [d.n, d])).values()].map((d) => (
            <div key={d.n} className="nm-debt-row">
              <b>{DEBT[d.n].title}</b> <span className="pill">in your {p.debts.filter((x) => x.n === d.n).map((x) => x.where).join(" and ")}</span>
              <p>{DEBT[d.n].text} {DEBT[d.n].way}</p>
            </div>
          ))}
        </div>
      )}

      <Indian p={p} paid={paid} />
      <MulankDeep p={p} paid={paid} />
    </div>
  );
}
const sumOf = (w: string) => w.split("").reduce((a, c) => a + PYTH[c], 0);

const PAIR_TEXT = {
  good: "support each other: effort tends to flow in the direction life is taking you.",
  ok: "neither help nor block each other, so your own choices tip the balance.",
  bad: "pull in different directions, a classic source of inner conflict: you may want one thing while life keeps steering you toward another. Numerologists often balance it with a name number friendly to both.",
};

function Indian({ p, paid }: { p: Profile; paid: boolean }) {
  const mul = NUMBER_INFO[p.mulank], bha = NUMBER_INFO[p.bhagyank];
  const pr = pair(p.mulank, p.bhagyank);
  const ch = p.name ? p.name.chaldean : null;
  const planet = planetOf(p.mulank);
  const gem = PLANET_INFO[planet];
  return (
    <div id="nm-indian" className="card reveal nm-card nm-indian">
      <span className="eyebrow">Indian numerology</span>
      <div className="nm-trio">
        <Big n={p.mulank} label="Mulank" sub={mul.planet} />
        <Big n={p.bhagyank} label="Bhagyank" sub={bha.planet} />
        {ch && <Big n={ch.root} label="Name number" sub={`${ch.compound} · ${planetOf(ch.root)}`} />}
      </div>
      <p><b>Mulank {p.mulank} ({mul.planet})</b> is how you see yourself and how you behave day to day: {mul.keywords}. {mul.gift}</p>
      <p><b>Bhagyank {p.bhagyank} ({bha.planet})</b> is where life steers you: {bha.keywords}.</p>
      <p className={`nm-rel ${pr.tone}`}><b>{pr.label}:</b> {mul.planet} and {bha.planet} {p.mulank === p.bhagyank ? "are the same planet, so who you are and where you're going are one story." : PAIR_TEXT[pr.tone]}</p>
      {ch && <p><b>Name number {ch.root}</b> ({planetOf(ch.root)}, Chaldean total {ch.compound}) is {REL_WORD[view(p.mulank, ch.root)]} to your Mulank and {REL_WORD[view(p.bhagyank, ch.root)]} to your Bhagyank.</p>}
      <div className="lucky">
        <span>Lucky days <b>{mul.days}</b></span>
        <span>Colours <b>{mul.colours}</b></span>
        <span>Friendly numbers <b>{friendsOf(p.mulank).join(", ")}</b></span>
        <span>Neutral <b>{neutralsOf(p.mulank).join(", ") || "none"}</b></span>
        <span>Challenging <b>{enemiesOf(p.mulank).join(", ") || "none"}</b></span>
      </div>
      {paid ? (
        <div className="nm-gem">
          <h5>Your planet's remedies ({planet})</h5>
          <ul>
            <li><b>Gemstone:</b> {gem.gem}{gem.strong ? ". This is a strong stone: wear it only after an astrologer checks your whole chart." : "."}</li>
            <li><b>Metal:</b> {gem.metal}</li>
            <li><b>Mantra:</b> {gem.mantra} (108 times, on {mul.days.split(",")[0]}s)</li>
            <li><b>Habit:</b> {gem.habit}</li>
          </ul>
          <p className="muted small-note">Friendships follow the classical planetary friendships, with Rahu read like Saturn and Ketu like Mars. Remedies are traditional practices and don't replace medical, legal or financial advice.</p>
        </div>
      ) : <Locked what="Your gemstone, metal, mantra and daily habit for your ruling planet" />}
    </div>
  );
}

// ------------------------------------------------------------------ Mulank in depth (AP-17)
function MulankDeep({ p, paid }: { p: Profile; paid: boolean }) {
  const t = MULANK[p.mulank];
  const flavour = dayFlavour(p.d);
  const list = (title: string, items: string[]) => <><h5>{title}</h5><ul className="nm-list">{items.map((x) => <li key={x}>{x}</li>)}</ul></>;
  return (
    <div id="nm-mulank" className="card reveal nm-card nm-mulank">
      <span className="eyebrow">Mulank {p.mulank} in depth</span>
      <h4>{t.essence}</h4>
      <p className="muted small-note">
        How it is worked out: your birth day {mulankWorking(p.d)}. Everyone born on the {MULANK_DAYS[p.mulank].map(ord).join(", ")} of any month
        has Mulank {p.mulank}. In this (Indian, Chaldean) school the Mulank is always one digit, so 11 and 22 are not kept as
        master numbers here. Its ruling planet, {t.planet}, is numerology's convention, not where {t.planet} sits in your birth chart.
      </p>
      {flavour && <p>{flavour}</p>}
      {list("Strengths", t.strengths)}
      {list("Challenges to watch", t.challenges)}
      {paid ? <>
        {list("At work", t.work)}
        {list("Money habits", t.money)}
        {list("In relationships", t.relationships)}
        {list("Everyday habits that suit you", t.habits)}
        <h5>This year for a Mulank {p.mulank}</h5>
        <p>{yearForMulank(p.mulank, p.personalYear.value)} <span className="muted">(Personal year {p.personalYear.value} in {p.today.getFullYear()}.)</span></p>
        {list("Questions to reflect on", t.reflect)}
        {t.myth && <p className="muted small-note">{t.myth}</p>}
      </> : <Locked what={`Mulank ${p.mulank} at work, with money, in relationships, daily habits, this year's cycle and reflection questions`} />}
      <p className="muted small-note">These are traditional tendencies to reflect on, not fixed traits or predictions. Numerology is a separate system from your astrology chart, and nothing here replaces professional advice.</p>
    </div>
  );
}

// ------------------------------------------------------------------ timeline
function Timeline({ p, paid }: { p: Profile; paid: boolean }) {
  const cy = p.today.getFullYear(), cm = p.today.getMonth() + 1;
  const py = YEAR[p.personalYear.value];
  const [pick, setPick] = useState(cy);
  const cell = p.years.find((y) => y.year === pick) ?? p.years[1];
  const cur = p.pinnacles.find((x) => p.age >= x.from && (x.to === null || p.age < x.to)) ?? p.pinnacles[3];
  const curCycle = p.cycles.find((c) => cy >= c.fromYear && (c.toYear === null || cy < c.toYear)) ?? p.cycles[2];
  const now = p.years.find((y) => y.year === cy);
  return (
    <div className="nm-sec">
      <div id="nm-now" className="card reveal nm-card nm-now">
        <span className="eyebrow">Right now</span>
        <div className="nm-trio">
          <Big n={p.personalYear} label={`Personal year ${cy}`} />
          {paid && <Big n={p.personalMonth} label={`${MONTHS[cm - 1]} month`} />}
          {paid && <Big n={p.personalDay} label="Today" />}
        </div>
        <h4>{py.theme}</h4>
        <p>{py.text}</p>
        {paid && <>
          <div className="nm-two">
            <div><h5>Do this year</h5><Chips items={py.do} tone="good" /></div>
            <div><h5>Avoid</h5><Chips items={py.avoid} tone="warn" /></div>
          </div>
          <p><b>This month ({MONTHS[cm - 1]}, personal month {p.personalMonth}):</b> {numText(p.personalMonth).month} <b>Today (personal day {p.personalDay}):</b> {numText(p.personalDay).day}</p>
          <p className="muted">The world is in a universal {p.universalYear} year ({YEAR[p.universalYear].theme.toLowerCase()}). Your personal year is {p.personalYear.value === p.universalYear ? "in step with it, so the tide is with you" : "on its own rhythm; follow yours"}.</p>
        </>}
      </div>

      {!paid ? (
        <div className="card reveal nm-card">
          <h4>Your full life timeline also covers</h4>
          <ul className="teaser">
            <li>Your 9-year forecast, year by year</li>
            <li>A month-by-month guide for {cy}, and today's personal day</li>
            <li>The four Pinnacles of your life with exact ages: you are in Pinnacle {cur.n} now</li>
            <li>The Challenge of each period, and your main lifelong challenge</li>
            <li>Your three life cycles: you are in the {curCycle.name} cycle</li>
            {p.name && <li>The Essence and transit letters of each coming year</li>}
          </ul>
          <Locked what="Your 9-year forecast, monthly guide, Pinnacles, Challenges, life cycles and yearly Essence" />
        </div>
      ) : <>
        <div className="card reveal nm-card">
          <h4>Your 9-year forecast</h4>
          <p className="muted">Personal years run January to December and repeat every nine years. Tap a year.</p>
          <div className="nm-years">
            {p.years.map((y) => (
              <button key={y.year} className={`${y.year === cy ? "now" : ""} ${y.year === pick ? "pick" : ""}`} onClick={() => setPick(y.year)}>
                <small>{y.year}</small><b>{y.py}</b><span>{YEAR[y.py].theme.split(" and ")[0]}</span>
                {y.essence && <i title="Essence">E {y.essence.value}</i>}
              </button>
            ))}
          </div>
          <div className="nm-year-detail">
            <b>{cell.year}: personal year {cell.py}, {YEAR[cell.py].theme.toLowerCase()}.</b> {YEAR[cell.py].text}
            {cell.essence && cell.letters && <p className="muted">Essence {fmt(cell.essence)} ({plain(numText(cell.essence.value).title)}), from the transit letters {cell.letters.join(" + ")}: {numText(cell.essence.value).phase}</p>}
          </div>
        </div>

        <div className="card reveal nm-card">
          <h4>{cy}, month by month</h4>
          <div className="nm-months">
            {p.months.map((x) => (
              <div key={x.month} className={x.month === cm ? "now" : ""}>
                <small>{MONTHS[x.month - 1]}</small><b>{x.pm}</b><span>{numText(x.pm).month}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="card reveal nm-card">
          <h4>The four Pinnacles of your life</h4>
          <p className="muted">Pinnacles are the big chapters of life, each with its own opportunity, and each paired with a Challenge to master. Your first ends at age {p.pinnacles[0].to} (36 minus your Life Path).</p>
          <div className="nm-pins">
            {p.pinnacles.map((x) => {
              const here = x === cur;
              return (
                <div key={x.n} className={`nm-pin ${here ? "here" : ""}`}>
                  <div className="nm-pin-age">
                    <b>Age {x.from}{x.to === null ? "+" : `–${x.to}`}</b>
                    <small>{x.fromYear}{x.toYear === null ? " onward" : `–${x.toYear}`}</small>
                    {here && <span className="nm-here">You are here</span>}
                  </div>
                  <div>
                    <p><b>Pinnacle {x.n}: {fmt(x.num)}, {plain(numText(x.num.value).title)}.</b> {numText(x.num.value).phase}</p>
                    <p className="muted"><b>Challenge {x.challenge}{x.n === 3 ? " (your main, lifelong challenge)" : ""}: {CHALLENGE[x.challenge].title}.</b> {CHALLENGE[x.challenge].text}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="card reveal nm-card">
          <h4>Your three life cycles</h4>
          <div className="nm-pins">
            {p.cycles.map((c) => {
              const here = c === curCycle;
              return (
                <div key={c.name} className={`nm-pin ${here ? "here" : ""}`}>
                  <div className="nm-pin-age">
                    <b>{c.fromYear}{c.toYear === null ? " onward" : `–${c.toYear}`}</b>
                    <small>{c.name} cycle</small>
                    {here && <span className="nm-here">You are here</span>}
                  </div>
                  <div>
                    <p><b>{fmt(c.num)}, {plain(numText(c.num.value).title)}.</b> {CYCLE_TEXT[c.name]} {numText(c.num.value).phase}</p>
                  </div>
                </div>
              );
            })}
          </div>
          <p className="muted small-note">The first cycle ends with the first personal year 1 on or after your 27th birthday; the second lasts 27 years.</p>
        </div>
        {now?.essence && now.letters && (
          <div className="card reveal nm-card">
            <h4>This year's Essence: {fmt(now.essence)}</h4>
            <p>Each letter of your name rules for as many years as its value: your first name sets the physical tone, middle names the mental, your last name the spiritual. This year the letters <b>{now.letters.join(", ")}</b> are active, adding up to Essence <b>{now.essence.value}</b>: {numText(now.essence.value).phase}</p>
          </div>
        )}
      </>}
    </div>
  );
}

// ------------------------------------------------------------------ name secrets
const TONE_LABEL = { lucky: "Fortunate", mixed: "Mixed", caution: "Caution" };

function CheiroLine({ total, label }: { total: number; label: string }) {
  const key = cheiroKey(total);
  const c = key >= 10 ? cheiro(key) : null;
  return (
    <div className="nm-cheiro">
      <div className={`nm-big small ${c ? `t-${c.tone}` : ""}`}><b>{key >= 10 ? key : single(total)}</b><span>{label}</span>{total !== key && <small>from {total}</small>}</div>
      <div>
        {c ? <><b>{c.name}</b> <span className={`nm-tone t-${c.tone}`}>{TONE_LABEL[c.tone]}</span><p>{c.text}</p></>
          : <><b>{plain(numText(single(total)).title)}</b><p>Your name reduces to {single(total)}, ruled by {planetOf(total)}: {NUMBER_INFO[single(total)].keywords}.</p></>}
      </div>
    </div>
  );
}

function NameSecrets({ p, paid, nm, setNm }: { p: Profile; paid: boolean; nm: string; setNm: (v: string) => void }) {
  const n = p.name;
  const lucky = friendsOf(p.mulank).filter((x) => friendsOf(p.bhagyank).includes(x));
  const goodNames = lucky.length ? lucky : friendsOf(p.mulank);
  const suits = lucky.length ? `your Mulank ${p.mulank} and Bhagyank ${p.bhagyank}` : `your Mulank ${p.mulank} (your Mulank and Bhagyank share no friendly number, so the Mulank leads)`;
  return (
    <div className="nm-sec">
      <div className="card reveal nm-card">
        <label className="nm-namebox">
          <span>Name used for these numbers</span>
          <input value={nm} onChange={(e) => setNm(e.target.value)} placeholder="Full name, as on your birth certificate" maxLength={80} />
        </label>
        <p className="muted small-note">Use your full birth name for the Pythagorean numbers. Cheiro read the Chaldean number from the name you are known by: try both. Changes here aren't saved.</p>
        {n ? <>
          <h4>Your name's vibration (Chaldean)</h4>
          <CheiroLine total={n.chaldean.compound} label="Full name" />
          {n.parts.length > 1 && <CheiroLine total={n.chaldean.first.compound} label="First name" />}
          <p className="nm-rel ok">Name numbers that suit {suits}: <b>{goodNames.join(", ")}</b>. Your name adds up to {n.chaldean.root}, which is {goodNames.includes(n.chaldean.root) ? "already one of them" : "not one of them; a small spelling change can fix that if you wish"}.</p>
        </> : <p>Type your name above to reveal its numbers.</p>}
      </div>

      {n && (paid ? <>
        <SpellingTester p={p} goodNames={goodNames} />
        <div className="card reveal nm-card">
          <h4>Inclusion chart: the numbers inside your name</h4>
          <div className="nm-incl-row">
            <div className="nm-incl">
              {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((x) => (
                <div key={x} className={`${n.counts[x] === 0 ? "zero" : ""} ${n.passion.includes(x) ? "top" : ""}`}>
                  <small>{x}s</small><b>{n.counts[x]}</b>
                </div>
              ))}
            </div>
            <div>
              {n.passion.length > 0 && <p><b>Hidden passion {n.passion.join(" and ")}:</b> {n.passion.map((x) => PASSION[x]).join("; ")}. It's the number that appears most in your name, a talent you keep returning to.</p>}
              <p><b>Karmic lessons {n.lessons.length ? n.lessons.join(", ") : ": none"}.</b> {n.lessons.length ? "Numbers missing from your name are skills life asks you to build:" : "Every number appears in your name, a well-rounded set of tools."}</p>
              {n.lessons.length > 0 && <ul className="nm-list">{n.lessons.map((x) => <li key={x}><b>{x}:</b> {LESSON[x]}</li>)}</ul>}
              <p><b>Subconscious self {n.subconscious}:</b> {subconsciousText(n.subconscious)}</p>
            </div>
          </div>
        </div>

        <div className="card reveal nm-card">
          <h4>Planes of expression: how you take in the world</h4>
          <div className="nm-planes">
            {(["physical", "mental", "emotional", "intuitive"] as const).map((k) => {
              const max = Math.max(...Object.values(n.planes.counts));
              const c = n.planes.counts[k];
              return (
                <div key={k} className={c === max ? "top" : ""}>
                  <span>{PLANE_TEXT[k].label}</span>
                  <div className="nm-bar"><i style={{ width: `${Math.round((c / Math.max(1, max)) * 100)}%` }} /></div>
                  <b>{c} letter{c === 1 ? "" : "s"}</b>
                </div>
              );
            })}
          </div>
          {(() => {
            const order = (["physical", "mental", "emotional", "intuitive"] as const).slice().sort((a, b) => n.planes.counts[b] - n.planes.counts[a]);
            return <p><b>Strongest: {PLANE_TEXT[order[0]].label}.</b> {PLANE_TEXT[order[0]].strong} <b>Quietest: {PLANE_TEXT[order[3]].label}.</b> {PLANE_TEXT[order[3]].weak}</p>;
          })()}
          <p className="muted">Letter types: {n.planes.creative} creative, {n.planes.vacillating} wavering, {n.planes.grounded} grounded. {n.planes.creative >= n.planes.grounded ? "Ideas come easily; grounding them takes effort." : "You are practical; let yourself imagine more."}</p>
        </div>

        <div className="card reveal nm-card">
          <h4>Little secrets in your name</h4>
          <ul className="nm-list">
            <li><b>Cornerstone {n.cornerstone} ({PYTH[n.cornerstone]}):</b> the first letter of your name shows how you approach new things: {CORNER[PYTH[n.cornerstone]]}.</li>
            <li><b>Capstone {n.capstone} ({PYTH[n.capstone]}):</b> the last letter of your first name shows how you finish things: {CAP[PYTH[n.capstone]]}.</li>
            {n.firstVowel && <li><b>First vowel {n.firstVowel} ({PYTH[n.firstVowel]}):</b> your first, instinctive inner reaction is {VOWEL[PYTH[n.firstVowel]]}.</li>}
            <li><b>Balance number {n.balance}:</b> from your initials, how you handle trouble. {BALANCE[n.balance]}</li>
            <li><b>Life Path to Expression bridge {n.bridges.lifeExpression}:</b> {BRIDGE[n.bridges.lifeExpression]}</li>
            {n.bridges.soulPersonality !== undefined && <li><b>Heart to Personality bridge {n.bridges.soulPersonality}:</b> {BRIDGE[n.bridges.soulPersonality]}</li>}
          </ul>
        </div>
      </> : (
        <div className="card reveal nm-card">
          <h4>Your name also reveals</h4>
          <ul className="teaser">
            <li>A spelling tester: try any spelling and see its number instantly</li>
            <li>Your Hidden Passion and Karmic Lessons ({n.lessons.length} missing number{n.lessons.length === 1 ? "" : "s"} in your name)</li>
            <li>Planes of expression: whether you live through body, mind, heart or intuition</li>
            <li>Cornerstone, Capstone, Balance and Bridge numbers</li>
          </ul>
          <Locked what="The full name reading with a spelling tester, Hidden Passion, Karmic Lessons, Planes of Expression and more" />
        </div>
      ))}
    </div>
  );
}

function SpellingTester({ p, goodNames }: { p: Profile; goodNames: number[] }) {
  const [s, setS] = useState("");
  const c = s.trim() ? chaldeanOf(s) : null;
  return (
    <div className="card reveal nm-card">
      <h4>Spelling tester</h4>
      <p className="muted">Thinking of a new spelling, a business name or a baby name? Type it to see its Chaldean number and how it sits with your numbers.</p>
      <input className="nm-input" value={s} onChange={(e) => setS(e.target.value)} placeholder="Type a name or spelling" maxLength={80} />
      {c && c.compound > 0 && <>
        <CheiroLine total={c.compound} label="This spelling" />
        <p className={`nm-rel ${goodNames.includes(c.root) ? "good" : "ok"}`}>
          It adds up to <b>{c.root}</b> ({planetOf(c.root)}): {REL_WORD[view(p.mulank, c.root)]} to your Mulank and {REL_WORD[view(p.bhagyank, c.root)]} to your Bhagyank.
          {goodNames.includes(c.root) ? " A good fit for you." : ` Spellings that add up to ${goodNames.join(", ")} suit you best.`}
        </p>
      </>}
    </div>
  );
}

// ------------------------------------------------------------------ match and check
function MatchCheck({ p, paid }: { p: Profile; paid: boolean }) {
  if (!paid) return (
    <div className="nm-sec">
      <div className="card reveal nm-card">
        <h4>Two tools for real-life decisions</h4>
        <ul className="teaser">
          <li><b>Compatibility:</b> enter a partner's, friend's or business partner's birth date (and name) for a harmony score that compares Life Paths, Mulanks the Graha Maitri way, Bhagyanks and Soul Urges</li>
          <li><b>Number checker:</b> is your mobile, house or car number lucky for you? See its total, Cheiro meaning, and how its ruling planet treats your Mulank {p.mulank} and Bhagyank {p.bhagyank}</li>
        </ul>
        <Locked what="Compatibility and the lucky-number checker" />
      </div>
    </div>
  );
  return <div className="nm-sec"><Compat p={p} /><Checker p={p} /></div>;
}

function Compat({ p }: { p: Profile }) {
  const [d, setD] = useState("");
  const [nm, setNm] = useState("");
  const valid = /^\d{4}-\d{2}-\d{2}$/.test(d) && Number(d.slice(0, 4)) > 1900;
  const r = useMemo(() => (valid ? match(p, profile(d, nm || null, p.today)) : null), [p, d, nm, valid]);
  const label = r ? (r.score >= 80 ? "Excellent harmony" : r.score >= 65 ? "Good harmony" : r.score >= 50 ? "Workable, with effort" : "Needs patience and work") : "";
  return (
    <div className="card reveal nm-card">
      <h4>Compatibility</h4>
      <div className="nm-form">
        <label><span>Their date of birth</span><input type="date" value={d} onChange={(e) => setD(e.target.value)} max={new Date().toISOString().slice(0, 10)} /></label>
        <label><span>Their name (optional)</span><input value={nm} onChange={(e) => setNm(e.target.value)} placeholder="Full name" maxLength={80} /></label>
      </div>
      {r && (
        <div className="nm-match">
          <div className="nm-ring" style={{ ["--v" as string]: `${r.score}%` }}><b>{r.score}</b><small>/100</small></div>
          <div>
            <h4>{label}</h4>
            <ul className="nm-list">
              <li><b>Life Paths {r.you.lifePath.value} and {r.them.lifePath.value}:</b> {HARMONY_TEXT[r.lp]}.</li>
              <li><b>Mulank {r.you.mulank} and {r.them.mulank} ({planetOf(r.you.mulank)} and {planetOf(r.them.mulank)}):</b> {r.mulank.label.toLowerCase()}, {r.mulank.score} of 5 in the Graha Maitri way: how you get along day to day.</li>
              <li><b>Bhagyank {r.you.bhagyank} and {r.them.bhagyank}:</b> {r.bhagyank.label.toLowerCase()}, {r.bhagyank.score} of 5: whether your life directions support each other.</li>
              {r.soul && <li><b>Soul Urges {r.you.name!.soul!.value} and {r.them.name!.soul!.value}:</b> {HARMONY_TEXT[r.soul]}, in what your hearts want.</li>}
              <li><b>This year:</b> your personal years are {r.you.personalYear.value} and {r.them.personalYear.value}, {HARMONY_TEXT[r.yearSync].split(":")[0]}.</li>
            </ul>
            {!r.soul && <p className="muted small-note">Add both full names for the Soul Urge comparison.</p>}
          </div>
        </div>
      )}
      <p className="muted small-note">A numerology match is a lens, not a verdict: for marriage, a full chart comparison matters far more.</p>
    </div>
  );
}

function Checker({ p }: { p: Profile }) {
  const [v, setV] = useState("");
  const missing = useMemo(() => { const g = loShu(p.date); return [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((x) => !g.counts[x]); }, [p.date]);
  const r = checkNumber(v, p, missing);
  const mixed = r && ((r.mulank === "enemy") !== (r.bhagyank === "enemy")) && (r.mulank === "friend" || r.bhagyank === "friend");
  const verdict = !r ? "" : mixed ? "Mixed" : { great: "Very lucky for you", good: "Good for you", neutral: "Neutral", avoid: "Not ideal for you" }[r.verdict];
  const goodTotals = friendsOf(p.mulank).filter((x) => friendsOf(p.bhagyank).includes(x));
  return (
    <div className="card reveal nm-card">
      <h4>Lucky number checker</h4>
      <p className="muted">Mobile, house, flat, car or account number: only the digits count.</p>
      <input className="nm-input" value={v} onChange={(e) => setV(e.target.value)} placeholder="e.g. 98765 43210" maxLength={40} inputMode="text" />
      {r && (
        <div className="nm-check">
          <div className={`nm-big small ${r.verdict === "great" || r.verdict === "good" ? "t-lucky" : r.verdict === "avoid" ? "t-caution" : "t-mixed"}`}><b>{r.root}</b><span>{planetOf(r.root)}</span><small>total {r.total}</small></div>
          <div>
            <b>{verdict}</b>
            <p>Its total {r.total} reduces to {r.root}, ruled by {planetOf(r.root)}: {REL_WORD[r.mulank]} to your Mulank {p.mulank} ({planetOf(p.mulank)}) and {REL_WORD[r.bhagyank]} to your Bhagyank {p.bhagyank} ({planetOf(p.bhagyank)}).
              {r.verdict !== "great" && goodTotals.length > 0 && ` Numbers adding up to ${goodTotals.join(", ")} suit you best.`}</p>
            {r.key >= 10 && <p className="muted">Cheiro's compound {r.key}, {cheiro(r.key).name}: {cheiro(r.key).text}</p>}
            {r.fills.length > 0 && <p className="muted">It also carries {r.fills.join(", ")}, missing from your Lo Shu grid, which many numerologists see as a plus.</p>}
          </div>
        </div>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ Lo Shu and Kua
const CENTER: Record<number, [number, number]> = {};
LOSHU_LAYOUT.forEach((row, r) => row.forEach((n, c) => { CENTER[n] = [50 + c * 100, 50 + r * 100]; }));

function LoShu({ date }: { date: string }) {
  const g = loShu(date);
  const [pick, setPick] = useState<number | null>(null);
  let seq = 0;
  return (
    <div className="loshu-wrap first">
      <h4 className="akv-h">Lo Shu grid</h4>
      <p className="muted">The ancient 3×3 magic square: every row, column and diagonal adds up to 15. Your birth date's digits (plus your Bhagyank{Number(date.slice(8, 10)) > 9 ? " and Mulank" : ""}) light up the numbers you carry. Tap any square.</p>
      <div className="loshu-grid-row">
        <div className="loshu">
          {LOSHU_LAYOUT.flat().map((num) => {
            const c = g.counts[num];
            return (
              <button key={num} className={`ls ${c ? "on" : "off"} ${pick === num ? "pick" : ""}`} onClick={() => setPick(pick === num ? null : num)}>
                <span className="ls-ghost">{num}</span>
                <span className="ls-digits">{Array.from({ length: c }, () => <i key={seq} style={{ animationDelay: `${0.15 + seq++ * 0.12}s` }}>{num}</i>)}</span>
              </button>
            );
          })}
          <svg viewBox="0 0 300 300" className="ls-lines" aria-hidden="true">
            {g.planes.map((pl, i) => {
              const [a, , b] = pl.cells.map((n) => CENTER[n]);
              return <line key={pl.name} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} style={{ animationDelay: `${1.2 + i * 0.25}s` }} />;
            })}
          </svg>
        </div>
        <div className="loshu-text">
          {pick ? (
            <div className="ls-detail">
              <b>{pick}: {LOSHU_MEANING[pick].theme}</b>
              <p>{g.counts[pick] === 0 ? LOSHU_MEANING[pick].miss : g.counts[pick] >= 3 ? LOSHU_MEANING[pick].many : LOSHU_MEANING[pick].have}</p>
              <small className="muted">{g.counts[pick] === 0 ? "Missing in your grid" : `Appears ${g.counts[pick]}× in your grid`}</small>
            </div>
          ) : (
            <>
              {g.planes.length > 0 ? (
                <ul className="planes">{g.planes.map((pl) => <li key={pl.name}><b>{pl.name}</b> ({pl.cells.join("-")}) complete: {pl.text}.</li>)}</ul>
              ) : <p>No complete line yet, which means your strengths are spread out: each number you carry is a separate gift to develop.</p>}
              <p className="muted">Missing: {[1, 2, 3, 4, 5, 6, 7, 8, 9].filter((x) => !g.counts[x]).join(", ") || "none, a rare complete grid"}. Missing numbers are not flaws, just qualities you build through experience.</p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function Kua({ date }: { date: string }) {
  const [sex, setSex] = useState<"m" | "f" | null>(null);
  const k = sex ? kua(date, sex) : null;
  const dirs = k ? KUA_DIRS[k.kua] : null;
  return (
    <div className="loshu-wrap">
      <h4 className="akv-h">Kua number (Feng Shui)</h4>
      <p className="muted">Your Kua number gives your four best directions for sitting, sleeping and working. The traditional formula differs for men and women.</p>
      <div className="nm-seg">
        <button className={sex === "m" ? "on" : ""} onClick={() => setSex("m")}>Male formula</button>
        <button className={sex === "f" ? "on" : ""} onClick={() => setSex("f")}>Female formula</button>
      </div>
      {k && dirs && (
        <div className="nm-kua">
          <div className="nm-big small"><b>{k.kua}</b><span>Kua</span><small>{k.group} group</small></div>
          <ul className="nm-list">
            <li><b>Success and wealth:</b> face {DIR_NAME[dirs.success]}</li>
            <li><b>Health:</b> {DIR_NAME[dirs.health]}</li>
            <li><b>Love and relationships:</b> {DIR_NAME[dirs.love]}</li>
            <li><b>Personal growth and peace:</b> {DIR_NAME[dirs.growth]}</li>
          </ul>
          <p className="muted small-note nm-span">Uses the solar year, which starts around 4 February{k.solarYear !== Number(date.slice(0, 4)) ? `, so your Kua year is ${k.solarYear}` : ""}. {k.group} group people do well facing {k.group === "East" ? "East, South-East, North and South" : "West, North-West, South-West and North-East"}.</p>
        </div>
      )}
    </div>
  );
}
