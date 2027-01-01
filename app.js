"use strict";
const { missions, series, clips } = DATA;
const stills = Object.values(clips).every((v) => !v.src);
const fullSet = missions.every((m) => clips[m.ref]?.src);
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
  esc(s.model);
const agent = (s) =>
  s.agent === "native/codex" ? "Codex" : s.agent === "generic" ? "Boucle générique" : esc(s.agent);
const pair = (s) => encodeURIComponent(s.model + "~" + s.effort);
const homeStats = [
  [missions.length, "missions", "box"],
  [new Set(missions.map(m => m.chapter)).size, "chapitres", "chip"],
  [Object.keys(clips).length, stills ? "aperçus" : "vidéos", "film"],
];
function highlights() {
  const films = missions.filter(m => clips[m.ref]?.chapters?.length && clips[m.ref].src);
  if (!films.length) return "";
  return `<section class="wrap block">
    <div class="heading"><h2>Parcours en vidéo</h2><a href="#videos/references">Toutes les vidéos ${line("right")}</a></div>
    <div class="spotlights">${films.reverse().map(m => {
      const v = clips[m.ref];
      return `<article><button data-film="${m.ref}" aria-label="Voir le film · ${esc(m.title)}">
        <img src="${esc(v.cover)}" alt=""><span class="play">${line("play", 20)}</span></button>
        <div><div class="category">M${pad(m.n)} · ${v.chapters.length} chapitres · ${time(v.duration)}</div>
        <h3><a href="#mission/${m.n}">${esc(m.title)} ${line("right", 17)}</a></h3><p>${esc(m.goal)}</p></div></article>`;
    }).join("")}</div></section>`;
}
function home() {
  return `<section class="hero"><div class="wrap stage">
  <div class="intro"><div class="kicker"><i></i> Benchmark de robotique · Open source</div>
  <h1>Robo<em>On</em>Task</h1>
  <p>Une IA peut-elle ranger une chambre, récolter des fruits ou bâtir un mur à partir de ce que voit un robot ?</p>
  <div class="actions"><a class="btn primary" href="#missions">Explorer les missions ${line("right")}</a>
  <a class="btn outline" href="#videos/references">${line("play")} Voir les vidéos</a></div>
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
  ${highlights()}
  <section class="wrap block">
   <div class="heading"><h2>Situations de terrain</h2><a href="#missions">Toutes les missions ${line("right")}</a></div>
   <p class="muted">Les démonstrations sont pilotées par un programme qui connaît la scène. Elles montrent ce que le robot peut faire en simulation.</p>
   <div class="grid featured">${missions.filter(m => m.field).map(card).join("")}</div>
  </section>
  ${series.length ? `<section class="wrap block lower"><div class="heading"><h2>Derniers essais</h2><a href="#resultats">Tous les résultats ${line("right")}</a></div>
    ${table([...series].reverse().slice(0, 3))}</section>` : ""}`;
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
  const key = m.ref,
    v = clips[key];
  return `<article class="card">
   <a href="#mission/${m.n}"><div class="thumb">${v ? `<img loading="lazy" src="${v.cover}" alt="">` : ""}<span class="num">M${pad(m.n)}</span></div>
   <div class="caption"><div class="category">${esc(m.category)}</div><h3>${esc(m.title)}</h3>${m.field ? `<p class="question">${esc(m.field[0])}</p>` : ""}</div></a>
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
      ? `Sept chapitres, des premiers repérages aux constructions en équilibre. Le tunnel est filmé en temps réel, le circuit mobile à vitesse variable et les autres missions à ×3. ${referenceLink}`
      : "Parcourez les missions par catégorie ou recherchez un exercice.",
    `<div class="filters"><label>${line("search")}<input id="search" type="search" aria-label="Rechercher une mission" placeholder="Rechercher une mission"></label>
 <select id="category" aria-label="Catégorie">${cats.map((c) => `<option value="${c}">${c === "Toutes" ? "Toutes les catégories" : c}</option>`).join("")}</select>
 <select id="chapter" aria-label="Chapitre"><option value="">Tous les chapitres</option>${chapters().map(([n, name]) => `<option value="${n}">${n} · ${esc(name)}</option>`).join("")}</select>
 <span id="count" aria-live="polite"></span></div><div id="list"></div>`,
  );
}
function chapters() {
  return [...new Map(missions.map(m => [m.chapter, m.chapterTitle]))].sort(([a],[b]) => a-b);
}
function filter() {
  const fold = (s) =>
    s
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  const q = fold(document.querySelector("#search").value),
    c = document.querySelector("#category").value,
    chapter = document.querySelector("#chapter").value;
  const found = missions.filter(
    (m) =>
      (!chapter || String(m.chapter) === chapter) && (c === "Toutes" || c === m.category) &&
      fold("M" + pad(m.n) + " " + m.title + " " + m.goal + " " + m.category + " " + m.chapterTitle + " " + m.equipment + " " + (m.field?.[0] || "")).includes(q),
  );
  document.querySelector("#count").textContent = found.length + " / " + missions.length;
  document.querySelector("#list").innerHTML =
    chapters().map(([n, title]) => {
      const group = found.filter(m => m.chapter === n);
      return group.length ? `<section class="chapter"><h2><span>${pad(n)}</span>${esc(title)}</h2><div class="grid">${group.map(card).join("")}</div></section>` : "";
    }).join("") || '<p class="empty">Aucune mission trouvée.</p>';
}
function library() {
  return page(
    stills ? "Galerie" : "Vidéos de référence",
    "Le contrôleur de référence connaît la scène. La vue en coupe du tunnel suit le coude en temps réel. Le circuit des sept œufs se déroule à vitesse variable. Les autres films sont accélérés ×3.",
    `<div class="grid" id="movies">${missions.filter(m => clips[m.ref]).map(m => {
      const v = clips[m.ref];
      return `<button class="card" data-film="${m.ref}"><div class="thumb"><img loading="lazy" src="${v.cover}" alt=""><span class="num">M${pad(m.n)}</span><span class="play">${line("play",18)}</span></div>
      <div class="caption"><div class="category">${esc(m.category)}${v.src ? " · " + time(v.duration) : ""}</div><h3>${esc(m.title)}</h3></div></button>`;
    }).join("")}</div>`,
  );
}
function circuitPage(tunnel = false) {
  const number = tunnel ? 51 : 50;
  const {src, duration, chapters, cover} = clips[`ref5-${number}`];
  const title = tunnel ? "La grille du tunnel · V4" : "Le parcours des sept œufs";
  const marks = chapters.map(([at, name]) =>
    `<button data-seek="${at}"><span>${Math.floor(at / 60)}:${pad(Math.floor(at % 60))}</span>${esc(name)}</button>`
  ).join("");
  return page(
    title,
    tunnel ? "Après deux virages à 90°, le FR3 saisit un cube au sol à droite. Il en récupère treize autres derrière la grille et range les quatorze dans sa poche." : "Un Franka FR3 mobile rapporte chaque œuf sur le support de sa couleur. Les sept allers-retours se déroulent dans la même simulation, sans remise à zéro.",
    `<div class="agility-view${tunnel ? " tunnel-view" : ""}">
      <div class="agility-film">
        <video aria-label="${title}" poster="${esc(cover)}" controls playsinline muted preload="metadata" src="${esc(src)}"></video>
        <div class="filmbar"><span aria-live="polite">${time(duration)} · ${tunnel ? "Temps réel" : "Vitesse variable"}</span>
          <a download href="${esc(src)}">${line("download")} MP4</a></div>
      </div>
      <div class="agility-list" role="group" aria-label="Chapitres de la mission">${marks}</div>
    </div>
    <p class="desc">${tunnel ? "Le repère turquoise suit le coude. Pour la prise au sol, le FR3 décale son coude de 28 cm vers la droite. La caméra de la pince montre le cube entre les doigts. Pour saisir le cube du haut, il déporte son coude de 18 cm vers la gauche sous le renfort rouge. La coupe masque une partie du tunnel à l’image. Les parois restent solides dans la simulation MuJoCo." : "Le contrôleur de référence connaît la scène. À droite, les caméras avant et du poignet montrent ce que le robot peut observer. Seule la vue extérieure à gauche masque parfois des parois. Elles restent solides dans MuJoCo. La simulation contrôle les contacts et les déposes avec des œufs rigides. Les seuils de fragilité restent expérimentaux."}</p>`,
    `<a class="back" href="#videos/references">${line("back")} Vidéothèque</a><div class="category"><a href="#mission/${number}">Mission ${number} · FR3 mobile · Référence ${tunnel ? "V4" : "v15"}</a></div>`
  );
}
function bindCircuit(video) {
  const marks = [...app.querySelectorAll("[data-seek]")];
  const status = app.querySelector(".filmbar span");
  const update = () => {
    const active = marks.filter(b => Number(b.dataset.seek) <= video.currentTime + 0.001).pop();
    if (active && active.getAttribute("aria-current") !== "true") {
      const list = active.parentElement;
      const top = active.getBoundingClientRect().top - list.getBoundingClientRect().top;
      if (top < 0 || top + active.offsetHeight > list.clientHeight)
        list.scrollTop += top - (list.clientHeight - active.offsetHeight) / 2;
    }
    marks.forEach(b => b.setAttribute("aria-current", String(b === active)));
  };
  const failed = () => { status.textContent = "Lecture interrompue. Ouvrez le fichier MP4."; };
  video.addEventListener("error", failed);
  video.addEventListener("timeupdate", update);
  video.addEventListener("seeked", update);
  marks.forEach(b => b.onclick = () => {
    video.currentTime = Number(b.dataset.seek);
    video.play().catch(e => { if (e.name !== "AbortError") failed(); });
  });
  update();
}
function filmTitle(key) {
  const m = missions.find(m => m.ref === key);
  return `M${pad(m.n)} · ${esc(m.title)} · ${esc(clips[key].label)}`;
}
function film(key) {
  const v = clips[key];
  if (!v) return;
  if (key === "ref5-51" && v.src) {
    location.hash = "videos/tunnel";
    return;
  }
  if (key === "ref5-50" && v.src) {
    location.hash = "videos/agilite";
    return;
  }
  document.querySelector("#film-title").innerHTML = filmTitle(key);
  if (!v.src) {
    player.innerHTML = `<img style="display:block;width:100%;max-height:75vh;object-fit:contain" src="${v.cover}" alt="Aperçu de la simulation">`;
    dialog.showModal();
    return;
  }
  player.innerHTML = `<video controls autoplay muted playsinline preload="metadata" poster="${v.cover}" src="${v.src}"></video>
 <div class="filmbar"><span>${time(v.duration)} · Contrôleur de référence</span><a download href="${v.src}">${line("download")} MP4</a></div>`;
  player.querySelector("video").addEventListener("error", () => {
    const status = player.querySelector(".filmbar span");
    if (status) status.textContent = "Lecture interrompue. Ouvrez le fichier MP4.";
  });
  dialog.showModal();
}
function fieldNote(m) {
  if (!m.field) return "";
  const [question, proof, limit, source, url] = m.field;
  return `<aside class="field-note"><h3>${esc(question)}</h3><p>${esc(proof)}</p>
    <p><b>Limite de la simulation</b> · ${esc(limit)}</p>
    <a class="link" href="${esc(url)}" target="_blank" rel="noopener noreferrer">Cas de terrain · ${esc(source)} ↗</a></aside>`;
}
function mission(m) {
  const index = missions.indexOf(m);
  const previous = missions[index - 1], next = missions[index + 1];
  const v = clips[m.ref];
  const runs = series.filter((s) =>
    s.trials.some((t) => t.n === m.n && (!t.title || t.title === m.title)),
  );
  return page(
    esc(m.title),
    esc(m.goal),
    `<p class="equipment">${esc(m.equipment)}</p><div class="columns"><div>
 ${v ? `<button class="preview" data-film="${m.ref}"><img src="${v.cover}" alt="Afficher la référence"><span class="play">${line("play", 26)}</span></button>` : ""}
 ${v ? `<p class="muted">Référence scriptée · scène connue · ${m.n === 50 ? "v15 · 3 vues · 7 chapitres · vitesse variable" : m.n === 51 ? "V4 · vue en coupe · 19 chapitres · temps réel" : "trois vues à ×3"} · ${time(v.duration)}</p>` : ""}
 ${v && m.n === 35 ? "<p>Le robot suit un plan prédéterminé de 20 pierres. L’IA reste libre de choisir les pierres, leur ordre et leur emplacement.</p>" : ""}${[36, 37, 38].includes(m.n) ? "<p>Le septième axe permet de déplacer le coude sans déplacer la pince. Le juge contrôle aussi le retour. Les marges mesurées dépendent des formes de collision du simulateur.</p>" : ""}${m.n >= 39 && m.n <= 42 ? "<p>Le juge vérifie les contacts des deux doigts et la sortie de toute la pièce. La vue extérieure du film rend certaines parois transparentes. Le pilote dispose des images originales du mât et du poignet.</p>" : ""}${m.n === 42 ? "<p>Le bloc simulé reste rigide. La limite d’effort est un seuil expérimental.</p>" : ""}${[43,44,45].includes(m.n) ? "<p>La coque simulée reste rigide. Le juge détecte un dommage si un doigt dépasse 10 N pendant 20 ms de suite ou si la vitesse normale d’impact dépasse 0,8 m/s. Ces seuils expérimentaux ne prédisent pas la rupture d’une coquille réelle.</p>" : ""}${m.n === 50 ? "<h2>Barème sur 100</h2><p>Chaque dépose valide rapporte 14 points. Réunir les sept œufs ajoute 2 points. Le robot dispose de 45 minutes simulées. Les seuils de fragilité sont expérimentaux.</p>" : ""}${fieldNote(m)}</div>
 <div class="panel"><div class="category">Consigne reçue par l’agent</div><p class="brief">${esc(m.prompt)}</p>
 ${m.n === 22 && DATA.coffee ? '<img class="coffee" alt="Disposition cible du café" src="assets/coffee.png">' : ""}
 <div class="facts"><span><b>${m.actions}</b> actions maximum</span><span><b>${m.n === 50 ? "12 h" : m.n === 51 ? "3 h" : time(m.seconds)}</b> durée limite</span></div></div></div>
 ${runs.length ? `<div class="heading"><h2>Essais IA</h2></div>${table(runs, m.n)}` : ""}
 <div class="heading">${previous ? `<a href="#mission/${previous.n}">${line("back")} Mission précédente</a>` : "<span></span>"}
 ${next ? `<a href="#mission/${next.n}">Mission suivante ${line("right")}</a>` : ""}</div>`,
    `<a class="back" href="#missions">${line("back")} Missions</a><div class="category">M${pad(m.n)} · ${esc(m.category)} · ${esc(m.chapterTitle)}</div>`,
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
  const title = esc(t.title || missions.find(m => m.n === t.n)?.title);
  const caption = compact ? "Voir le film" : `M${pad(t.n)} · ${title}`;
  return `<a class="movie-link" href="${clip.src}" data-film="${t.video}" aria-label="Lire la vidéo de l’essai · ${title}">${line("play", 15)}<span>${caption}</span>${compact ? "" : badge(t)}</a>`;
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
           .filter((t) => t.n === n && (!t.title || t.title === missions.find(m => m.n === n)?.title))
           .map((t) => row(s, t))
           .join("")
       : row(s) + movieRow(s),
   )
   .join("")}</tbody></table></div>`;
}
function results() {
  if (!series.length) return page("Résultats", "Aucune série IA publiée pour le parcours actuel.",
    `<div class="panel"><h2>Explorer les missions</h2><p>Le contrôleur de référence sert à vérifier la faisabilité des tâches. Les vidéos présentent ses démonstrations.</p><div class="actions"><a class="btn primary" href="#missions">Voir les missions ${line("right")}</a><a class="btn outline" href="#methode">Comprendre les mesures</a></div></div>`);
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
 )}${!series.some(s => s.trials.some(t => t.video)) ? "" : `<button id="withFilms" aria-pressed="${location.hash === "#resultats/videos"}" class="movie-link">${line("play", 14)} Séries avec vidéo</button>`}</div>
 <div id="results"></div><p class="muted">Les séries incomplètes restent hors classement.</p>`,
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
    title = esc(t.title || missions.find(m => m.n === t.n)?.title);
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
  <small>Exemple de capture MuJoCo · 640 × 480 pixels · robot à l’arrêt</small></section>`;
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
    "RoboOnTask mesure les décisions d’un modèle multimodal aux commandes d’un robot simulé.",
    `<div class="prose"><h2>Qui pilote quoi ?</h2><p>Le modèle choisit ses actions à partir des caméras du mât et du poignet. Les missions 36 à 45 utilisent le Franka FR3 à sept axes avec la pince Franka Hand. Le modèle peut décaler le coude tout en maintenant la pince au même point. Les missions 50 et 51 associent le FR3 à une base mobile. Les autres postes utilisent le bras UR10e, parfois monté sur une base à roues. La pince Robotiq 2F-85 équipe les missions 1 à 30 et la 48. Le tiroir dispose aussi d’une caméra latérale. Les missions 31 à 34 utilisent une pince expérimentale à effort régulé et la 35 une pince de 120 mm sur socle fixe. MuJoCo simule les contacts et les prises. Un juge indépendant mesure le résultat.</p>
 <p>Les films de référence montrent un contrôleur qui connaît la scène. Ils servent à vérifier la faisabilité des missions et ne mesurent pas les performances d’un modèle.</p>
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
 <h2>Lire les résultats</h2><p>Le catalogue réunit ${missions.length} missions. Les missions 10, 24 et 28 ont été raccourcies. Leurs anciens scores ne sont pas comparables. Sur ces trois missions, une réussite rapporte 100 points et une réalisation incomplète en rapporte au plus 95. Les résultats des anciennes versions restent séparés du parcours actuel.</p>
 <p>Le verdict strict indique si toutes les exigences sont remplies. La note par mission mesure la progression et les pénalités. Le temps, le nombre de commandes et le coût disponible sont présentés séparément. Seules les séries complètes donnent lieu à un score global et à un radar.</p>
 <p>Les essais Codex incluent son orchestration. La boucle générique est évaluée séparément. Un essai par mission sur une scène fixe ne mesure ni la variabilité du modèle ni sa généralisation.</p>
 <h2>Revoir un essai</h2><p>À gauche, la vue extérieure montre le robot dans la scène. À droite, les caméras du mât et du poignet montrent le même instant. Seules les deux caméras embarquées sont accessibles aux agents.</p>
 ${fullSet ? `<p>${referenceLink} couvrent le parcours complet, graine 42. Le tunnel se déroule en temps réel et le circuit des sept œufs à vitesse variable. Pour les autres films, une seconde de mouvement à l’écran représente trois secondes de simulation. Le compteur affiche le temps simulé. Une courte pause au début et à la fin permet de lire la consigne et le résultat.</p>` : ""}
</div>`,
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
    videos: key === "tunnel" && clips["ref5-51"]?.src ? () => circuitPage(true)
      : key === "agilite" && clips["ref5-50"]?.src ? circuitPage : library,
    mission: () => {
      const current = missions.find(m => m.n === +key);
      return current ? mission(current) : catalog();
    },
    modele: () => modelPage(key, id),
  };
  app.innerHTML = Object.hasOwn(pages, tab) ? pages[tab]() : home();
  const circuit = app.querySelector(".agility-film video");
  if (circuit) bindCircuit(circuit);
  if (document.querySelector("#measurements")) {
    showSample(0);
    document
      .querySelectorAll("[data-sample]")
      .forEach((b) => (b.onclick = () => showSample(Number(b.dataset.sample))));
  }
  document.title =
    app.querySelector("h1").textContent.replace(/\.$/, "") +
    (current === "accueil" ? " · Robotique expérimentale" : " · RoboOnTask");
  turn();
  if (document.querySelector("#list")) {
    document.querySelector("#search").oninput = filter;
    document.querySelector("#category").onchange = filter;
    document.querySelector("#chapter").onchange = filter;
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
