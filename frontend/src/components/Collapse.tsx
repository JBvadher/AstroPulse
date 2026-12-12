import { ReactNode, useState } from "react";

/** Expand/collapse wrapper used for every table. type="button" so it never submits a form it sits in. */
export function Collapse({ label, summary, children, open: start = false }: { label: string; summary?: ReactNode; children: ReactNode; open?: boolean }) {
  const [open, setOpen] = useState(start);
  return (
    <div className={`collapse ${open ? "open" : ""}`}>
      <button type="button" className="collapse-btn" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="chev" aria-hidden="true">▸</span>
        <span>{open ? "Hide" : "Show"} {label}</span>
        {summary && !open && <small className="muted">{summary}</small>}
      </button>
      {open && <div className="collapse-body">{children}</div>}
    </div>
  );
}
