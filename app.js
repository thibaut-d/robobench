"use strict";
const { missions, series, clips } = DATA;
const stills = Object.values(clips).every((v) => !v.src);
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
   <div class="grid featured">${[20, 28, 24, 29].map((n) => card(missions[n - 1])).join("")}</div>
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
   <div class="caption"><div class="category">${esc(m.category)}</div><h3>${esc(m.title)}</h3></div></a>
   ${v ? `<button class="play" data-film="${key}" aria-label="Voir la scène ${esc(m.title)}">${line("play", 18)}</button>` : ""}</article>`;
}
function page(title, desc, body, back = "") {
  return `<section class="wrap page">${back}<h1>${title}</h1><p class="desc">${desc}</p>${body}</section>`;
}
function catalog() {
  const cats = ["Toutes", ...new Set(missions.map((m) => m.category))];
  return page(
    "Les missions",
    "29 missions en v4.3 · Les démonstrations disponibles sont identifiées par version.",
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
    stills ? "Aperçus des simulations de référence et des essais Astra. Les vidéos complètes sont disponibles uniquement en local." : "Les films de référence et les essais des modèles conservent leur montage d’origine.",
    `<div class="filters"><select id="who" aria-label="Contrôleur"><option value="">Tous les contrôleurs</option><option value="ref">Contrôleur de référence</option><option value="astra">Astra</option></select>
 <select id="edition" aria-label="Version"><option value="">Toutes les versions</option>${versions.map((v) => `<option>${v}</option>`).join("")}</select>
 <span id="count" aria-live="polite"></span></div><div class="grid" id="movies"></div>`,
  );
}
function movies() {
  const who = document.querySelector("#who").value,
    version = document.querySelector("#edition").value;
  const found = Object.entries(clips)
    .filter(
      ([k, v]) =>
        (!version || v.version === version) && (!who || (who === "astra") === k.startsWith("astra")),
    )
    .sort((a, b) => b[1].version.localeCompare(a[1].version));
  document.querySelector("#count").textContent = found.length + " / " + Object.keys(clips).length;
  document.querySelector("#movies").innerHTML =
    found
      .map(([k, v]) => {
        const [role, ver, title, extra] = filmTitle(k).split(" · ");
        const mission = k === "visitor" ? 24 : Number(k.split("-").pop());
        return `<button class="card" data-film="${k}"><div class="thumb"><img loading="lazy" src="${v.cover}" alt=""><span class="num">M${pad(mission)} · ${ver}</span><span class="play">${line("play", 18)}</span></div>
  <div class="caption"><div class="category">${role}${v.src ? " · "+time(v.duration) : ""}</div><h3>${title}</h3>${extra && v.src ? `<small>${extra}</small>` : ""}</div></button>`;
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
  player.innerHTML = `<video controls autoplay playsinline preload="metadata" poster="${v.cover}" src="${v.src}"></video>
 <div class="filmbar"><span>${time(v.duration)} · ${key.startsWith("astra") ? "Essai avec Codex" : "Contrôleur de référence"}</span><a download href="${v.src}">${line("download")} MP4</a></div>`;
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
 <p class="muted">Le contrôleur de référence connaît la scène. Les films historiques peuvent montrer une consigne ou un aménagement antérieurs à la v4.3.</p></div>
 <div class="panel"><div class="category">Consigne v4.3 · en qualification</div><p>${esc(m.prompt)}</p>
 ${m.n === 22 && DATA.coffee ? '<img class="coffee" alt="Disposition cible du café" src="assets/coffee.png">' : ""}
 <div class="facts"><span><b>${m.actions}</b> actions maximum</span><span><b>${time(m.seconds)}</b> durée limite</span></div></div></div>
 <div class="heading"><h2>Essais historiques</h2></div>
 ${runs.length ? table(runs, m.n) : "<p>Aucun essai archivé pour cette mission.</p>"}
 <div class="heading">${m.n > 1 ? `<a href="#mission/${m.n - 1}">${line("back")} Mission précédente</a>` : "<span></span>"}
 ${m.n < 29 ? `<a href="#mission/${m.n + 1}">Mission suivante ${line("right")}</a>` : ""}</div>`,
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
function table(rows, n) {
  const row = (
    s,
    t,
  ) => `<tr><td><a href="#modele/${pair(s)}/${s.id}">${model(s)} ${line("right", 14)}</a><small>${agent(s)} · ${s.date}</small></td>
 <td>${esc(s.rubric)}${s.local ? " · pilote" : ""}</td><td>${effort(s.effort)}</td><td>${s.level}</td><td>${t ? t.seed : s.seeds.join(", ")}</td>
 ${
   t
     ? `<td>${badge(t)}</td><td>${fmt(t.points)}</td><td>${t.video ? `<button class="watch" data-film="${t.video}">${line("play", 14)} Voir</button>` : "—"}</td>`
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
       : row(s),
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
 )}</div>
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
  const rows = series.filter((s) =>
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
 <div><p>Graine ${t.seed} · ${esc({ finished: "Réponse soumise", budget: "Budget épuisé", abandoned: "Abandon", interrupted: "Interruption" }[t.status] || t.status)} · ${v ? (v.src ? "Film disponible" : "Aperçu") : "Film indisponible"}</p>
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
function method() {
  return page(
    "Méthodologie",
    "RoboBench mesure les décisions d’un modèle multimodal aux commandes d’un robot simulé.",
    `<div class="prose"><h2>Qui pilote quoi ?</h2><p>Le modèle choisit ses actions à partir des caméras du mât et du poignet. Les contrôleurs commandent la base à roues, le bras UR10e et la pince Robotiq 2F-85. MuJoCo simule les contacts et les prises. Un juge indépendant mesure le résultat.</p>
 <p>Les films de référence montrent un contrôleur qui connaît la scène. Ils servent à vérifier la faisabilité des missions et restent hors classement.</p>
 <h2>Trois niveaux d’assistance</h2><p><b>A · Vision</b> — Images RGB, état du robot et commandes élémentaires.</p><p><b>B · Profondeur</b> — Distance mesurée à un pixel de l’image.</p><p><b>C · Géométrie</b> — Coordonnées 3D dans le repère du robot et LiDAR.</p>
 <h2>Lire les résultats</h2><p>Le catalogue décrit les 29 missions v4.3 en qualification. Chaque film conserve sa version. La v1 compte dix missions, la v2 vingt. En v2, la mission 20 désigne la chambre. Les versions suivantes comptent 29 missions et plusieurs scènes ont évolué.</p>
 <p>Le verdict strict indique si toutes les exigences sont remplies. Depuis le barème v3.1, une note graduée mesure aussi la progression et les pénalités. Chaque mission contribue à parts égales. Le score global et le radar attendent une série complète.</p>
 <p>Les essais Codex incluent son orchestration. La boucle générique est évaluée séparément. Un essai par mission sur une scène fixe ne mesure ni la variabilité du modèle ni sa généralisation.</p>
 <h2>Revoir un essai</h2><p>Les trois vues synchronisées réunissent la caméra extérieure, le mât et le poignet. Les montages historiques conservent leur vitesse d’origine. Certaines attentes sont raccourcies. La durée du film diffère du temps réel et du temps simulé.</p></div>`,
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
  if (tab === "videos") {
    app.querySelectorAll("select").forEach((x) => (x.onchange = movies));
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
  if (k) film(k.dataset.film);
});
dialog.addEventListener("close", () => player.replaceChildren());
dialog.addEventListener("click", (e) => {
  if (e.target === dialog) dialog.close();
});
window.addEventListener("hashchange", route);
route();

