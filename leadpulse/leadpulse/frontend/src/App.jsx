import { useState, useMemo, useEffect } from "react";
import { BUDGETS, SOURCES, SEED, scoreLead, scoreLeads, tier, TIER_NAME, NEXT } from "./score.js";

function Pulse() {
  return (
    <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">
      <rect width="26" height="26" rx="7" fill="var(--pine)" />
      <path d="M3 14h5l2.5-6 3.5 11 2.5-5H23" fill="none" stroke="var(--on-pine)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function Ring({ score: s, t }) {
  const r = 54, c = 2 * Math.PI * r;
  return (
    <svg className={"ring t-" + t} viewBox="0 0 132 132" role="img" aria-label={`Score ${s} out of 100`}>
      <circle cx="66" cy="66" r={r} fill="none" stroke="var(--line)" strokeWidth="12" />
      <circle className="arc" cx="66" cy="66" r={r} fill="none" stroke="var(--c)" strokeWidth="12" strokeLinecap="round"
        strokeDasharray={c} strokeDashoffset={c * (1 - s / 100)} transform="rotate(-90 66 66)" />
      <text className="rn" x="66" y="78" textAnchor="middle">{s}</text>
    </svg>
  );
}

function Detail({ lead, done, onDone, onBack }) {
  const { score: s, factors } = lead.res;
  const t = tier(s);
  const max = Math.max(...factors.map((f) => Math.abs(f.v))) || 1;
  return (
    <section className={"detail t-" + t}>
      <button className="back" onClick={onBack}>‹ All leads</button>
      <div className="dhead">
        <div>
          <span className="tag">{TIER_NAME[t]} lead</span>
          <h2>{lead.name}</h2>
          <p className="meta">{lead.industry}, budget {lead.budget}, came in through {lead.source.toLowerCase()}</p>
        </div>
        <Ring score={s} t={t} />
      </div>
      <div className="act"><strong>Next step</strong><p>{NEXT[t]}</p></div>
      <h3>What moved this score</h3>
      <ul className="factors">
        {factors.map((f) => (
          <li key={f.n}>
            <span>{f.n}</span>
            <span className="bar"><i className={f.v >= 0 ? "up" : "down"} style={{ width: Math.max(6, (Math.abs(f.v) / max) * 100) + "%" }} /></span>
            <span className="fv">{f.v >= 0 ? "Raises" : "Lowers"}</span>
          </li>
        ))}
      </ul>
      <dl className="facts">
        <div><dt>Days since contact</dt><dd>{lead.days}</dd></div>
        <div><dt>Emails opened</dt><dd>{Math.round(lead.open * 100)}%</dd></div>
        <div><dt>Pages viewed</dt><dd>{lead.pages}</dd></div>
      </dl>
      <div className="btns">
        <button className="btn" disabled={done} onClick={onDone}>{done ? "Contacted" : "Mark as contacted"}</button>
      </div>
    </section>
  );
}

function AddLead({ onAdd }) {
  const [f, setF] = useState({ name: "", industry: "Real estate", budget: "₹50L–1Cr", source: "Website form", days: 7, open: 0.4, pages: 5 });
  const [res, setRes] = useState(null);
  const [err, setErr] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const lead = { ...f, days: Number(f.days) || 0, open: Number(f.open), pages: Number(f.pages) || 0 };

  useEffect(() => {
    let stale = false;
    const id = setTimeout(() => {
      scoreLead(lead).then((r) => { if (!stale) { setRes(r); setErr(false); } }).catch(() => { if (!stale) setErr(true); });
    }, 200);
    return () => { stale = true; clearTimeout(id); };
  }, [f.industry, f.budget, f.source, f.days, f.open, f.pages]);

  const t = res ? tier(res.score) : "cold";
  const opts = (o) => o.map((x) => <option key={x}>{x}</option>);
  return (
    <div className="formstage">
      <div>
        <h1>Score a new lead</h1>
        <p className="sub">Enter what you know. The model scores it as you type.</p>
        {err && <p className="notice">Can't reach the scoring service. Start it and reload.</p>}
        <div className="grid">
          <label className="wide">Lead name<input value={f.name} onChange={set("name")} placeholder="e.g. Aarav Singh" /></label>
          <label>Industry<select value={f.industry} onChange={set("industry")}>{opts(["Real estate", "Finance"])}</select></label>
          <label>Budget<select value={f.budget} onChange={set("budget")}>{opts(BUDGETS)}</select></label>
          <label>How they found you<select value={f.source} onChange={set("source")}>{opts(SOURCES)}</select></label>
          <label>Days since last contact<input type="number" min="0" max="90" value={f.days} onChange={set("days")} /></label>
          <label>Emails opened: {Math.round(f.open * 100)}%<input type="range" min="0" max="1" step="0.01" value={f.open} onChange={set("open")} /></label>
          <label>Pages viewed<input type="number" min="0" max="40" value={f.pages} onChange={set("pages")} /></label>
        </div>
        <button className="btn" disabled={!f.name.trim() || !res} onClick={() => onAdd(lead, res)}>Add to ranked list</button>
      </div>
      <aside className={"preview t-" + t}>
        <Ring score={res ? res.score : 0} t={t} />
        <span className="tag" style={{ marginTop: 10 }}>{res ? TIER_NAME[t] + " lead" : "Scoring…"}</span>
        <p>{res ? NEXT[t] : "Waiting for the model."}</p>
      </aside>
    </div>
  );
}

export default function App() {
  const [leads, setLeads] = useState([]);
  const [status, setStatus] = useState("loading");
  const [view, setView] = useState("leads");
  const [sel, setSel] = useState(1);
  const [open, setOpen] = useState(false);
  const [tf, setTf] = useState("all");
  const [ind, setInd] = useState("All");
  const [q, setQ] = useState("");
  const [done, setDone] = useState({});
  const [toast, setToast] = useState("");

  useEffect(() => {
    scoreLeads(SEED)
      .then((rs) => { setLeads(SEED.map((l, i) => ({ ...l, res: rs[i] }))); setStatus("ready"); })
      .catch(() => setStatus("error"));
  }, []);

  useEffect(() => {
    if (!toast) return;
    const id = setTimeout(() => setToast(""), 2200);
    return () => clearTimeout(id);
  }, [toast]);

  const sorted = useMemo(() => [...leads].sort((a, b) => b.res.score - a.res.score), [leads]);
  const counts = { all: sorted.length, hot: 0, warm: 0, cold: 0 };
  sorted.forEach((l) => counts[tier(l.res.score)]++);
  const shown = sorted.filter((l) =>
    (tf === "all" || tier(l.res.score) === tf) &&
    (ind === "All" || l.industry === ind) &&
    l.name.toLowerCase().includes(q.trim().toLowerCase()));
  const cur = leads.find((l) => l.id === sel) || sorted[0];
  const ready = status === "ready" && cur;

  const add = (l, res) => {
    const lead = { ...l, name: l.name.trim(), id: Date.now(), res };
    setLeads([...leads, lead]);
    setSel(lead.id); setTf("all"); setQ(""); setInd("All"); setView("leads"); setOpen(true);
    setToast("Lead added");
  };
  const markDone = () => { setDone({ ...done, [cur.id]: true }); setToast("Marked as contacted"); };

  return (
    <div>
      <header className="top">
        <div className="brand"><Pulse />LeadPulse</div>
        <nav>
          <button className={"tab" + (view === "leads" ? " on" : "")} onClick={() => setView("leads")}>Ranked leads</button>
          <button className={"tab" + (view === "add" ? " on" : "")} onClick={() => setView("add")}>Score a new lead</button>
        </nav>
      </header>

      {view === "add" ? (
        <AddLead onAdd={add} />
      ) : !ready ? (
        <main className="stage"><div className="queue">
          {status === "error"
            ? <><h1>Scoring service not reachable</h1><p className="notice">The model runs on a local server. Start it with run.bat (Windows) or ./run.sh, then reload this page.</p></>
            : <><h1>Scoring leads</h1><p className="sub">Asking the model…</p></>}
        </div></main>
      ) : (
        <main className={"stage" + (open ? " open" : "")}>
          <div className="queue">
            <h1>{counts.hot} hot lead{counts.hot === 1 ? "" : "s"} to call first</h1>
            <p className="sub">Ranked by how likely each lead is to convert.</p>
            <div className="seg">
              {["all", "hot", "warm", "cold"].map((k) => (
                <button key={k} className={"pill" + (tf === k ? " on" : "")} onClick={() => setTf(k)}>
                  {k === "all" ? "All" : TIER_NAME[k]} {counts[k]}
                </button>
              ))}
            </div>
            <div className="row2">
              <input type="search" placeholder="Search by name" aria-label="Search leads" value={q} onChange={(e) => setQ(e.target.value)} />
              <select aria-label="Industry" value={ind} onChange={(e) => setInd(e.target.value)} style={{ maxWidth: 150 }}>
                {["All", "Real estate", "Finance"].map((x) => <option key={x}>{x}</option>)}
              </select>
            </div>
            <div className="list">
              {shown.length === 0 && <p className="empty">No leads match. Clear the search or pick All.</p>}
              {shown.map((l) => (
                <button key={l.id}
                  className={"lead t-" + tier(l.res.score) + (l.id === cur.id ? " sel" : "") + (done[l.id] ? " done" : "")}
                  onClick={() => { setSel(l.id); setOpen(true); }}>
                  <span className="nm">{l.name}</span>
                  <span className="sc">{l.res.score}</span>
                  <span className="meta">{l.industry}, {done[l.id] ? "contacted" : l.days + " days since contact"}</span>
                </button>
              ))}
            </div>
          </div>
          <Detail lead={cur} done={!!done[cur.id]} onDone={markDone} onBack={() => setOpen(false)} />
        </main>
      )}

      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  );
}
