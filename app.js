"use strict";
const { missions, series, clips } = DATA;
const stills = Object.values(clips).every((v) => !v.src);
const currentRefs = new Set(missions.map((m) => m.pilot ? "ref5-" + m.n : "ref43-" + m.n));
const fullSet = [...currentRefs].every((k) => clips[k]?.src);
const referenceLink = `<a class="movie-link" href="#videos/references">Les ${missions.length} références</a>`;
const app = document.querySelector("#app"),
  dialog = document.querySelector("dialog"),
  player = document.querySelector("#player");
const esc = (s) =>
  String(s).replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const line = (name, sz = 18) =>
  '<svg width="' +
  sz +
  '" height="' +
  sz +
  '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
  {
    right: "M4 12h16m-7-7 7 7-7 7",
    back: "M20 12H4m7-7-7 7 7 7",
    chart: "M4 20V10m7 10V4m7 16v-7M2 20h20",
    box: "M12 2 2 7.5v10L12 23l10-5.5v-10L12 2ZM2 7.5 12 13l10-5.5M12 13v10M7 5l10 5.5",
    chip: "M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3",
    film: "M3 5h13v14H3zM16 10l6-4v12l-6-4",
    search: "M20 20l-5-5M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0",
    orbit: "M7 8c-3 1-5 2-5 4 0 3 4 5 10 5s10-2 10-5c0-2-2-3-5-4m-3 6-3 3 3 3",
    play: stills ? "M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6" : "M7 4v16l13-8Z",
    download: "M12 2v13m-5-5 5 5 5-5M3 16v5h18v-5",
  }[name] +
  '"/></svg>';
const pad = (n) => String(n).padStart(2, "0"),
  fmt = (n) => (n == null ? "—" : Number(n).toLocaleString("fr-FR", { maximumFractionDigits: 2 }));
const time = (s) =>
  s == null ? "—" : Math.floor(Math.round(s) / 60) + " min " + pad(Math.round(s) % 60) + " s";
const effort = (e) =>
  ({ low: "Faible", medium: "Moyen", high: "Élevé", unknown: "Non précisé" })[e] || esc(e);
const model = (s) =>
  s.model === "gpt-6.3-astra" ? "Astra" : s.model.startsWith("Qwen") ? "Qwen 3.5 · 0,8B" : esc(s.model);
const agent = (s) =>
  s.agent === "native/codex" ? "Codex" : s.agent === "generic" ? "Boucle générique" : esc(s.agent);
const pair = (s) => encodeURIComponent(s.model + "~" + s.effort);
const homeStats = [
  [missions.length, "missions", "box"],
  [new Set(series.map((s) => s.model)).size, "modèles", "chip"],
  [Object.keys(clips).length, stills ? "aperçus" : "vidéos", "film"],
];
function home() {
  return `<section class="hero"><div class="wrap stage">
  <div class="intro"><div class="kicker"><i></i> Benchmark open source</div>
  <h1>RoboBench<span>.</span></h1>
  <p>Les modèles d’IA à l’épreuve de la robotique. <br>Explorez les missions et comparez les performances en simulation.</p>
  <div class="actions"><a class="btn primary" href="#missions">Explorer les missions ${line("right")}</a>
  <a class="btn outline" href="#resultats">${line("chart")} Voir les résultats</a></div>
  <div class="stats">${homeStats.map(([v, u, k]) => `<span>${line(k, 19)}<b>${v}</b> ${u}</span>`).join("")}</div></div>
  <div class="studio"><div class="ground"></div><div class="ring"></div><div class="ring outer"></div>
  ${
    DATA.robot
      ? `<img id="robot" src="assets/robot-0.webp" draggable="false" alt="Robot mobile avec bras UR10e tenant un cube rouge" tabindex="0" aria-label="Tourner le robot avec les flèches gauche et droite">
  <div class="callout one">UR10e</div><div class="callout two">Robotiq 2F-85</div>
  <button class="rotate" aria-label="Faire pivoter le robot de 15 degrés">${line("orbit", 22)} 360°</button>`
      : '<div class="empty">UR10e · Robotiq 2F-85</div>'
  }</div>
  </div></section>
  <section class="wrap block">
   <div class="heading"><h2>Missions à la une</h2><a href="#missions">Toutes les missions ${line("right")}</a></div>
   <div class="grid featured">${(missions.length === 34 ? [31, 32, 33, 34] : missions.length > 29 ? [30, 20, 24, 28] : [20, 28, 24, 29]).map((n) => card(missions[n - 1])).join("")}</div>
  </section>
  <section class="wrap block lower"><div class="heading"><h2>Derniers essais</h2><a href="#resultats">Tous les résultats ${line("right")}</a></div>
    ${table([...series].reverse().slice(0, 3))}<p class="muted">Les séries partielles sont présentées sans score global.</p>
  </section>`;
}
function turn() {
  const robot = document.querySelector("#robot");
  if (!robot) return;
  let frame = 0,
    x = 0,
    start = 0;
  function show(n) {
    frame = ((n % 24) + 24) % 24;
    robot.src = "assets/robot-" + frame + ".webp";
    robot.parentNode.classList.toggle("turned", frame !== 0);
  }
  robot.onpointerdown = (e) => {
    robot.setPointerCapture(e.pointerId);
    x = e.clientX;
    start = frame;
  };
  robot.onpointermove = (e) => {
    if (robot.hasPointerCapture(e.pointerId)) show(start + Math.round((e.clientX - x) / 13));
  };
  robot.onkeydown = (e) => {
    if (["ArrowLeft", "ArrowRight"].includes(e.key)) show(frame + (e.key === "ArrowRight" ? 1 : -1));
  };
  document.querySelector(".rotate").onclick = () => show(frame + 1);
}
function card(m) {
  const key = m.refs[0],
    v = clips[key];
  return `<article class="card">
   <a href="#mission/${m.n}"><div class="thumb">${v ? `<img loading="lazy" src="${v.cover}" alt="">` : ""}<span class="num">M${pad(m.n)}</span></div>
   <div class="caption"><div class="category">${esc(m.category)}${m.pilot ? " · " + esc(clips[m.refs[0]].version) : ""}</div><h3>${esc(m.title)}</h3></div></a>
   ${v ? `<button class="play" data-film="${key}" aria-label="Voir la scène ${esc(m.title)}">${line("play", 18)}</button>` : ""}</article>`;
}
function page(title, desc, body, back = "") {
  return `<section class="wrap page">${back}<h1>${title}</h1><p class="desc">${desc}</p>${body}</section>`;
}
function catalog() {
  const cats = ["Toutes", ...new Set(missions.map((m) => m.category))];
  return page(
    "Les missions",
    fullSet
      ? `Chaque mission est filmée en trois vues synchronisées à vitesse ×3. ${referenceLink}`
      : "29 missions en v4.3 · Les démonstrations disponibles sont identifiées par version.",
    `<div class="filters"><label>${line("search")}<input id="search" type="search" aria-label="Rechercher une mission" placeholder="Rechercher une mission"></label>
 <select id="category" aria-label="Catégorie">${cats.map((c) => `<option value="${c}">${c === "Toutes" ? "Toutes les catégories" : c}</option>`).join("")}</select>
 <span id="count" aria-live="polite"></span></div><div class="grid" id="list"></div>`,
  );
}
function filter() {
  const fold = (s) =>
    s
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  const q = fold(document.querySelector("#search").value),
    c = document.querySelector("#category").value;
  const found = missions.filter(
    (m) =>
      (c === "Toutes" || c === m.category) &&
      fold("M" + pad(m.n) + " " + m.title + " " + m.goal + " " + m.category).includes(q),
  );
  document.querySelector("#count").textContent = found.length + " / " + missions.length;
  document.querySelector("#list").innerHTML =
    found.map(card).join("") || '<p class="empty">Aucune mission trouvée.</p>';
}
function library() {
  const versions = [...new Set(Object.values(clips).map((v) => v.version))].sort().reverse();
  return page(
    stills ? "Galerie" : "Vidéos",
    stills
      ? "Aperçus des simulations de référence et des essais Astra. Les vidéos complètes sont disponibles uniquement en local."
      : fullSet
        ? "Suivez le robot en vue extérieure, depuis le mât et au poignet. Les références actuelles montrent chaque mission en entier, avec les mouvements accélérés ×3."
        : "Les films de référence et les essais des modèles conservent leur montage d’origine.",
    `<div class="filters"><select id="who" aria-label="Contrôleur"><option value="">Tous les contrôleurs</option>${fullSet ? `<option value="latest">${missions.length} références actuelles</option>` : ""}<option value="ref">Toutes les références</option><option value="astra">Astra</option></select>
 <select id="edition" aria-label="Version"><option value="">Toutes les versions</option>${versions.map((v) => `<option>${v}</option>`).join("")}</select>
 <span id="count" aria-live="polite"></span></div><div class="grid" id="movies"></div>`,
  );
}
function movies() {
  const who = document.querySelector("#who").value,
    version = document.querySelector("#edition").value;
  const latest = who === "latest";
  document.querySelector("#edition").hidden = latest;
  const found = Object.entries(clips)
    .filter(
      ([k, v]) =>
        latest ? currentRefs.has(k) :
          (!version || v.version === version) && (!who || (who === "astra") === k.startsWith("astra")),
    )
    .sort((a, b) => latest ? Number(a[0].split("-").pop()) - Number(b[0].split("-").pop()) : Number(currentRefs.has(b[0])) - Number(currentRefs.has(a[0])) ||
      b[1].version.localeCompare(a[1].version));
  document.querySelector("#count").textContent = found.length + " / " + Object.keys(clips).length;
  document.querySelector("#movies").innerHTML =
    found
      .map(([k, v]) => {
        const [role, ver, title, extra] = filmTitle(k).split(" · ");
        const mission = k === "visitor" ? 24 : Number(k.split("-").pop());
        return `<button class="card" data-film="${k}"><div class="thumb"><img loading="lazy" src="${v.cover}" alt=""><span class="num">M${pad(mission)} · ${ver}</span><span class="play">${line("play", 18)}</span></div>
  <div class="caption"><div class="category">${role}${v.src ? " · " + Math.floor(v.duration / 60) + ":" + pad(v.duration % 60) : ""}</div><h3>${title}</h3>${extra && v.src ? `<small>${extra}</small>` : ""}</div></button>`;
      })
      .join("") || '<p class="empty">Aucun film disponible pour cette sélection.</p>';
}
function filmTitle(key) {
  const v = clips[key],
    n = Number(key.split("-").pop());
  const title =
    key === "visitor"
      ? "Chambre avec visiteur"
      : key === "astra2-20"
        ? "Ranger la chambre"
        : missions[n - 1]?.title;
  return [
    key.startsWith("astra") ? "Astra" : "Référence",
    v.version,
    v.label && !v.label.includes("×") && !v.label.startsWith("Extrait")
      ? v.label
      : [title, v.label].filter(Boolean).join(" · "),
  ]
    .filter(Boolean)
    .map(esc)
    .join(" · ");
}
function film(key) {
  const v = clips[key];
  if (!v) return;
  document.querySelector("#film-title").innerHTML = filmTitle(key);
  if (!v.src) {
    player.innerHTML = `<img style="display:block;width:100%;max-height:75vh;object-fit:contain" src="${v.cover}" alt="Aperçu de la simulation">`;
    dialog.showModal();
    return;
  }
  player.innerHTML = `<video controls autoplay muted playsinline preload="metadata" poster="${v.cover}" src="${v.src}"></video>
 <div class="filmbar"><span>${time(v.duration)} · ${key.startsWith("astra") ? "Essai avec Codex" : "Contrôleur de référence"}</span><a download href="${v.src}">${line("download")} MP4</a></div>`;
  player.querySelector("video").addEventListener("error", () => {
    const status = player.querySelector(".filmbar span");
    if (status) status.textContent = "Lecture interrompue. Ouvrez le fichier MP4.";
  });
  dialog.showModal();
}
function mission(m) {
  const buttons = m.refs
    .map(
      (k) =>
        `<button class="link" data-film="${k}">${line("play")} ${filmTitle(k)} <small>${clips[k].src ? time(clips[k].duration) : "Aperçu"}</small></button>`,
    )
    .join("");
  const v = clips[m.refs[0]];
  const runs = series.filter((s) =>
    s.trials.some((t) => t.n === m.n && (!t.title || t.title === m.title)),
  );
  return page(
    esc(m.title),
    esc(m.goal),
    `<div class="columns"><div>
 ${v ? `<button class="preview" data-film="${m.refs[0]}"><img src="${v.cover}" alt="Afficher la référence"><span class="play">${line("play", 26)}</span></button>` : ""}
 <h3>${stills ? "Vues de référence" : "Films de référence"}</h3>${buttons || "<p>Film indisponible</p>"}
 <p class="muted">Le contrôleur de référence connaît la scène. ${fullSet ? "Le premier film montre le parcours complet avec trois vues synchronisées à ×3. " : ""}${m.pilot ? "" : "Les films historiques peuvent montrer une consigne ou un aménagement antérieurs à la v4.3."}</p></div>
 <div class="panel"><div class="category">${m.pilot ? esc(v.version) + " · hors classement" : "Consigne v4.3 · en qualification"}</div><p>${esc(m.prompt)}</p>
 ${m.n === 22 && DATA.coffee ? '<img class="coffee" alt="Disposition cible du café" src="assets/coffee.png">' : ""}
 <div class="facts"><span><b>${m.actions}</b> actions maximum</span><span><b>${time(m.seconds)}</b> durée limite</span></div></div></div>
 <div class="heading"><h2>Essais historiques</h2></div>
 ${runs.length ? table(runs, m.n) : "<p>Aucun essai archivé pour cette mission.</p>"}
 <div class="heading">${m.n > 1 ? `<a href="#mission/${m.n - 1}">${line("back")} Mission précédente</a>` : "<span></span>"}
 ${m.n < missions.length ? `<a href="#mission/${m.n + 1}">Mission suivante ${line("right")}</a>` : ""}</div>`,
    `<a class="back" href="#missions">${line("back")} Missions</a><div class="category">M${pad(m.n)} · ${m.category}</div>`,
  );
}
function badge(t) {
  return t.success == null
    ? '<span class="tag">Sans verdict</span>'
    : t.success
      ? '<span class="tag good">Réussite</span>'
      : '<span class="tag bad">Échec</span>';
}
function movieLink(t, compact = false) {
  const clip = clips[t.video];
  if (!clip?.src) return "";
  const title = esc(t.title || missions[t.n - 1].title);
  const caption = compact ? "Voir le film" : `M${pad(t.n)} · ${title}`;
  return `<a class="movie-link" href="${clip.src}" data-film="${t.video}" aria-label="Lire la vidéo de l’essai Astra · ${title}">${line("play", 15)}<span>${caption}</span>${compact ? "" : badge(t)}</a>`;
}
function movieRow(s) {
  const links = s.trials.map((t) => movieLink(t)).join("");
  return links
    ? `<tr class="movie-row"><td colspan="8"><div class="movie-links">${links}</div></td></tr>`
    : "";
}
function table(rows, n) {
  const row = (
    s,
    t,
  ) => `<tr><td><a href="#modele/${pair(s)}/${s.id}">${model(s)} ${line("right", 14)}</a><small>${agent(s)} · ${s.date}</small></td>
 <td>${esc(s.rubric)}${s.local ? " · pilote" : ""}</td><td>${effort(s.effort)}</td><td>${s.level}</td><td>${t ? t.seed : s.seeds.join(", ")}</td>
 ${
   t
     ? `<td>${badge(t)}</td><td>${fmt(t.points)}</td><td>${movieLink(t, true) || (t.video ? `<button class="watch" data-film="${t.video}">Aperçu</button>` : "—")}</td>`
     : `<td>${s.scored} / ${s.expected}</td><td>${s.successes} / ${s.scored}</td><td class="score">${fmt(s.score)}</td>`
 }</tr>`;
  return `<div class="scroll"><table><thead><tr><th>Modèle</th><th>Barème</th><th>Réflexion</th><th>Aide</th><th>Graine</th>${n ? "<th>Verdict</th><th>Note / 100</th><th>Film</th>" : "<th>Évalués</th><th>Succès</th><th>Score / 100</th>"}</tr></thead>
 <tbody>${rows
   .map((s) =>
     n
       ? s.trials
           .filter((t) => t.n === n && (!t.title || t.title === missions[n - 1].title))
           .map((t) => row(s, t))
           .join("")
       : row(s) + movieRow(s),
   )
   .join("")}</tbody></table></div>`;
}
function summary() {
  const pilot = series.filter(
    (s) =>
      /^2026-12-19-astra-[abc]42-(high|medium|low)$/.test(s.id) &&
      s.version === "v1" &&
      s.score != null,
  );
  if (pilot.length !== 9) return "";
  const trials = pilot.flatMap((s) => s.trials);
  const success = trials.filter((t) => t.success);
  return `<section class="summary panel"><div><div class="category">Astra avec Codex · v1</div><h3>Trois efforts de raisonnement</h3><p>10 missions par niveau d’assistance et par effort, graine 42.</p></div>
 <div><b>${success.length} / ${trials.length}</b>Réussites strictes</div><div><b>${success.filter((t) => t.collisions === 0).length} / ${trials.length}</b>Succès sans collision</div></section>`;
}
function results() {
  const select = (name, id, choices) =>
    `<select id="${id}" aria-label="${name}"><option value="">${name}</option>${choices.map(([v, k]) => `<option value="${esc(v)}">${esc(k)}</option>`).join("")}</select>`;
  return page(
    "Résultats",
    "Les scores sont comparables à barème, assistance et orchestration identiques. Sélectionnez un modèle pour ouvrir ses essais.",
    `<div class="filters">${select("Tous les modèles", "which", [...new Map(series.map((s) => [s.model, model(s)]))])}
 ${select(
   "Tous les barèmes",
   "rubric",
   [...new Set(series.map((s) => s.rubric))].map((x) => [x, x]),
 )}
 ${select(
   "Toutes les assistances",
   "level",
   ["A", "B", "C"].map((x) => [x, "Niveau " + x]),
 )}
 ${select(
   "Tous les efforts",
   "effort",
   ["low", "medium", "high", "unknown"].map((x) => [x, effort(x)]),
 )}${stills ? "" : `<button id="withFilms" aria-pressed="${location.hash === "#resultats/videos"}" class="movie-link">${line("play", 14)} Séries avec vidéo</button>`}</div>
 <div id="results"></div><p class="muted">Les séries incomplètes restent hors classement. Aucun score global v4.3 n’est disponible. Les séries v3 utilisent le barème v3.1.</p>`,
  );
}
function labelCells() {
  for (const table of app.querySelectorAll("table")) {
    const headings = [...table.querySelectorAll("th")];
    for (const row of table.tBodies[0].rows) {
      [...row.cells].forEach((cell, i) => (cell.dataset.label = headings[i].textContent));
    }
  }
}
function filterResults() {
  const withFilms = document.querySelector("#withFilms")?.getAttribute("aria-pressed") === "true";
  const rows = series.filter(
    (s) =>
      (!withFilms || s.trials.some((t) => clips[t.video]?.src)) &&
      ["which", "rubric", "level", "effort"].every((id) => {
        const v = document.getElementById(id).value;
        return !v || s[id === "which" ? "model" : id] === v;
      }),
  );
  document.querySelector("#results").innerHTML =
    (rows.length === series.length ? summary() : "") +
      ["Séries complètes", "Séries partielles"]
        .map((title, i) => {
          const r = rows.filter((s) => (i ? s.score == null : s.score != null)).reverse();
          return r.length
            ? `<div class="heading"><h2>${title}</h2><span>${r.length} série${r.length > 1 ? "s" : ""}</span></div>${table(r)}`
            : "";
        })
        .join("") || '<p class="empty">Aucune série pour ces filtres.</p>';
}
function radar(axes) {
  const labels = Object.keys(axes),
    pos = (i, r) => {
      const a = (i * 2 * Math.PI) / labels.length;
      return [150 + r * Math.sin(a), 150 - r * Math.cos(a)];
    };
  const poly = (r, fill, stroke) =>
    `<polygon points="${labels.map((k, i) => pos(i, r === null ? axes[k] * 1.18 : r).join(",")).join(" ")}" fill="${fill}" stroke="${stroke}" stroke-width="2"/>`;
  return `<div class="radar"><svg viewBox="0 0 300 300" role="img" aria-label="Profil par dimension sur 100">${[29.5, 59, 88.5, 118].map((r) => poly(r, "none", "#d6e5e6")).join("")}
 ${labels.map((k, i) => `<path d="M150 150L${pos(i, 118).join(" ")}" stroke="#d6e5e6"/><text x="${pos(i, 137)[0]}" y="${pos(i, 137)[1] + 5}" text-anchor="middle" fill="#435561">${i + 1}</text>`).join("")}${poly(null, "#11c6a93d", "#008579")}</svg>
 <div>${labels.map((k, i) => `<div><span>${i + 1}. ${esc(k)}</span><b>${fmt(axes[k])}</b></div>`).join("")}</div></div>`;
}
function trial(t) {
  const v = clips[t.video],
    title = esc(t.title || missions[t.n - 1].title);
  const info = [
    ["Actions", fmt(t.actions)],
    ["Temps réel", time(t.wall)],
    ["Simulation", time(t.sim)],
    ["Collisions", fmt(t.collisions)],
    ["Épisodes", fmt(t.episodes)],
    ["Tokens reçus", fmt(t.inputs)],
    ["Tokens produits", fmt(t.outputs)],
    ["Coût ($)", fmt(t.cost)],
  ];
  return `<details class="trial"><summary><span class="num">M${pad(t.n)}</span><b>${title}</b>${badge(t)}<strong>${t.points == null ? "" : fmt(t.points) + " / 100"}</strong></summary>
 <div class="inside">${v ? `<button class="preview" data-film="${t.video}"><img loading="lazy" src="${v.cover}" alt="Afficher l’essai"><span class="play">${line("play", 22)}</span></button>` : ""}
 <div><p>Graine ${t.seed} · ${esc({ finished: "Réponse soumise", budget: "Budget épuisé", abandoned: "Abandon", interrupted: "Interruption" }[t.status] || t.status)} · ${movieLink(t, true) || (v ? "Aperçu" : "Film indisponible")}</p>
 ${t.note ? `<p>${esc(t.note)}</p>` : ""}<div class="facts">${info.map(([k, x]) => `<span><b>${x}</b>${k}</span>`).join("")}</div></div></div></details>`;
}
function detail(s) {
  return `<section class="panel series" id="s-${s.id}"><div class="category">${esc(s.rubric)} · ${s.date} · ${agent(s)} · Aide ${s.level} · Graine ${s.seeds.join(", ")}</div>
 <h2>${s.score == null ? "Série partielle" : fmt(s.score) + " / 100"}</h2><p>${s.successes} réussite${s.successes > 1 ? "s" : ""} sur ${s.scored} verdict${s.scored > 1 ? "s" : ""} · ${s.expected} essais prévus ${s.local ? "· Série pilote" : ""}</p>
 ${s.historical ? "<p>Archive antérieure à la correction du juge. Résultat historique conservé séparément.</p>" : ""}
 ${s.id.includes("pilote-v3") ? "<p>Notation rétrospective. Ce barème a été défini après les essais.</p>" : ""}
 ${s.score != null ? radar(s.axes) : ""}${s.trials.map(trial).join("")}</section>`;
}
function modelPage(key, id) {
  const rows = series.filter((s) => pair(s) === key).reverse(),
    s = rows[0];
  if (!s) return results();
  const selected = rows.find((x) => x.id === id) || s;
  return page(
    model(s) + " · " + effort(s.effort),
    esc(s.model) + " · Effort de raisonnement demandé",
    `<div class="filters"><select id="config" aria-label="Série">${rows.map((r) => `<option value="${r.id}" ${r === selected ? "selected" : ""}>${r.rubric} · Aide ${r.level} · ${r.date} · ${r.trials.length} essai${r.trials.length > 1 ? "s" : ""} · Graine ${r.seeds.join(", ")}</option>`).join("")}</select>
 <button class="watch" id="expand">Tout déplier</button></div>${detail(selected)}<p class="muted">Un tiret indique une mesure indisponible. La note graduée par mission apparaît uniquement lorsque le barème la fournit.</p>`,
    `<a class="back" href="#resultats">${line("back")} Tous les résultats</a>`,
  );
}
const meters = (value) =>
  value.toLocaleString("fr-FR", { minimumFractionDigits: 3, maximumFractionDigits: 3 }) + " m";
function sensorReadout(sample) {
  const [x, y, z] = sample.point;
  return `<div class="reading"><strong>A</strong><div><b>Image du mât</b><span>Pixel choisi · u = ${sample.u}, v = ${sample.v}</span></div></div>
  <div class="reading"><strong>B</strong><div><b>Profondeur optique</b><span>${meters(sample.depth)}</span></div></div>
  <div class="reading"><strong>C</strong><div><b>Point dans le repère du robot</b><span>x = ${meters(x)}<br>y = ${meters(y)}<br>z = ${meters(z)}</span></div></div>`;
}
function sensorDemo() {
  const demo = DATA.sensors;
  if (!demo) return "";
  return `<section class="demo"><h3>Un pixel, trois niveaux d’information</h3>
  <p>Choisissez une surface pour lire les mesures de la même prise de vue. Les noms et le viseur servent de légende au lecteur. Le modèle reçoit l’image sans ces indications.</p>
  <div class="targets" role="group" aria-label="Surface observée">${demo.samples.map((s, i) => `<button data-sample="${i}" aria-pressed="${i === 0}">${esc(s.label)}</button>`).join("")}</div>
  <div class="sensor-pair"><div class="camera"><img src="assets/mast.png" width="640" height="480" alt="Caméra du mât devant trois cubes de couleur sur une table"><span class="reticle" aria-hidden="true"></span></div>
  <div id="measurements" aria-live="polite"></div></div>
  <small>Capture MuJoCo hors classement · 640 × 480 pixels · robot à l’arrêt</small></section>`;
}
function showSample(i) {
  const s = DATA.sensors.samples[i];
  const marker = document.querySelector(".reticle");
  marker.style.left = (100 * (s.u + 0.5)) / 640 + "%";
  marker.style.top = (100 * (s.v + 0.5)) / 480 + "%";
  document
    .querySelectorAll("[data-sample]")
    .forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.sample) === i)));
  document.querySelector("#measurements").innerHTML = sensorReadout(s);
}
function scanDiagram() {
  if (!DATA.sensors) return "";
  const { ranges, angle_increment, max_range } = DATA.sensors.lidar;
  const samples = ranges
    .map((d, i) => {
      if (d >= max_range) return "";
      const theta = i * angle_increment;
      const x = 180 - 34 * d * Math.sin(theta),
        y = 180 - 34 * d * Math.cos(theta);
      return `<path d="M180 180 L${x} ${y}" stroke="#61ddca" opacity=".09"/><circle cx="${x}" cy="${y}" r="2" fill="#40e7c2"/>`;
    })
    .join("");
  return `<div class="sensor-pair scan"><svg viewBox="0 0 360 360" role="img" aria-label="Balayage LiDAR de la pièce vue de dessus, avec le robot au centre et son avant vers le haut">
  ${[1, 2, 3, 4].map((d) => `<circle cx="180" cy="180" r="${34 * d}" fill="none" stroke="#39616b" stroke-dasharray="3 4"/>`).join("")}
  ${samples}<path d="M180 166l9 23-9-5-9 5Z" fill="white"/><path d="M180 166V${180 - 34 * ranges[0]}" stroke="#ffd679" stroke-width="2.5"/>
  <g fill="#d9f6f0" font-size="13" text-anchor="middle"><text x="180" y="25">Avant · +x</text><text x="180" y="345">Arrière</text><text x="46" y="185">Gauche · +y</text><text x="322" y="185">Droite</text></g></svg>
  <div><h3>Ce que détecte le LiDAR</h3><p>Le robot est au centre. Les points verts indiquent les premiers obstacles détectés dans chaque direction. Les cercles sont espacés d’un mètre.</p>
  <p>Le rayon jaune passe sous le plateau. Il atteint le mur à <b>${meters(ranges[0])}</b> devant le robot. Une voie libre à hauteur du capteur peut donc rester dangereuse pour le bras.</p></div></div>`;
}
function method() {
  return page(
    "Méthodologie",
    "RoboBench mesure les décisions d’un modèle multimodal aux commandes d’un robot simulé.",
    `<div class="prose"><h2>Qui pilote quoi ?</h2><p>Le modèle choisit ses actions à partir des caméras du mât et du poignet. Les contrôleurs commandent la base à roues, le bras UR10e et la pince Robotiq 2F-85. MuJoCo simule les contacts et les prises. Un juge indépendant mesure le résultat.</p>
 <p>Les films de référence montrent un contrôleur qui connaît la scène. Ils servent à vérifier la faisabilité des missions et restent hors classement.</p>
 <h2>Trois niveaux d’assistance</h2>
 <p>Que gagne un modèle quand le robot l’aide à mesurer son environnement ? Pour le savoir, on conserve la mission, les commandes et les critères de réussite. Chaque niveau ajoute des outils au précédent. L’effort de raisonnement du modèle se règle séparément.</p>
 ${sensorDemo()}
 <h3>A · Vision couleur</h3>
 <p>Le modèle choisit quand consulter la caméra du mât pour situer les objets ou celle du poignet pour vérifier une prise. Il connaît l’état du bras et de la pince. L’odométrie estime le déplacement de la base à partir de la rotation des roues.</p>
 <p>Pour saisir le cube rouge, il peut comparer sa taille apparente à celle de la pince et changer de point de vue. Il doit estimer la distance et la hauteur à partir de ces indices. Un pixel donne une direction de visée, sans fournir la profondeur.</p>
 <h3>B · Profondeur à la demande</h3>
 <p>Après une observation, le modèle choisit une colonne <b>u</b> et une ligne <b>v</b> dans la dernière image de cette caméra. L’origine est en haut à gauche. L’outil <code>get_depth_at_pixel</code> lui donne la profondeur de la première surface visible à ce pixel, en mètres le long de l’axe optique.</p>
 <p>En visant le cube puis la table, il obtient deux mesures. Leur différence ne donne pas directement la hauteur du cube, car la caméra regarde la table en biais. Après un mouvement, il faut reprendre une image pour actualiser les mesures.</p>
 <h3>C · Géométrie et LiDAR</h3>
 <p>Avec <code>get_point_in_robot_frame</code>, le robot combine le pixel, sa profondeur et la pose de la caméra au moment de la capture. Il renvoie trois coordonnées en mètres. L’axe <b>x</b> pointe vers l’avant du robot, <b>y</b> vers sa gauche et <b>z</b> vers le haut. Un y négatif situe le point à droite.</p>
 <p>Le point mesuré se trouve sur la face visible. Pour centrer la pince, le modèle doit encore estimer le centre de l’objet, choisir l’orientation des doigts et éviter les obstacles pendant l’approche.</p>
 <p>Le LiDAR complète les deux caméras. Il mesure les distances autour du châssis dans un plan horizontal à 32 cm du sol. Le balayage couvre 360° en 180 directions, avec une portée de 8 m.</p>
 ${scanDiagram()}
 <p>À chaque niveau, le modèle reste responsable de la stratégie et du choix des mouvements. Les outils ne lui donnent ni le nom des objets, ni leur centre réel, ni un trajet autonome vers la cible.</p>
 <h2>Lire les résultats</h2><p>La v4.3 compte 29 missions. ${missions.length > 29 ? "Les missions suivantes sont des pilotes de la v5, hors classement." : ""} Chaque film conserve sa version. La v1 compte dix missions, la v2 vingt. En v2, la mission 20 désigne la chambre. Plusieurs scènes ont évolué depuis.</p>
 <p>Le verdict strict indique si toutes les exigences sont remplies. Depuis le barème v3.1, une note graduée mesure aussi la progression et les pénalités. Chaque mission contribue à parts égales. Le score global et le radar attendent une série complète.</p>
 <p>Les essais Codex incluent son orchestration. La boucle générique est évaluée séparément. Un essai par mission sur une scène fixe ne mesure ni la variabilité du modèle ni sa généralisation.</p>
 <h2>Revoir un essai</h2><p>À gauche, la vue extérieure montre le robot dans la scène. À droite, les caméras du mât et du poignet montrent le même instant. Seules les deux caméras embarquées sont accessibles aux agents.</p>
 ${fullSet ? `<p>${referenceLink} couvrent le parcours complet, graine 42. Chaque seconde de mouvement à l’écran représente trois secondes de simulation. Le compteur affiche le temps simulé. Une courte pause au début et à la fin permet de lire la consigne et le résultat.</p>` : ""}
 <p>Les montages historiques conservent leur vitesse d’origine. Certaines attentes y sont raccourcies. La durée du film diffère du temps réel et du temps simulé.</p></div>`,
  );
}
function route() {
  if (dialog.open) dialog.close();
  const [tab, key, id] = location.hash.slice(1).split("/");
  const current = { mission: "missions", modele: "resultats" }[tab] || tab || "accueil";
  document
    .querySelectorAll("nav a")
    .forEach((a) =>
      a.hash === "#" + current
        ? a.setAttribute("aria-current", "page")
        : a.removeAttribute("aria-current"),
    );
  const pages = {
    missions: catalog,
    resultats: results,
    methode: method,
    videos: library,
    mission: () => (missions[+key - 1] ? mission(missions[+key - 1]) : catalog()),
    modele: () => modelPage(key, id),
  };
  app.innerHTML = Object.hasOwn(pages, tab) ? pages[tab]() : home();
  if (document.querySelector("#measurements")) {
    showSample(0);
    document
      .querySelectorAll("[data-sample]")
      .forEach((b) => (b.onclick = () => showSample(Number(b.dataset.sample))));
  }
  if (tab === "videos") {
    const who = document.querySelector("#who");
    if (fullSet && key === "references") who.value = "latest";
    who.onchange = () => {
      history.replaceState(null, "", who.value === "latest" ? "#videos/references" : "#videos");
      movies();
    };
    document.querySelector("#edition").onchange = movies;
    movies();
  }
  document.title =
    app.querySelector("h1").textContent.replace(/\.$/, "") +
    (current === "accueil" ? " · Robotique expérimentale" : " · RoboBench");
  turn();
  if (document.querySelector("#list")) {
    document.querySelector("#search").oninput = filter;
    document.querySelector("#category").onchange = filter;
    filter();
  }
  if (document.querySelector("#results")) {
    const filmFilter = document.querySelector("#withFilms");
    if (filmFilter)
      filmFilter.onclick = () => {
        const enabled = filmFilter.getAttribute("aria-pressed") !== "true";
        filmFilter.setAttribute("aria-pressed", String(enabled));
        history.replaceState(null, "", enabled ? "#resultats/videos" : "#resultats");
        filterResults();
        labelCells();
      };
    app.querySelectorAll("select").forEach(
      (x) =>
        (x.onchange = () => {
          filterResults();
          labelCells();
        }),
    );
    filterResults();
  }
  if (document.querySelector("#config")) {
    document.querySelector("#config").onchange = (e) =>
      (location.hash = "modele/" + key + "/" + e.target.value);
    document.querySelector("#expand").onclick = (e) => {
      const expand = !!app.querySelector("details:not([open])");
      app.querySelectorAll("details").forEach((d) => (d.open = expand));
      e.target.textContent = expand ? "Tout replier" : "Tout déplier";
    };
  }
  labelCells();
  scrollTo(0, 0);
}
app.addEventListener("click", (e) => {
  const k = e.target.closest("[data-film]");
  if (!k || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  film(k.dataset.film);
});
dialog.addEventListener("close", () => player.replaceChildren());
dialog.addEventListener("click", (e) => {
  if (e.target === dialog) dialog.close();
});
window.addEventListener("hashchange", route);
route();
