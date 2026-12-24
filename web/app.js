"use strict";
const $ = (s) => document.querySelector(s);
const { tree, cards, sources, paths, vectors, excluded } = JSON.parse($("#dataset").textContent);
const main = $("main"),
  q = $("#q"),
  live = document.body.dataset.mode === "live",
  keys = Object.keys(cards);
const e = (x) =>
  String(x).replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const list = (rows, format) => rows.map(format).join("");
const url = (...x) => "#" + x.map(encodeURIComponent).join("/");
const link = (label, ...x) => `<a href="${e(url(...x))}">${e(label)}</a>`;
const heading = (title, extra = "") => `<div class="heading"><h2>${e(title)}</h2>${extra}</div>`;
const crumb = (...r) =>
  `<div class="crumb">${[link("Atlas", "home"), ...r].join("<span> / </span>")}</div>`;
const pageTitle = (title, intro = "") =>
  `<div class="top"><h1>${e(title)}</h1><p class="sub">${e(intro)}</p></div>`;
const kind = {
  theory: "Theory",
  study: "Study",
  implementation: "Implementation",
  practice: "Practice",
  spec: "Specification",
};
const facets = {
  topic: "Question",
  source: "Source",
  evidence: "Evidence",
  design: "Design move",
  review: "Evaluation",
  words: "Keywords",
};
const pill = (k) => `<span class="kind">${kind[k]}</span>`;
const count = (s) => Object.values(tree[s].groups).flat().length;
const label = (c) => e(tree[c.domain].title + "  /  " + c.group);
const chip = (id) => `<a class="chip" href="#card/${id}">${e(cards[id].title)} ↗</a>`;
const entry = (id, context = true, match = "") => {
  const c = cards[id];
  return `<a class="entry" href="#card/${id}"><div>${context ? `<span class="small">${label(c)}${match ? " · " + e(match) : ""}</span>` : ""}<h3>${e(c.title)}</h3><p>${e(c.question)}</p></div>${pill(c.kind)}</a>`;
};
function cite(id) {
  const r = sources[id];
  return `<div class="cite"><a href="${e(r.url)}" target="_blank" rel="noopener noreferrer">${e(r.title)} ↗</a> · ${e(r.by)} (${e(r.year)})<small>${e(r.where)}</small></div>`;
}
function icon(s) {
  const shapes = {
    systems: ["#e1e9db", "#305c43", "M4 8h24v16H4z M10 5v6M22 21v6M16 8v16 M4 16h24"],
    experience: [
      "#f6e4ce",
      "#9b5528",
      "M2 16Q16 -4 30 16Q16 36 2 16ZM22 16a6 6 0 1 1-12 0a6 6 0 1 1 12 0ZM16 2v3M16 27v3",
    ],
    strategy: [
      "#e2e5f3",
      "#4b5496",
      "M5 25h22v4H5z M9 25l3-10-5-3V4h4v4h3V4h4v4h3V4h4v8l-5 3 3 10M12 15h8",
    ],
    logic: [
      "#f4dedc",
      "#974440",
      "M5 5h22v22H5z M5 16h22M16 5v22M9 9l3 3M12 9l-3 3M20 21h3M21.5 19.5v3",
    ],
    worlds: ["#dcebe9", "#206759", "M16 2l14 8-14 8-14-8zM2 16l14 8 14-8M2 22l14 8 14-8"],
    engineering: ["#e4e9ef", "#395372", "M12 8L4 16l8 8M20 8l8 8-8 8M18 4l-4 24"],
    social: [
      "#f7e9ca",
      "#87591f",
      "M21 11a5 5 0 1 1-10 0a5 5 0 1 1 10 0M8 27v-3a8 6 0 1 1 16 0v3M6 10q-7 4 0 8M26 10q7 4 0 8M5 21l-3 4 M27 21l3 4",
    ],
    competition: [
      "#e8e5f5",
      "#6c518b",
      "M8 4h16q0 16-8 16T8 4ZM16 20v7M9 28h14M8 7H3q0 9 7 9M24 7h5q0 9-7 9",
    ],
  };
  const [bg, color, path] = shapes[s] || shapes.systems;
  return `<div class="icon" style="background:${bg};color:${color}"><svg aria-hidden="true" viewBox="0 0 32 32"><path fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="${path}"/></svg></div>`;
}
// Original isometric board. Each tile shares the same projection and depth order.
function art() {
  let pieces = "";
  const pawn = (x, y, c, b) =>
    `<g transform="translate(${x} ${y})"><ellipse cy="3" rx="23" ry="10" fill="#102925" opacity=".29"/><ellipse rx="20" ry="9" fill="${b}"/><path fill="${c}" d="M-20 0q0-5 6-9 8-8 6-30h16q-2 22 6 30Q20-5 20 0Q0 12-20 0"/><path fill="${b}" opacity=".6" d="M5-38H8Q6-14 15-9L20 0Q16 4 4 6Q12-4 5-38"/><ellipse cy="-32" rx="12" ry="5" fill="${b}"/><circle cy="-46" r="15" fill="${c}"/><path fill="${b}" d="M6-60A15 15 0 0 1-7-33Q13-34 6-60" opacity=".65"/></g>`;
  for (let step = 0; step < 9; step++)
    for (let i = 0; i < 5; i++) {
      const j = step - i;
      if (j < 0 || j > 4 || i + j === 0 || i + j === 8) continue;
      const h = [
        [0, 18, 40, 15, 10],
        [13, 36, 75, 33, 12],
        [11, 25, 40, 27, 18],
        [12, 13, 23, 12, 18],
        [12, 15, 10, 10, 0],
      ][i][j];
      const x = 226 + 41 * (i - j),
        y = 116 + 20 * step - h;
      const colors = [
        ["#78b59b", "#317663", "#285448"],
        ["#dce3b6", "#a1b48b", "#728b71"],
        ["#f7b16c", "#cc7646", "#9f5736"],
      ];
      const [top, left, right] = colors[(i == 3 && j == 1) || (i == 1 && j == 2) ? 2 : step % 2];
      pieces += `<g transform="translate(${x} ${y})" stroke="#103f36" stroke-width="1.8" stroke-linejoin="round"><path fill="${left}" d="M-41 0L0 20v${h}l-41-20z"/><path fill="${right}" d="M41 0L0 20v${h}l41-20z"/><path fill="${top}" d="M0-20L41 0 0 20-41 0Z"/></g>`;
      if (i == 1 && j == 2) pieces += pawn(x, y, "#fff4d4", "#cbaa79");
      if (i == 3 && j == 2) pieces += pawn(x, y, "#f08055", "#b5472f");
      if (i == 1 && j == 4) pieces += pawn(x, y, "#203c3b", "#102a28");
    }
  return `<svg class="art" viewBox="0 0 450 310" aria-hidden="true"><defs><pattern id="mesh" width="82" height="40" patternUnits="userSpaceOnUse"><path d="M0 0 82 40M82 0 0 40" stroke="#e4f2da" stroke-opacity=".09" fill="none"/></pattern></defs><path fill="url(#mesh)" d="M0 0h450v310H0z"/>${pieces}<path fill="#fed286" d="M289 36l4 14 14 4-14 4-4 14-4-14-14-4 14-4ZM93 89l3 8 8 3-8 3-3 8-3-8-8-3 8-3Z"/></svg>`;
}
function sidebar(s, g, tab) {
  const entries = list(
    Object.keys(tree),
    (
      k,
    ) => `<details ${k === s ? "open" : ""}><summary class="${k === s ? "active" : ""}">${e(tree[k].title)}<span>${count(k)}</span></summary>
 <a href="#domain/${k}">All topics</a>${list(Object.keys(tree[k].groups), (t) => `<a class="${k === s && g === t ? "active" : ""}" href="${e(url("domain", k, t))}">${e(t)}<span>${tree[k].groups[t].length}</span></a>`)}</details>`,
  );
  $("#toc").innerHTML =
    `<div class="eyebrow">Contents</div><a class="${tab === "home" ? "active" : ""}" href="#home">Overview<span>${keys.length}</span></a>${entries}<footer>${link("Interactive examples", "labs")}${link("Evidence guide", "about")}<div class="small" style="margin:14px 4px">● ${live ? "Local semantic search" : "Offline atlas"}</div></footer>`;
  const active = ["guides", "sources"].includes(tab) ? tab : "home";
  document
    .querySelectorAll("nav a")
    .forEach((a) => a.classList.toggle("active", a.hash === "#" + active));
  $("#toggle").setAttribute("aria-expanded", "false");
  $("#toggle span").textContent = "＋";
}
function guideTile(p, i) {
  return `<a class="route" href="#guides/${p.id}"><span class="number">${String(i + 1).padStart(2, "0")}</span><div><h3>${e(p.title)}</h3><span class="small">${p.steps.length} decisions →</span></div></a>`;
}
function home() {
  return `<section class="hero"><div><div class="eyebrow">Paragon / Field guide</div><h1>Game design<br><em>atlas</em></h1><div class="stats"><span><b>${keys.length}</b> entries</span><span><b>${Object.keys(tree).length}</b> domains</span><span><b>${Object.keys(sources).length}</b> references</span></div></div>${art()}</section>
 ${heading("Browse by domain", '<a class="more" href="#labs">Examples ↗</a>')}
 <div class="domains">${list(Object.keys(tree), (s) => `<a href="#domain/${s}" class="domain">${icon(s)}<div><h3>${e(tree[s].title)}</h3><p>${e(tree[s].intro)}</p><span class="small">${Object.keys(tree[s].groups).length} topics · ${count(s)} entries</span></div></a>`)}</div>
 ${heading("Investigate a problem", '<a class="more" href="#guides">View all →</a>')}<div class="cols">${list(paths.slice(0, 4), guideTile)}</div>`;
}
function domain(s, g) {
  const d = tree[s];
  if (g)
    return (
      crumb(link(d.title, "domain", s), e(g)) +
      pageTitle(g) +
      list(d.groups[g], (k) => entry(k, false))
    );
  return (
    crumb(e(d.title)) +
    pageTitle(d.title, d.intro) +
    `<div class="cols">${list(Object.entries(d.groups), ([t, ids]) => `<a class="panel" href="${e(url("domain", s, t))}"><span class="label">${ids.length} entries ↗</span><h3>${e(t)}</h3><p class="small">${e(cards[ids[0]].question)}</p></a>`)}</div>`
  );
}
function guides(id) {
  if (!id)
    return (
      crumb("Investigations") +
      pageTitle("Investigations", "Start with a symptom. Follow the decisions across domains.") +
      `<div class="cols">${list(paths, guideTile)}</div>`
    );
  const p = paths.find((g) => g.id === id);
  return (
    crumb(link("Investigations", "guides")) +
    pageTitle(p.title) +
    `<div class="rows">${list(p.steps, ([cid, step], i) => `<a class="panel" href="#card/${cid}"><span class="label">0${i + 1} / ${e(cards[cid].group)}</span><h3>${e(cards[cid].title)} ↗</h3><p>${e(step)}</p></a>`)}</div>`
  );
}
function similar(id) {
  const dot = (a, b) => a.reduce((s, n, i) => s + n * b[i], 0);
  const v = vectors[id];
  const score = (k) => dot(v, vectors[k]) / Math.sqrt(dot(vectors[k], vectors[k]));
  return keys
    .filter((k) => k !== id && !cards[id].see.includes(k))
    .map((k) => [k, score(k)])
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map((x) => x[0]);
}
function card(id) {
  const c = cards[id],
    s = c.domain;
  const panel = (label, key, cls = "") =>
    `<div class="panel ${cls}"><span class="label">${label}</span><p>${e(c[key])}</p></div>`;
  const journeys = paths.filter((p) => p.steps.some(([k]) => k === id));
  return (
    crumb(link(tree[s].title, "domain", s), link(c.group, "domain", s, c.group)) +
    pageTitle(c.title, c.question) +
    `<div class="rows"><div class="panel"><div class="label">Finding · ${kind[c.kind]}</div><p>${e(c.claim)}</p>${list(c.refs, cite)}</div>
 <div class="panel tint"><span class="label">Try this</span><p>${e(c.move)}</p><p><b>Example</b> · ${e(c.example)}</p></div>
 ${lab(id)}<div class="cols">${panel("What you can check", "check")}${panel("What needs judgment", "judge", "warm")}</div>
 <p class="small"><b>Boundary</b> · ${e(c.limit)}</p></div>
 ${heading("Read next")}<div class="chips">${list(c.see, chip)}</div>
 ${journeys.length ? `<div class="rows">${list(journeys, (p) => guideTile(p, paths.indexOf(p)))}</div>` : ""}
 ${heading("Similar entries", '<span class="small">Vector similarity</span>')}${list(similar(id), (k) => entry(k))}`
  );
}

const labs = {
  "carryover-incentives": [
    "Can one extra goal erase a win?",
    "B beat A 2–1. C beat B 1–0. Vary A’s goals against C. All three teams finish on three points. The first two advance.",
  ],
  "answer-uniqueness": [
    "One answer or one arrangement?",
    "Seat Ada, Bo and Cy in a row. Compare what is forced with what can vary.",
  ],
  "nonogram-overlap": [
    "Which cells must be filled?",
    "Slide a single solid run across an otherwise empty row. The bottom row shows cells common to every placement.",
  ],
  "dry-spell": [
    "How long is a run of bad luck?",
    "Each attempt has the same chance and is independent. The colored bar shows the chance of no drops over the whole window.",
  ],
  snowball: [
    "How far ahead can a lead grow?",
    "Two towns begin at 10 and 8 units of capacity. Compare reinvesting a fixed share every round with adding an equal amount to both. Fractional capacity is allowed.",
  ],
};
function range(label, id, min, max, n, unit = "") {
  return `<label>${label}<b id="${id}label">${n}${unit}</b><input type="range" data-unit="${unit}" id="${id}" min="${min}" max="${max}" value="${n}"></label>`;
}
function lab(id) {
  if (!labs[id]) return "";
  const inputs = {
    "carryover-incentives":
      range("Goals for A against C", "goals", 3, 7, 3) +
      '<label>Carryover<select id="carry"><option value="selective">Only against qualifiers</option><option value="half">Half of every point</option></select></label>',
    "answer-uniqueness":
      '<label><span><input type="checkbox" id="ada" checked> Ada is first</span></label><label><span><input type="checkbox" id="bo"> Bo sits before Cy</span></label><label>Who sits<select id="seat"><option value="0">First</option><option value="1">Second</option><option value="2">Last</option></select></label>',
    "nonogram-overlap": range("Row length", "len", 2, 12, 5) + range("Run length", "run", 1, 5, 3),
    "dry-spell":
      range("Drop chance", "rate", 0, 100, 10, "%") + range("Attempts", "tries", 1, 100, 20),
    snowball: range("Reinvest", "share", 0, 100, 50, "%") + range("Rounds", "rounds", 1, 10, 2),
  };
  return `<section class="lab" data-lab="${id}"><span class="label">Interactive example</span><h3>${e(labs[id][0])}</h3><p class="small">${e(labs[id][1])}</p><div class="labrow">${inputs[id]}</div><output aria-live="polite"></output></section>`;
}
function updateLab() {
  const tag = $(".lab");
  if (!tag) return;
  const id = tag.dataset.lab,
    n = (k) => Number($("#" + k).value),
    out = $(".lab output");
  if (id === "nonogram-overlap") $("#run").max = n("len");
  tag
    .querySelectorAll("input[type=range]")
    .forEach((t) => ($("#" + t.id + "label").textContent = t.value + t.dataset.unit));
  if (id === "carryover-incentives") {
    const goals = n("goals");
    const table = [
      ["A", goals - 3, 1 + goals],
      ["B", 0, 2],
      ["C", 3 - goals, 3],
    ].sort((a, b) => b[1] - a[1] || b[2] - a[2]);
    const rival = table[1][0],
      points = $("#carry").value === "half" ? 1.5 : rival === "B" ? 0 : 3;
    out.innerHTML = `<b>${points} points</b>carried by A after winning ${goals}–2<p>A and ${rival} advance. A ${rival === "B" ? "lost to B" : "beat C"}.</p><p class="small">Goal difference · goals scored</p>${table.map(([team, margin, goals]) => `<div>${team} &nbsp; ${margin > 0 ? "+" : ""}${margin} · ${goals}</div>`).join("")}`;
  } else if (id === "dry-spell") {
    const p = 100 * (1 - n("rate") / 100) ** n("tries");
    const v = p === 0 ? "0" : p < 0.01 ? "<0.01" : p > 99.99 && p < 100 ? ">99.99" : p.toFixed(2);
    out.innerHTML = `<b>${e(v)}%</b> chance of zero drops<div class="bar"><div style="width:${p}%"></div></div>`;
  } else if (id === "snowball") {
    const gap = (i) => 2 * (1 + n("share") / 100) ** i,
      end = n("rounds"),
      hi = gap(end);
    const points = Array.from(
      { length: end + 1 },
      (_, i) => `${(i / end) * 396 + 2},${124 - (114 * gap(i)) / hi}`,
    ).join(" ");
    out.innerHTML = `<b>${hi.toFixed(2)}</b> gap after reinvesting · 2.00 with equal grants<svg viewBox="0 0 400 134" aria-hidden="true"><path d="M2 ${124 - 228 / hi}h396" stroke="#b35120" stroke-width="3" stroke-dasharray="5 4"/><polyline fill="none" stroke="#146353" stroke-width="3.5" points="${points}"/></svg><span class="small">Solid line · reinvestment &nbsp; / &nbsp; Dashes · equal grants &nbsp; / &nbsp; Rounds 0–${end}</span>`;
  } else if (id === "answer-uniqueness") {
    const seats = ["ABC", "ACB", "BAC", "BCA", "CAB", "CBA"].filter(
      (s) =>
        (!$("#ada").checked || s[0] === "A") &&
        (!$("#bo").checked || s.indexOf("B") < s.indexOf("C")),
    );
    const answers = Array.from(
      new Set(seats.map((s) => ({ A: "Ada", B: "Bo", C: "Cy" })[s[n("seat")]])),
    );
    out.innerHTML = `<b>${answers.join(" or ")}</b><p>${seats.length} possible arrangement${seats.length === 1 ? "" : "s"} · ${seats.join(" · ")}</p>`;
  } else {
    const len = n("len"),
      r = n("run"),
      size = len - r + 1;
    const cells = (j, final) =>
      `<div style="display:flex;gap:3px;margin:${final ? "10" : "3"}px 0">${list(
        Array.from({ length: len }, (_, i) => i),
        (i) => {
          const filled = final ? i >= len - r && i < r : i >= j && i < j + r;
          return `<span style="border:1px solid #a6b4aa;width:23px;height:20px;border-radius:3px;background:${filled ? (final ? "#954820" : "#2e7367") : "#fff"}"></span>`;
        },
      )}</div>`;
    out.innerHTML = `<b>${Math.max(0, 2 * r - len)}</b> forced filled · ${size} placements<div aria-hidden="true">${list(
      Array.from({ length: size }, (_, i) => i),
      (i) => cells(i, false),
    )}${cells(0, true)}</div><span class="small">${r * 2 > len ? "Forced positions from the left · " + Array.from({ length: 2 * r - len }, (_, i) => i + len - r + 1).join(", ") : "No position is shared by every placement."}</span>`;
  }
}
function labIndex() {
  return (
    crumb("Interactive examples") +
    pageTitle("Interactive examples", "Change one assumption and inspect what follows.") +
    `<div class="cols">${list(Object.keys(labs), (id) => `<a class="panel" href="#card/${id}"><span class="label">${e(cards[id].group)} ↗</span><h3>${e(labs[id][0])}</h3><p class="small">${e(labs[id][1])}</p></a>`)}</div>`
  );
}
function archive() {
  return (
    crumb("Sources") +
    pageTitle(
      "Source index",
      Object.keys(sources).length +
        " references linked to findings. Different sections of the same document can have separate entries.",
    ) +
    `<div class="filters"><input id="author" type="search" class="control" placeholder="Filter by title, author, year, section or entry" aria-label="Filter sources"></div><div id="refs"></div>`
  );
}
function filterSources() {
  const t = $("#author").value.trim().toLowerCase();
  const ids = Object.keys(sources)
    .filter((id) => {
      const r = sources[id];
      return [r.title, r.by, r.year, r.url, r.where, ...r.cards.map((k) => cards[k].title)]
        .join(" ")
        .toLowerCase()
        .includes(t);
    })
    .sort((a, b) => sources[a].by.localeCompare(sources[b].by));
  $("#refs").innerHTML =
    `<p class="small" role="status">${ids.length} references</p>` +
    list(ids, (id) => cite(id) + `<div class="chips">${list(sources[id].cards, chip)}</div>`);
}
function about() {
  return (
    crumb("Evidence guide") +
    pageTitle("How to read an entry") +
    `<div class="rows"><section class="panel"><h3>Evidence and interpretation</h3><p>Each finding points to its sources. “Try this”, examples, checks and boundaries are Paragon’s applications. Verify assumptions in your game. A working rule cannot tell you how someone felt.</p><p><b>Study</b> · Observations in a particular sample or benchmark.<br><b>Theory</b> · A model, analysis or formal result under assumptions.<br><b>Specification</b> · A stated rule or documented behavior.<br><b>Implementation</b> · A concrete algorithm or shipped decision.<br><b>Practice</b> · A practitioner’s recommendation or interpretation.</p></section>
 <section class="panel"><h3>Search and similarity</h3><p>${live ? "Press Enter for local semantic search. Results combine word matches with the closest indexed passage." : "This standalone copy searches keywords and phrases. Run ./paragon serve from the project folder for semantic questions."} Similar entries compare local vectors. Relevance does not imply agreement or factual support.</p><p>Entries are curated summaries and design hypotheses. Source links open externally. Changing rules and small studies warrant a fresh check before applying them.</p></section>
 <details class="panel"><summary>Excluded leads (${excluded.length})</summary>${list(excluded, (x) => `<p class="cite">${e(x.url)}<br>${e(x.reason)}</p>`)}</details></div>`
  );
}
function fold(v) {
  return v
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}
const tokenize = (s) =>
  fold(s)
    .split(" ")
    .filter(
      (w) =>
        w &&
        !/^(the|a|and|an|or|is|does|are|by|do|to|of|game|games|if|what|how|why|for|my|me|i|in|it|on|this|that|has|can|they|should|which|we|with|from|when|as|but)$/.test(
          w,
        ),
    )
    .map((w) => (w.length > 4 ? w.replace(/s$/, "") : w));
const idx = keys.map((id) => {
  const c = cards[id];
  const text = [
    c.title + " " + id + " " + c.tags.join(" "),
    c.question + " " + c.group + " " + tree[c.domain].title,
    [c.claim, c.move, c.example, c.check, c.limit, c.judge].join(" "),
    c.refs.map((k) => [sources[k].title, sources[k].by, sources[k].where].join(" ")).join(" "),
  ];
  return { id, words: text.map((t) => new Set(tokenize(t))), text: fold(text.join(" ")) };
});
function keyword(t) {
  const terms = Array.from(new Set(tokenize(t)));
  const weights = terms.map((w) =>
    Math.log(1 + keys.length / (1 + idx.filter((row) => row.words.some((m) => m.has(w))).length)),
  );
  return idx
    .map(({ id, text, words }) => {
      const exact = [id, cards[id].title, ...cards[id].tags].some((x) => fold(x) === fold(t));
      let score = exact ? 1000 : fold(t) && text.includes(fold(t)) ? 5 : 0;
      terms.forEach((w, i) => {
        const n = words.findIndex((m) => m.has(w));
        if (n >= 0) score += weights[i] * [4, 3, 1, 1][n];
        else if (w.length > 3 && text.includes(" " + w)) score += weights[i] * 0.6;
      });
      return { id, score };
    })
    .filter((r) => r.score > 0)
    .sort((a, b) => b.score - a.score);
}
function drawHits(rows, mode) {
  const d = $("#domain").value,
    k = $("#kind").value,
    hits = rows
      .filter((r) => (!d || cards[r.id].domain === d) && (!k || cards[r.id].kind === k))
      .slice(0, live ? 30 : undefined);
  const branch = Object.keys(tree).find((s) =>
    [s, tree[s].title, tree[s].intro].some((x) => fold(x) === fold(q.value)),
  );
  const weak = rows.length && rows[0].warning;
  const routes = weak
    ? []
    : paths.filter((p) => hits.slice(0, 3).some((row) => p.steps.some(([k]) => row.id === k)));
  $("#results").innerHTML =
    `<div class="small" role="status">${weak ? e(weak) : hits.length + " matches · " + e(mode)}</div>` +
    (branch
      ? `<div class="chips"><a href="#domain/${branch}" class="chip">Browse ${e(tree[branch].title)} →</a></div>`
      : "") +
    (routes.length
      ? '<div class="chips">' +
        list(
          routes.slice(0, 2),
          (p) => `<a class="chip" href="#guides/${p.id}">Investigate · ${e(p.title)} →</a>`,
        ) +
        "</div>"
      : "") +
    (hits.length
      ? list(hits, (r) =>
          entry(
            r.id,
            true,
            r.match ? facets[r.match] + (r.keyword_overlap ? "" : " · Vector only") : "",
          ),
        )
      : '<p class="empty">No results here. Try a shorter phrase or clear a filter.</p>');
}
let pending;
async function results(t) {
  main.innerHTML =
    crumb("Search") +
    `<h2>Search results</h2><div class="filters"><select id="domain" aria-label="Domain"><option value="">All domains</option>${list(Object.keys(tree), (s) => `<option value="${s}">${e(tree[s].title)}</option>`)}</select><select id="kind" aria-label="Evidence"><option value="">All evidence</option>${list(Object.keys(kind), (k) => `<option value="${k}">${kind[k]}</option>`)}</select></div><div id="results"></div>`;
  let rows = keyword(t),
    mode = live ? "Looking up passages…" : "Keyword search";
  const draw = () => drawHits(rows, mode);
  $("#domain").onchange = $("#kind").onchange = draw;
  draw();
  if (!live) return;
  const controller = new AbortController();
  pending = controller;
  try {
    const resp = await fetch("search", { method: "POST", body: t, signal: controller.signal });
    if (!resp.ok) throw Error();
    const data = await resp.json();
    if (controller !== pending) return;
    rows = data;
    mode = "Top local semantic matches · verify fit in the entry";
  } catch (err) {
    if (controller !== pending) return;
    mode = "Local model unavailable · showing keyword matches";
  }
  draw();
}
function route() {
  if (pending) pending.abort();
  pending = null;
  const [tab, a, b] = (location.hash.slice(1) || "home").split("/").map((t) => {
    try {
      return decodeURIComponent(t);
    } catch {
      return "";
    }
  });
  const c = tab === "card" ? cards[a] : null;
  const s = c?.domain || (tab === "domain" ? a : "");
  sidebar(s, c?.group || b, tab);
  if (tab !== "search" || q.value.trim() !== a) q.value = tab === "search" ? a || "" : "";
  try {
    if (tab === "search") results(a || "");
    else if (tab === "domain") main.innerHTML = domain(a, b);
    else if (tab === "card") main.innerHTML = card(a);
    else if (tab === "guides") main.innerHTML = guides(a);
    else if (tab === "sources") {
      main.innerHTML = archive();
      filterSources();
    } else if (tab === "labs") main.innerHTML = labIndex();
    else if (tab === "about") main.innerHTML = about();
    else main.innerHTML = home();
    updateLab();
  } catch (err) {
    main.innerHTML = crumb("Missing page") + pageTitle("This entry is unavailable.");
    console.error(err);
  }
  document.title =
    (main.querySelector("h1,h2")?.innerText.replace("\n", " ") || "Game design atlas") +
    " · Paragon";
  if (tab !== "search") main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
let timer;
function submit() {
  clearTimeout(timer);
  const t = q.value.trim();
  if (t) {
    const dest = url("search", t);
    if (location.hash.startsWith("#search/")) {
      history.replaceState(null, "", dest);
      route();
    } else location.hash = dest;
  } else if (location.hash.startsWith("#search/")) location.hash = "#home";
}
$(".skip").onclick = (ev) => {
  ev.preventDefault();
  main.focus();
  main.scrollIntoView();
};
$("#find").onsubmit = (ev) => {
  ev.preventDefault();
  submit();
};
q.oninput = () => {
  clearTimeout(timer);
  timer = setTimeout(submit, live ? 460 : 200);
};
window.onkeydown = (ev) => {
  if (ev.key === "/" && !/INPUT|SELECT/.test(ev.target.tagName)) {
    ev.preventDefault();
    q.focus();
    q.select();
  }
  if (ev.key === "Escape" && ev.target === q) {
    q.value = "";
    submit();
    q.blur();
  }
};
$("#toggle").onclick = (ev) => {
  const btn = ev.currentTarget,
    open = btn.getAttribute("aria-expanded") === "true";
  btn.setAttribute("aria-expanded", String(!open));
  btn.querySelector("span").textContent = open ? "＋" : "−";
};
main.oninput = (ev) => {
  if (ev.target.id === "author") filterSources();
  else if (ev.target.closest(".lab")) updateLab();
};
window.addEventListener("hashchange", () => {
  clearTimeout(timer);
  route();
});
route();
