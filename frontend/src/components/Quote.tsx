import { useEffect, useState } from "react";

const QUOTES: [string, string][] = [
  ["The cosmos is within us. We are made of star-stuff.", "Carl Sagan"],
  ["We are all in the gutter, but some of us are looking at the stars.", "Oscar Wilde"],
  ["For my part I know nothing with any certainty, but the sight of the stars makes me dream.", "Vincent van Gogh"],
  ["Keep your eyes on the stars, and your feet on the ground.", "Theodore Roosevelt"],
  ["You have a right to your actions, but never to the fruits of your actions.", "Bhagavad Gita 2.47"],
  ["As above, so below.", "The Emerald Tablet (Hermetic tradition)"],
  ["Yatha pinde tatha brahmande: as is the body, so is the cosmos.", "Yajurveda tradition"],
  ["We are born at a given moment, in a given place, and like vintage years of wine we have the qualities of the year and of the season in which we are born.", "Carl Jung"],
  ["Astrology represents the summation of all the psychological knowledge of antiquity.", "Carl Jung"],
];

/** A rotating astrology quote for the end of the page. */
export function Quote() {
  const [i, setI] = useState(() => Math.floor(Math.random() * QUOTES.length));
  useEffect(() => {
    const t = setInterval(() => setI((x) => (x + 1) % QUOTES.length), 12000);
    return () => clearInterval(t);
  }, []);
  const [q, by] = QUOTES[i];
  return (
    <figure className="quote reveal">
      <div key={i} className="quote-in">
        <blockquote>“{q}”</blockquote>
        <figcaption>— {by}</figcaption>
      </div>
      <button className="link" onClick={() => setI((i + 1) % QUOTES.length)} aria-label="Next quote">Next quote ↻</button>
    </figure>
  );
}
