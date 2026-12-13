import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { G, layout, refLabel, refWidth, threadColor } from "./graph.js";

async function api(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}

const fmtDate = (ts, tz) =>
  new Date(ts * 1000).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) + " " + tz;

export default function App() {
  const [graph, setGraph] = useState(null);
  const [error, setError] = useState(null);
  const [selected, setSelected] = useState(null);

  const load = useCallback(() =>
    api("/api/graph")
      .then((g) => { setGraph(g); setError(null); setSelected((s) => s ?? g.head.sha); })
      .catch((e) => setError(e.message)), []);

  useEffect(() => {
    load();
    window.addEventListener("focus", load);
    return () => window.removeEventListener("focus", load);
  }, [load]);

  return (
    <div className="app">
      <header>
        <h1>Knit</h1>
        <span className="repo">{graph?.repo}</span>
        <button onClick={load}>Refresh</button>
      </header>
      {error && <p className="error">{error}</p>}
      {graph && graph.commits.length === 0 && (
        <p className="empty">No commits yet. Run <code>knit add</code> and <code>knit commit</code>, then refresh.</p>
      )}
      {graph && graph.commits.length > 0 && (
        <main>
          <Graph graph={graph} selected={selected} onSelect={setSelected} />
          <Details sha={selected} onSelect={setSelected} />
        </main>
      )}
    </div>
  );
}

function Graph({ graph, selected, onSelect }) {
  const L = useMemo(() => layout(graph), [graph]);
  const scroller = useRef(null);

  // Start scrolled to the newest commits.
  useEffect(() => {
    const el = scroller.current;
    if (el) el.scrollLeft = el.scrollWidth;
  }, [L.width]);

  return (
    <div className="graph" ref={scroller}>
      <svg width={Math.max(L.width, 320)} height={L.height} role="group" aria-label="Commit graph">
        {L.edges.map((e) => {
          const mid = (e.from.x + e.to.x) / 2;
          const d = e.from.y === e.to.y
            ? `M${e.from.x} ${e.from.y}H${e.to.x}`
            : `M${e.from.x} ${e.from.y}C${mid} ${e.from.y} ${mid} ${e.to.y} ${e.to.x} ${e.to.y}`;
          return <path key={e.key} d={d} fill="none" stroke={threadColor(e.to.lane)}
                       strokeWidth="3" strokeLinecap="round" strokeDasharray={e.merge ? "2 7" : undefined} />;
        })}
        {L.nodes.map((n) => <Node key={n.commit.sha} n={n} active={n.commit.sha === selected} onSelect={onSelect} />)}
      </svg>
    </div>
  );
}

function Node({ n, active, onSelect }) {
  const color = threadColor(n.lane);
  const pick = () => onSelect(n.commit.sha);
  const rowY = (row) => n.y - G.r - 8 - (row + 1) * G.refH + 10;
  return (
    <g className="node" tabIndex={0} role="button" onClick={pick}
       aria-label={`Commit ${n.commit.short}: ${n.commit.summary}`}
       onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), pick())}>
      <circle className="ring" cx={n.x} cy={n.y} r={G.r + 6} fill="none" stroke={color} strokeWidth="2" opacity={active ? 1 : 0} />
      <circle cx={n.x} cy={n.y} r={G.r} fill={active ? color : "var(--paper)"} stroke={color} strokeWidth="3" />
      <text className="sha" x={n.x} y={n.y + G.r + 20} textAnchor="middle">{n.commit.short}</text>
      {n.refs.length > 0 && (
        <line x1={n.x} x2={n.x} y1={n.y - G.r - 2} y2={rowY(Math.max(...n.refs.map((r) => r.row)))} stroke={color} strokeWidth="2" />
      )}
      {n.refs.map((ref) => {
        const label = refLabel(ref);
        const w = refWidth(label);
        const cy = rowY(ref.row);
        return (
          <g key={ref.name} className="ref">
            <rect x={n.x - w / 2} y={cy - 11} width={w} height="22" rx="11"
                  fill={ref.current ? color : "var(--paper)"} stroke={color} strokeWidth="2" />
            <text x={n.x} y={cy + 4} textAnchor="middle" fill={ref.current ? "#fff" : "var(--ink)"}>{label}</text>
          </g>
        );
      })}
    </g>
  );
}

function Details({ sha, onSelect }) {
  const [c, setC] = useState(null);
  const [err, setErr] = useState(null);

  useEffect(() => {
    if (!sha) return;
    let live = true;
    setErr(null);
    api(`/api/commits/${sha}`).then((d) => live && setC(d)).catch((e) => live && setErr(e.message));
    return () => { live = false; };
  }, [sha]);

  if (err) return <aside className="details"><p className="error">{err}</p></aside>;
  if (!c || c.sha !== sha) return <aside className="details"><p className="hint">Loading…</p></aside>;

  const a = c.author_info, cm = c.committer_info;
  return (
    <aside className="details">
      <h2>{c.summary}</h2>
      {c.message.includes("\n") && <pre className="body">{c.message.split("\n").slice(1).join("\n").trim()}</pre>}
      <dl>
        <dt>Commit</dt><dd className="mono">{c.sha}</dd>
        <dt>Tree</dt><dd className="mono">{c.tree}</dd>
        <dt>Author</dt><dd>{a.name} &lt;{a.email}&gt;<br />{fmtDate(a.timestamp, a.tz)}</dd>
        {cm.name !== a.name || cm.timestamp !== a.timestamp
          ? <><dt>Committer</dt><dd>{cm.name}<br />{fmtDate(cm.timestamp, cm.tz)}</dd></> : null}
        <dt>Parents</dt>
        <dd>{c.parents.length === 0 ? "None (root commit)" :
          c.parents.map((p) => <button key={p} className="link mono" onClick={() => onSelect(p)}>{p.slice(0, 7)}</button>)}</dd>
        <dt>On branches</dt><dd>{c.branches.length ? c.branches.join(", ") : "None"}</dd>
        <dt>Files</dt><dd>{c.file_count} in tree, {c.changes.length} changed</dd>
      </dl>
      <div className="changes">
        {c.changes.map((f) => (
          <details key={f.path}>
            <summary><span className={`badge ${f.status}`}>{f.status}</span> {f.path}</summary>
            {f.diff.binary ? <p className="hint">Binary file</p> : (
              <pre className="diff">
                {f.diff.lines.map((l, i) => <span key={i} className={l[0] === "+" ? "add" : l[0] === "-" ? "del" : l[0] === "@" ? "hunk" : ""}>{l + "\n"}</span>)}
                {f.diff.truncated && <span className="hunk">… diff truncated</span>}
              </pre>
            )}
          </details>
        ))}
      </div>
    </aside>
  );
}
