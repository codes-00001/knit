// Turns the API's commit list into x/y positions.
// x = distance from the root commit, y = lane (one lane per diverging line of history).

export const G = { padX: 72, gapX: 96, laneH: 104, r: 11, refH: 26 };
export const THREADS = ["#0E7C7B", "#C8453B", "#D39B1E", "#4453B5", "#8A5A9E", "#5E7D2B"];
export const refLabel = (ref) =>
  ref.kind === "head" ? "HEAD" : ref.current ? `HEAD → ${ref.name}` : ref.name;
export const refWidth = (label) => label.length * 7.8 + 20;
export const threadColor = (lane) => THREADS[lane % THREADS.length];

export function layout({ commits, branches, head }) {
  const byId = new Map(commits.map((c) => [c.sha, c]));
  const parentsOf = (c) => c.parents.filter((p) => byId.has(p));

  // First-parent chain of the main branch gets lane 0.

  const mainName = branches.find((b) => b.name === "main")?.name ?? head.branch ?? branches[0]?.name;
  const mainline = new Set();
  let cur = branches.find((b) => b.name === mainName)?.sha;
  while (cur && byId.has(cur)) {
    mainline.add(cur);
    cur = byId.get(cur).parents[0];
  }

  // Depth via Kahn's algorithm (longest path from a root).

  const depth = new Map(), indeg = new Map(), kids = new Map();
  commits.forEach((c) => { depth.set(c.sha, 0); kids.set(c.sha, []); });
  commits.forEach((c) => {
    const ps = parentsOf(c);
    indeg.set(c.sha, ps.length);
    ps.forEach((p) => kids.get(p).push(c.sha));
  });
  const queue = commits.filter((c) => indeg.get(c.sha) === 0).map((c) => c.sha);
  const order = [];
  while (queue.length) {
    const s = queue.shift();
    order.push(s);
    for (const k of kids.get(s)) {
      depth.set(k, Math.max(depth.get(k), depth.get(s) + 1));
      indeg.set(k, indeg.get(k) - 1);
      if (indeg.get(k) === 0) queue.push(k);
    }
  }
  order.sort((a, b) =>
    depth.get(a) - depth.get(b) ||
    mainline.has(b) - mainline.has(a) ||
    byId.get(a).timestamp - byId.get(b).timestamp);

  // Lanes: continue the first parent's lane unless a sibling already took it.

  const lane = new Map(), claimed = new Set();
  let laneCount = 0;
  for (const s of order) {
    const p = byId.get(s).parents[0];
    if (p && lane.has(p) && !claimed.has(p)) { lane.set(s, lane.get(p)); claimed.add(p); }
    else lane.set(s, laneCount++);
  }

  // Branch pointers (and a detached HEAD) grouped by the commit they point at.

  const refs = new Map();
  const addRef = (sha, ref) => { if (sha) refs.set(sha, [...(refs.get(sha) ?? []), ref]); };
  branches.forEach((b) => addRef(b.sha, { kind: "branch", name: b.name, current: b.name === head.branch }));
  if (!head.branch) addRef(head.sha, { kind: "head", name: "HEAD", current: true });
  // Side margin grows so the widest label (centered on its node) is never clipped.
  const pad = Math.max(G.padX, ...[...refs.values()].flat().map((r) => refWidth(refLabel(r)) / 2 + 16));
  const xOf = (sha) => pad + depth.get(sha) * G.gapX;

  // Stack labels into rows so pills never cover each other: within a lane, a pill takes
  // the lowest row where it doesn't overlap another pill horizontally.

  const rowsUsed = Array.from({ length: laneCount }, () => []);
  for (const c of [...commits].sort((a, b) => xOf(a.sha) - xOf(b.sha))) {
    const l = lane.get(c.sha), x = xOf(c.sha);
    for (const ref of refs.get(c.sha) ?? []) {
      const half = refWidth(refLabel(ref)) / 2 + 6;
      let row = 0;
      while ((rowsUsed[l][row] ??= []).some(([a, b]) => x - half < b && x + half > a)) row++;
      rowsUsed[l][row].push([x - half, x + half]);
      ref.row = row;
    }
  }

  // Each lane gets enough vertical room for its label rows.

  const laneY = [];
  rowsUsed.forEach((rows, l) => {
    const above = G.r + 18 + rows.length * G.refH;
    laneY[l] = l === 0 ? above : laneY[l - 1] + Math.max(G.laneH, G.r + 30 + above);
  });

  const nodes = new Map();
  let maxDepth = 0;
  for (const c of commits) {
    maxDepth = Math.max(maxDepth, depth.get(c.sha));
    nodes.set(c.sha, {
      commit: c, lane: lane.get(c.sha), refs: refs.get(c.sha) ?? [],
      x: xOf(c.sha), y: laneY[lane.get(c.sha)],
    });
  }
  const edges = [];
  for (const c of commits)
    parentsOf(c).forEach((p, i) => edges.push({ from: nodes.get(p), to: nodes.get(c.sha), merge: i > 0, key: `${p}-${c.sha}` }));

  return {
    nodes: [...nodes.values()], edges,
    width: pad * 2 + maxDepth * G.gapX,
    height: (laneY[laneY.length - 1] ?? 0) + 56,
  };
}
