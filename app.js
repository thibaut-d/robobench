"use strict";
const { missions, series, clips } = DATA;
const hasFilms = missions.some(m => clips[m.ref]?.src);
const referenceLink = '<a class="movie-link" href="#missions">Voir les démonstrations</a>';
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
    play: hasFilms ? "M7 4v16l13-8Z" : "M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6",
    download: "M12 2v13m-5-5 5 5 5-5M3 16v5h18v-5",
  }[name] +
  '"/></svg>';
const pad = (n) => String(n).padStart(2, "0"),
  fmt = (n) => (n == null ? "—" : Number(n).toLocaleString("fr-FR", { maximumFractionDigits: 2 }));
const time = (s) =>
  s == null ? "—" : Math.floor(Math.round(s) / 60) + " min " + pad(Math.round(s) % 60) + " s";
const durationLabel = seconds => {
  if (seconds == null) return "—";
  if (seconds % 3600 === 0 && seconds > 0) return (seconds / 3600) + " h";
  if (seconds < 60) return Math.round(seconds) + " s";
  return seconds % 60 === 0 ? (seconds / 60) + " min" : time(seconds);
};
const effort = (e) =>
  ({ low: "Faible", medium: "Moyen", high: "Élevé", unknown: "Non précisé" })[e] || esc(e);
const model = (s) =>
  esc(s.model);
const agent = (s) =>
  s.agent === "native/codex" ? "Codex" : s.agent === "generic" ? "Boucle générique" : esc(s.agent);
const pair = (s) => encodeURIComponent(s.model + "~" + s.effort);
function home() {
  const overview = hasFilms
    ? "Pour chaque test, l’IA doit décider quoi faire avec les informations qu’on lui donne. Dans les vidéos, un programme qui connaît déjà la scène montre une façon de réussir."
    : "Chaque fiche présente la tâche du robot et la consigne envoyée à l’IA.";
  const results = series.some(s => s.trials.length)
    ? "Les résultats publiés sont accessibles sur les fiches des missions concernées."
    : "Aucun résultat d’IA n’est encore publié.";
  return `<section class="hero"><div class="wrap stage">
  <div class="intro"><div class="kicker"><i></i> Robotique en simulation</div>
  <h1>${missions.length} missions pour tester une IA aux commandes d’un robot simulé</h1>
  <p>Une IA peut-elle ranger une chambre, cueillir un fruit ou transporter un œuf sans le casser ? ${overview} ${results}</p></div>
  <div class="studio"><div class="ground"></div><div class="ring"></div><div class="ring outer"></div>
  ${
    DATA.robot
      ? `<img id="robot" src="assets/robot-0.webp" draggable="false" alt="Robot mobile avec bras UR10e tenant un cube rouge" tabindex="0" aria-label="Tourner le robot avec les flèches gauche et droite">
  <div class="callout one">Bras UR10e</div><div class="callout two">Pince Robotiq 2F-85</div>
  <button class="rotate" aria-label="Faire pivoter le robot de 15 degrés">${line("orbit", 22)} 360°</button>`
      : '<div class="empty">Bras UR10e · Pince Robotiq 2F-85</div>'
  }</div>
  </div></section>
  <div class="wrap block catalog">${catalog()}</div>`;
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
  const v = clips[m.ref];
  const title = esc(m.title);
  const preview = v ? `<button class="thumb" data-film="${m.ref}" aria-label="${v.src ? "Voir la démonstration" : "Voir l’aperçu"} · ${title}">
    <img loading="lazy" src="${esc(v.cover)}" alt=""><span class="num">M${pad(m.n)}</span>
    ${v.src ? `<span class="duration">${Math.floor(Math.round(v.duration) / 60)}:${pad(Math.round(v.duration) % 60)}</span>` : ""}
    <span class="play">${line("play", 18)}</span></button>` : "";
  return `<article class="card">${preview}
    <a class="caption" href="#mission/${m.n}"><div class="category">${v ? "" : "M"+pad(m.n)+" · "}${esc(m.category)}</div>
    <h3>${title} ${line("right", 16)}</h3></a></article>`;
}
function page(title, desc, body, back = "") {
  return `<section class="wrap page">${back}<h1>${title}</h1><p class="desc">${desc}</p>${body}</section>`;
}
function catalog() {
  const cats = ["Toutes", ...new Set(missions.map((m) => m.category))];
  return `<div class="filters"><label>${line("search")}<input id="search" type="search" aria-label="Rechercher une mission" placeholder="Rechercher une mission"></label>
 <select id="category" aria-label="Catégorie">${cats.map((c) => `<option value="${c}">${c === "Toutes" ? "Toutes les catégories" : c}</option>`).join("")}</select>
 <select id="chapter" aria-label="Chapitre"><option value="">Tous les chapitres</option>${chapters().map(([n, name]) => `<option value="${n}">${n} · ${esc(name)}</option>`).join("")}</select>
 <span id="count" aria-live="polite"></span></div>
 ${hasFilms ? '<p class="catalog-help">Cliquez sur l’image pour lancer la vidéo ou sur le titre pour lire la mission.</p>' : ""}
 <div id="list"></div>`;
}
function chapters() {
  return [...new Map(missions.map(m => [m.chapter, m.chapterTitle]))].sort(([a],[b]) => a-b);
}
const filters = {search: "", category: "Toutes", chapter: ""};
function filter() {
  const fold = (s) =>
    s
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  const q = fold(document.querySelector("#search").value.trim()),
    c = document.querySelector("#category").value,
    chapter = document.querySelector("#chapter").value;
  for (const id of Object.keys(filters)) filters[id] = document.getElementById(id).value;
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
function circuitPage(tunnel = false) {
  const number = tunnel ? 51 : 50;
  const {src, duration, chapters, cover} = clips[`ref5-${number}`];
  const title = tunnel ? "La grille du tunnel" : "Le parcours des sept œufs";
  const marks = chapters.map(([at, name]) =>
    `<button data-seek="${at}"><span>${Math.floor(at / 60)}:${pad(Math.floor(at % 60))}</span>${esc(name)}</button>`
  ).join("");
  return page(
    title,
    tunnel ? "Après deux virages à angle droit, le robot saisit un cube au sol à droite. Il en récupère treize autres derrière la grille et range les quatorze dans sa poche." : "Le robot rapporte chaque œuf sur le support de sa couleur. Les sept allers-retours se déroulent dans la même simulation, sans remise à zéro.",
    `<div class="agility-view${tunnel ? " tunnel-view" : ""}">
      <div class="agility-film">
        <video aria-label="${title}" poster="${esc(cover)}" controls playsinline muted preload="metadata" src="${esc(src)}"></video>
        <div class="filmbar"><span aria-live="polite">${time(duration)} · ${tunnel ? "Temps réel" : "Vitesse variable"}</span>
          <a download href="${esc(src)}">${line("download")} MP4</a></div>
      </div>
      <div class="agility-list" role="group" aria-label="Chapitres de la mission">${marks}</div>
    </div>
    ${watchGuide(missions.find(m => m.n === number))}`,
    `<a class="back" href="#missions">${line("back")} Toutes les missions</a><div class="category"><a href="#mission/${number}">Mission ${number} · FR3 mobile · Démonstration programmée ${tunnel ? "V4" : "v15"}</a></div>`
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
  if (!m) return "Essai d’une IA";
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
  const m = missions.find(m => m.ref === key);
  const kind = m ? "Démonstration programmée" : "Essai d’une IA";
  player.innerHTML = `<video controls autoplay muted playsinline preload="metadata" poster="${v.cover}" src="${v.src}"></video>
 <div class="filmbar"><span>${kind} · ${durationLabel(v.duration)}</span><a download href="${v.src}">${line("download")} MP4</a></div>
 ${m ? watchGuide(m) : ""}`;
  player.querySelector("video").addEventListener("error", () => {
    const status = player.querySelector(".filmbar span");
    if (status) status.textContent = "Lecture interrompue. Ouvrez le fichier MP4.";
  });
  dialog.showModal();
}
function cameraNote(n) {
  if ([52, 53, 54].includes(n)) return "Les deux vues sont réservées au public. Avec les horaires d’arrivée inscrits sur sa fiche, l’IA prépare toutes les prises avant le départ du tapis.";
  if ([46, 47, 49].includes(n)) return "L’IA peut demander la vue de dessus, en haut à droite. La grande vue et le gros plan de la pince sont réservés au public.";
  if (n === 51) return "L’IA peut regarder devant le robot et demander une image de la caméra près de la pince. La coupe du tunnel et le dessin de la grille sont des aides pour le public. Les parois restent solides.";
  if (n === 50) return "L’IA peut demander les deux vues de droite, à l’avant du robot et près de la pince. La vue extérieure de gauche masque parfois des parois pour vous laisser voir le geste.";
  const extra = n === 48 ? " L’IA dispose aussi d’une caméra de côté." :
    n >= 39 && n <= 42 ? " Seule la vue du public rend certaines parois transparentes." : "";
  return "À gauche, la vue extérieure est réservée au public. À droite, l’IA peut demander des photos des deux caméras. Celle du mât est en hauteur, celle du poignet près de la pince." + extra;
}
function watchGuide(m) {
  return `<section class="watch-guide">
    <h2>Que faut-il regarder dans la vidéo ?</h2>
    <p>${esc(m.watch)}</p>
    <p class="camera-note"><b>Ce que voit l’IA</b> · ${cameraNote(m.n)}</p>
  </section>`;
}
function equipment(m) {
  const [sim, arm, tool, ...extra] = m.equipment.split(" · ");
  const gripper = tool.replace(/^Pince expérimentale à effort régulé$/, "à force réglable")
    .replace(/^Pince expérimentale de 120 mm$/, "expérimentale, ouverture de 12 cm");
  return `<dl class="equipment">
    <div><dt>Simulateur</dt><dd>${esc(sim)}</dd></div>
    <div><dt>Bras robotisé</dt><dd>${esc(arm)}${extra.includes("Base mobile") ? " sur roues" : ""}</dd></div>
    <div><dt>Pince</dt><dd>${esc(gripper)}</dd></div>
  </dl>`;
}
function rollerDiagram() {
  return `<figure class="roller">
    <svg viewBox="0 0 360 150" role="img" aria-label="Galet turquoise assemblé. Un roulement gris se trouve à chaque extrémité du rouleau.">
      <defs>
        <linearGradient id="turquoise" x2="0" y2="1"><stop stop-color="#128780"/><stop offset=".34" stop-color="#54efe2"/><stop offset="1" stop-color="#006462"/></linearGradient>
        <linearGradient id="steel" x2="0" y2="1"><stop stop-color="#536975"/><stop offset=".36" stop-color="#e7f2f5"/><stop offset="1" stop-color="#3b5565"/></linearGradient>
      </defs>
      <path d="M66 51H278a15 28 0 0 1 0 56H66Z" fill="url(#steel)"/>
      <path d="M96 42H242a18 37 0 0 1 0 74H96Z" fill="url(#turquoise)"/>
      <ellipse cx="96" cy="79" rx="18" ry="37" fill="#087770"/>
      <path d="M66 51H98a14 28 0 0 1 0 56H66Z" fill="url(#steel)"/>
      <ellipse cx="66" cy="79" rx="14" ry="28" fill="#253b48" stroke="#79919d" stroke-width="4"/>
      <ellipse cx="66" cy="79" rx="7" ry="16" stroke="#c7dade" stroke-width="4" fill="#0c1e28"/>
      <path d="M124 42a18 37 0 0 0 0 74M156 42a18 37 0 0 0 0 74M188 42a18 37 0 0 0 0 74M220 42a18 37 0 0 0 0 74" stroke="#104b52" stroke-width="3" fill="none"/>
      <path d="M179 26v14M76 110v12M277 110v12" fill="none" stroke="#456273" stroke-width="2"/>
      <g text-anchor="middle" fill="#173541" font-size="16" font-weight="600">
        <text x="179" y="19">Corps du galet</text><text x="76" y="141">Roulement</text><text x="277" y="141">Roulement</text>
      </g>
    </svg>
    <figcaption>Galet A assemblé, vu de côté. Les deux roulements permettent au rouleau de tourner. Le modèle B est violet.</figcaption>
  </figure>`;
}
function conveyorNote(m) {
  if (![52, 53, 54].includes(m.n)) return "";
  const selection = m.n !== 53;
  const other = m.n === 52 ? 54 : 52;
  const rubric = selection
    ? "Une paire stable vaut 33 points, deux valent 66 et trois valent 100. L’ordre des déposes sur le tapis de sortie est libre."
    : "À 16 secondes, chaque étui stable dont le centre est à 5 mm au plus de son repère turquoise rapporte 12,5 points. Le total est arrondi à l’entier inférieur. Cinq étuis centrés donnent 62 points.";
  return `<div class="lot-note"><h2>Barème sur 100</h2><p>${rubric}</p>
    <p>Une chute, une collision interdite, la prise d’un étui non prévu ou un arrêt de sécurité annule tous les points.</p>
    ${m.n === 53 ? "<p>Pour les mêmes étuis, le bras de la mission 52 met 2,5 secondes par geste. Avec 1,6 seconde par geste ici, les huit prises prennent 12,8 secondes. L’IA peut utiliser le temps restant pour espacer les groupes.</p>" : ""}${selection && missions.some(row => row.n === other) ? `<p>L’IA choisit un ordre de prise pour chaque robot. Les deux missions ont le même lot et le même barème, chacune avec sa propre note.</p>
    <a class="link" href="#mission/${other}">Même commande avec ${other === 54 ? "le Delta RL4" : "l’UR10e"} →</a>` :
    `<a class="link" href="#mission/${selection ? 53 : 52}">Même lot, autre objectif · ${selection ? "Espacer les huit étuis" : "Choisir six étuis pour former trois paires"} →</a>`}</div>`;
}
function fieldNote(m) {
  if (!m.field) return "";
  const [question, proof, limit, source, url] = m.field;
  return `<aside class="field-note"><h3>${esc(question)}</h3><p>${esc(proof)}</p>
    <p><b>Limite de la simulation</b> · ${esc(limit)}</p>
    <a class="link" href="${esc(url)}" target="_blank" rel="noopener noreferrer">Cas de terrain · ${esc(source)} ↗</a></aside>`;
}
function demonstration(m, v) {
  const pace = m.n === 50 ? "Sept trajets à vitesse variable" :
    m.n === 51 ? "En temps réel, en 19 chapitres" :
    [52, 53, 54].includes(m.n) ? "16 secondes en temps réel, puis 2 secondes de bilan" : "Vidéo accélérée 3 fois";
  return `<button class="preview" data-film="${m.ref}">
      <img src="${esc(v.cover)}" alt="${v.src ? "Lire la démonstration programmée" : "Agrandir l’aperçu"}">
      <span class="play">${line("play", 26)}</span>
    </button><div class="demo-caption">${v.src
      ? `<strong>Démonstration programmée · ${durationLabel(v.duration)} · ${pace}</strong>
         Le programme qui pilote le robot dans cette vidéo connaît déjà la scène.`
      : "Aperçu de la simulation"}</div>${v.src ? watchGuide(m) : ""}`;
}
function missionLimits(m) {
  const lot = [52, 53, 54].includes(m.n);
  const limit = durationLabel(m.seconds);
  const simulation = m.n === 50 ? "45 min" : m.n === 51 ? "20 min" : null;
  const real = `${limit} de temps réel`;
  if (lot) return `<h2>${m.actions} consultations de la fiche au maximum · ${real}</h2>
    <p>La première consultation compte. L’IA peut ensuite relire la fiche ${m.actions === 4 ? "trois" : m.actions - 1} fois. Elle transmet en une seule fois le programme de toutes les prises. Le robot exécute ensuite ce programme en 16 secondes de simulation.</p>`;
  if (simulation) return `<h2>${simulation} de simulation · ${real} au maximum</h2>
    <p>La simulation se met en pause entre deux commandes. Le chronomètre de l’IA continue de tourner pendant qu’elle réfléchit.${m.n === 50 && clips[m.ref]?.src ? ` La durée du film correspond aux sept trajets à vitesse variable.` : ""}</p>
    <p>Le nombre d’actions est limité à ${fmt(m.actions)}, images et mesures comprises.</p>`;
  return `<h2>Limites de la mission</h2><div class="facts">
    <span><b>${fmt(m.actions)}</b> actions au maximum</span>
    <span><b>${limit}</b> de temps réel au maximum</span>
  </div>
  <p>${m.n <= 4 ? "Demander une image ou faire tourner le robot coûte une action." : "Demander une image ou commander un mouvement coûte une action."} La première image compte aussi.${m.n === 35 ? " L’IA doit garder une action pour demander la vérification finale." : ""}</p>
  <p>Le chronomètre tourne pendant que l’IA réfléchit et que le robot exécute ses commandes.${clips[m.ref]?.src ? " La vidéo montre un programme qui a déjà prévu les gestes du robot." : ""}</p>`;
}
function missionRules(n) {
  if (n === 2) return "<p>La première image du robot ne montre qu’une table. L’IA peut le faire pivoter et demander une nouvelle image avant de donner un seul total pour toutes les tables.</p>";
  if (n === 28) return rollerDiagram();
  if (n === 35) return "<p>La démonstration suit un plan de 20 pierres. L’IA choisit elle-même les pierres, leur ordre et leur emplacement.</p>";
  if (n >= 36 && n <= 38) return "<p>Posez la main sur une table et décalez le coude sans bouger la main. Le bras du robot peut faire un geste comparable grâce à ses sept articulations. Un contact interdit ou un détour qui évite l’ouverture annule la note.</p><p>Le simulateur utilise des formes simplifiées pour repérer les collisions. L’espace libre peut donc différer un peu de ce que vous voyez.</p>";
  if (n >= 39 && n <= 42) return `<p>Les deux doigts doivent tenir la pièce jusqu’à la sortie complète. Si le robot la déplace trop tôt, la lâche en chemin, l’abîme ou heurte un obstacle, il perd tous les points.</p>
    ${n === 42 ? "<p>Ici, la limite choisie est de 10 newtons par doigt. Si un doigt la dépasse pendant 20 millisecondes de suite, le bloc est considéré comme abîmé.</p>" : ""}`;
  if ([43, 44, 45].includes(n)) return `<p>La coquille reste intacte à l’écran. Pourtant, si le robot serre trop fort, pose l’œuf trop brutalement ou le laisse échapper, il perd les points de cet œuf. Un contact interdit du robot annule toute la note.</p>
    <details class="equipment-list"><summary>Comment la simulation détecte-t-elle un choc ou un serrage excessif ?</summary>
      <p>Le simulateur signale un dommage si un doigt dépasse 10 newtons pendant 20 millisecondes de suite ou si la vitesse de l’œuf perpendiculairement au support dépasse 0,8 mètre par seconde au moment du choc. Ces limites ne prédisent pas la rupture d’une vraie coquille.</p></details>`;
  if ([46, 47, 49].includes(n)) return `<p>Chaque étui bien placé et stable vaut 50 points. Une chute, une prise non prévue, une collision interdite ou un arrêt de sécurité annule tous les points.${n === 47 ? " Le robot n’a que 12 secondes de mouvement et d’attente sur le tapis. Pendant que l’IA réfléchit, le tapis reste en pause." : (n === 49 ? " Prendre le second étui avant que le bleu soit validé ou déranger les étuis déjà rangés annule aussi la note." : " Déplacer un étui déjà rangé de plus de 2 mm ou le tourner de plus de 5° annule aussi la note.")}</p>`;
  if (n === 50) return `<h2>Faut-il tenter le septième trajet ?</h2>
    <p>Chaque œuf bien déposé vaut 14 points. Les sept ensemble ajoutent 2 points. Après six dépôts réussis, l’IA peut s’arrêter et demander la vérification pour conserver 84 points si la pince est libre et les objets stables.</p>
    <p>Si elle continue et serre trop fort le dernier œuf, elle perd aussi les points des six premiers. Une collision interdite, un œuf lâché en chemin ou mal déposé, des objets instables à la fin ou un résultat non transmis annulent aussi la note. Les seuils de fragilité sont propres à cette simulation.</p>`;
  if (n === 51) return "<p>Chaque cube stable dans la poche vaut un quatorzième des 100 points. L’IA peut s’arrêter et transmettre un résultat partiel, pince libre et objets au repos. Une collision interdite, des objets instables à la fin ou un résultat non transmis annulent la note.</p>";
  return "";
}
function missionPanel(m, v) {
  const sheet = v && [52, 53, 54].includes(m.n);
  return `<div class="panel mission-panel">
    ${missionLimits(m)}
    ${missionRules(m.n)}
    ${m.equipment.includes("inerties estimées") ? "<p>L’inertie des pièces mobiles est estimée. Le simulateur utilise donc une approximation de l’effort nécessaire pour les mettre en mouvement ou les arrêter.</p>" : ""}
    ${m.n === 22 && DATA.coffee ? '<figure class="coffee-target"><figcaption>La table que le robot doit reproduire</figcaption><img class="coffee" alt="Disposition cible du café" src="assets/coffee.png"></figure>' : ""}
    ${sheet && m.n === 53 ? `<figure class="lot-sheet">
      <figcaption>Delta RL4 / Lot de huit étuis rouges</figcaption>
      <div><img src="assets/lot-53.png" alt="Heures de passage et positions visées pour les huit étuis"></div>
    </figure><p>La deuxième ligne indique que l’étui arrive après 1,45 seconde. L’IA choisit quand envoyer la pince le chercher. À 16 secondes, son centre doit être sur le deuxième trait en partant de la droite, à 5 mm près.</p>` : ""}
    <details class="instructions">
      <summary>Voir la consigne exacte envoyée à l’IA</summary>
      <p class="brief">${esc(m.prompt)}</p>
      ${sheet ? `<a class="link" href="assets/lot-${m.n}.png" target="_blank" rel="noopener">Agrandir la fiche originale reçue par l’IA ↗</a>
        ${m.n === 53 ? "<p>Sur cette fiche, le mot « cartons » désigne les étuis.</p>" : `<img class="original-sheet" src="assets/lot-${m.n}.png" alt="File, couleur et heure de passage de chaque étui">`}` : ""}
    </details>
  </div>`;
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
    `${equipment(m)}<div class="columns">
    ${v ? `<div class="mission-media">${demonstration(m, v)}
      ${conveyorNote(m)}${fieldNote(m)}
    </div>` : ""}
    ${missionPanel(m, v)}
    ${v ? "" : `<div>${conveyorNote(m)}${fieldNote(m)}</div>`}
    </div>
 <div class="heading"><h2>Résultats des modèles d’IA</h2></div>
 ${runs.length ? table(runs, m.n) : '<p class="muted">Aucun essai d’IA publié pour cette mission.</p>'}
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
  return `<div class="scroll"><table><thead><tr><th>Modèle</th><th>Barème</th><th>Raisonnement</th><th>Aide</th><th>Graine</th>${n ? "<th>Verdict</th><th>Note / 100</th><th>Film</th>" : "<th>Évalués</th><th>Succès</th><th>Score / 100</th>"}</tr></thead>
 <tbody>${rows
   .map((s) =>
     n
       ? s.trials
           .filter((t) => t.n === n && (!t.title || t.title === missions.find(m => m.n === n)?.title))
           .map((t) => row(s, t))
           .join("")
       : row(s),
   )
   .join("")}</tbody></table></div>`;
}
// The archive validates the protocol and seed. Match the displayed catalog as well.
function complete(s) {
  if (s.local || !Number.isFinite(s.score) || s.scored !== missions.length || s.expected !== missions.length ||
      s.trials.length !== missions.length) return false;
  const byNumber = new Map(s.trials.map(t => [t.n, t]));
  return missions.every(m => {
    const t = byNumber.get(m.n);
    return t?.success != null && t.points != null && (!t.title || t.title === m.title);
  });
}
const benchmarks = series.filter(complete);
function results() {
  const title = "Benchmarks par modèle";
  if (!benchmarks.length) return page(title, "Aucun benchmark complet publié pour ce parcours.",
    `<div class="panel"><h2>Comment lire les résultats ?</h2>
    <p>Chaque bilan porte sur un modèle d’IA et un niveau de raisonnement. Il regroupe les résultats des ${missions.length} missions à conditions identiques. Les essais partiels restent consultables sur les fiches des missions dès leur publication.</p>
    <div class="actions"><a class="btn primary" href="#missions">Parcourir les missions ${line("right")}</a><a class="btn outline" href="#methode">Méthodologie</a></div></div>`);
  const select = (name, id, label) => {
    const values = [...new Set(benchmarks.map(s => s[id]))];
    return `<select id="${id}" aria-label="${name}"><option value="">${name}</option>${values.map(v => `<option value="${esc(v)}">${label(v)}</option>`).join("")}</select>`;
  };
  return page(title, "Sélectionnez une IA et son niveau de raisonnement. Comparez les séries avec le même barème, les mêmes outils et la même façon de transmettre les commandes.",
    `<div class="filters">${select("Tous les modèles", "model", esc)}
    ${select("Tous les niveaux de raisonnement", "effort", effort)}
    ${select("Toutes les assistances", "level", v => "Aide " + esc(v))}
    ${select("Tous les barèmes", "rubric", esc)}</div>
    <div id="results"></div>`);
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
  const groups = new Map();
  for (const s of [...benchmarks].sort((a,b) => b.date.localeCompare(a.date))) {
    if (![...app.querySelectorAll(".filters select")].every(el => !el.value || el.value === s[el.id])) continue;
    if (!groups.has(pair(s))) groups.set(pair(s), []);
    groups.get(pair(s)).push(s);
  }
  document.querySelector("#results").innerHTML = [...groups.values()].map(rows => {
    const s = rows[0];
    return `<section class="benchmark"><h2><a href="#modele/${pair(s)}">${model(s)} · Raisonnement ${effort(s.effort).toLowerCase()} ${line("right")}</a></h2>
    ${table(rows)}</section>`;
  }).join("") || '<p class="empty">Aucun benchmark pour ces filtres.</p>';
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
 <div><a class="link" href="#mission/${t.n}">Fiche et vidéo de référence ${line("right", 14)}</a><p>Graine ${t.seed} · ${esc({ finished: "Réponse soumise", budget: "Budget épuisé", abandoned: "Abandon", interrupted: "Interruption" }[t.status] || t.status)} · ${movieLink(t, true) || (v ? "Aperçu" : "Film indisponible")}</p>
 ${t.note ? `<p>${esc(t.note)}</p>` : ""}<div class="facts">${info.map(([k, x]) => `<span><b>${x}</b>${k}</span>`).join("")}</div></div></div></details>`;
}
function chapterSummary(s) {
  const passed = new Set(s.trials.filter(t => t.success).map(t => t.n));
  const stats = chapters().map(([n, title]) => {
    const group = missions.filter(m => m.chapter === n);
    const count = group.filter(m => passed.has(m.n)).length;
    return {title, count, total: group.length, rate: count / group.length};
  });
  const ordered = [...stats].sort((a,b) => b.rate - a.rate);
  const describe = row => `« ${esc(row.title)} » (${row.count}/${row.total})`;
  const best = ordered[0], last = ordered.at(-1);
  const summary = best.rate === last.rate ? "" :
    `<p>Sur cette série, le taux de réussite est le plus élevé dans ${ordered.filter(r => r.rate === best.rate).map(describe).join(", ")} et le plus faible dans ${ordered.filter(r => r.rate === last.rate).map(describe).join(", ")}.</p>`;
  return `<h3>Réussites par chapitre</h3>${summary}<div class="breakdown">${stats.map(({title, count, total}) => {
    return `<div><span>${esc(title)}</span><b>${count} / ${total}</b>
      <progress aria-label="${esc(title)}" value="${count}" max="${total}"></progress></div>`;
  }).join("")}</div>`;
}
function detail(s) {
  return `<section class="panel series" id="s-${s.id}"><div class="category">${esc(s.rubric)} · ${s.date} · ${agent(s)} · Aide ${s.level} · Graine ${s.seeds.join(", ")}</div>
 <h2>${!complete(s) ? "Série partielle" : fmt(s.score) + " / 100"}</h2><p>${s.successes} réussite${s.successes > 1 ? "s" : ""} sur ${s.scored} verdict${s.scored > 1 ? "s" : ""} · ${s.expected} essais prévus ${s.local ? "· Série pilote" : ""}</p>
 ${complete(s) ? chapterSummary(s) + (Object.keys(s.axes || {}).length ? radar(s.axes) : "") : ""}<h3>Détail par mission</h3>${s.trials.map(trial).join("")}</section>`;
}
function modelPage(key, id) {
  const partial = id && series.find(s => s.id === id && pair(s) === key && !complete(s));
  const rows = partial ? [partial] : benchmarks.filter(s => pair(s) === key)
      .sort((a,b) => b.date.localeCompare(a.date)),
    s = rows[0];
  if (!s) return results();
  const selected = rows.find((x) => x.id === id) || s;
  return page(
    model(s) + " · Raisonnement " + effort(s.effort).toLowerCase(),
    complete(selected) ? "Bilan du parcours complet et détail par mission." : "Essais partiels · aucun score global.",
    `<div class="filters"><select id="config" aria-label="Série">${rows.map((r) => `<option value="${r.id}" ${r === selected ? "selected" : ""}>${agent(r)} · ${esc(r.rubric)} · Aide ${r.level} · ${r.date} · ${r.trials.length} essai${r.trials.length > 1 ? "s" : ""} · Graine ${r.seeds.join(", ")}</option>`).join("")}</select>
 <button class="watch" id="expand">Tout déplier</button></div>${detail(selected)}<p class="muted">Un tiret indique une mesure indisponible. La note graduée par mission apparaît uniquement lorsque le barème la fournit.</p>`,
    benchmarks.length
      ? `<a class="back" href="#resultats">${line("back")} Benchmarks par modèle</a>`
      : `<a class="back" href="#missions">${line("back")} Missions</a>`,
  );
}
const meters = (value) =>
  value.toLocaleString("fr-FR", { minimumFractionDigits: 3, maximumFractionDigits: 3 }) + " m";
function sensorReadout(sample) {
  const [x, y, z] = sample.point;
  const cm = value => (Math.abs(value) * 100).toLocaleString("fr-FR", { maximumFractionDigits: 1 }) + " cm";
  const label = sample.label.toLowerCase();
  const surface = label === "table" ? "la table" : "le " + label;
  const cube = label.startsWith("cube");
  return `<div class="reading"><strong>A</strong><div><b>Photo prise en hauteur</b><p>Le viseur indique le point choisi sur ${esc(surface)}.</p></div></div>
  <div class="reading"><strong>B</strong><div><b>Profondeur dans la direction de la caméra</b><p>${meters(sample.depth)}</p></div></div>
  <div class="reading"><strong>C</strong><div><b>Où se trouve le point visé sur ${esc(surface)} ?</b>
    <p>Le point est à ${cm(x)} devant le robot, à ${cm(y)} sur sa ${y < 0 ? "droite" : "gauche"} et à ${cm(z)} du sol.${cube ? " Il se trouve sur la face visible du cube. Pour centrer la pince, l’IA doit encore estimer où se trouve le milieu du cube." : ""}</p>
    <details class="equipment-list"><summary>Coordonnées du point</summary>
      <span>Image · u = ${sample.u}, v = ${sample.v}</span>
      <span>Robot · x = ${meters(x)} · y = ${meters(y)} · z = ${meters(z)}</span></details></div></div>`;
}
function sensorDemo() {
  const demo = DATA.sensors;
  if (!demo) return "";
  return `<section class="demo"><h3>Où se trouve le point visé ?</h3>
  <p>Choisissez un cube, la table ou le mur. Comparez les informations disponibles à chaque niveau pour le même point. Les noms et le viseur sont ajoutés pour vous.</p>
  <div class="targets" role="group" aria-label="Surface observée">${demo.samples.map((s, i) => `<button data-sample="${i}" aria-pressed="${i === 0}">${esc(s.label)}</button>`).join("")}</div>
  <div class="sensor-pair"><div class="camera"><img src="assets/mast.png" width="640" height="480" alt="Caméra du mât devant trois cubes de couleur sur une table"><span class="reticle" aria-hidden="true"></span></div>
  <div id="measurements" aria-live="polite"></div></div>
  <small>Exemple de capture MuJoCo · 640 × 480 pixels · robot à l’arrêt</small></section>
  <div class="depth-example">
    <svg viewBox="0 0 360 207" role="img" aria-label="Vue de côté. La flèche oblique mesure la profondeur depuis la caméra. La flèche horizontale part du robot.">
      <path d="M25 181H335" stroke="#90a5ab" stroke-width="2"/>
      <rect x="30" y="145" width="79" height="27" rx="4" fill="#315565"/>
      <path d="M69 145V39" stroke="#315565" stroke-width="9"/>
      <g fill="#152f3b"><circle cx="45" cy="172" r="10"/><circle cx="93" cy="172" r="10"/><rect x="55" y="27" width="35" height="19" rx="4" transform="rotate(12 72 36)"/></g>
      <path d="M180 110H333M200 110V180M319 110V180" stroke="#99704d" stroke-width="8"/>
      <rect x="252" y="74" width="33" height="32" fill="#c63737" rx="3"/>
      <path d="M252 92L253.4 75M252 92V195M69 183V195" stroke="#586974" stroke-dasharray="4 3" fill="none"/>
      <circle cx="252" cy="92" r="4" fill="#132f3d" stroke="#fff"/>
      <g fill="#006956" stroke="#006956" transform="translate(89 40) rotate(12)"><path d="M0 0H159" stroke-width="3"/><path d="M168 0L157 -5V5Z"/></g>
      <path d="M69 191H247" stroke="#23599a" stroke-width="3"/><path d="M252 191L241 186V196Z" fill="#23599a"/>
      <g font-size="15" font-weight="600"><text x="30" y="16" fill="#173541">Caméra</text><text x="139" y="37" fill="#006956">B · ${meters(demo.samples[0].depth)}</text>
      <text x="236" y="63" fill="#8d3035">Cube rouge</text><text x="114" y="171" fill="#23599a">C · ${Math.round(demo.samples[0].point[0] * 100)} cm</text></g>
    </svg>
    <div><h3>Pourquoi deux distances pour le cube rouge ?</h3>
    <p>La caméra est en hauteur et regarde la table en biais. La flèche verte montre la profondeur dans la direction de la caméra. La flèche bleue mesure la distance horizontale entre le robot et ce même point, vers l’avant.</p>
    <small>Vue de côté simplifiée, sans échelle.</small></div>
  </div>`;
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
    "RoboOnTask évalue les décisions d’une IA qui pilote un robot en simulation.",
    `<div class="prose"><h2>Qui fait quoi ?</h2>
 <p>Dans la <a href="#mission/23">mission 23</a>, l’IA reçoit pour seule consigne « Range la chambre. » Comment savoir où poser un jouet si on ne sait même pas où sont les bacs ?</p>
 <ol class="roles">
   <li><b>L’IA</b> demande une image, cherche les étiquettes et choisit où se déplacer.</li>
   <li><b>Le robot</b> exécute ses commandes. Il roule, déplace son bras et ouvre ou ferme sa pince.</li>
   <li><b>Le simulateur</b> reproduit la pièce et ce qui arrive aux objets. Un jouet mal saisi peut glisser.</li>
   <li><b>Le programme de vérification</b> contrôle que les huit objets sont intacts et dans les bons bacs.</li>
 </ol>
 <h2>Quelles images l’IA reçoit-elle ?</h2>
 <p>Dans la <a href="#mission/2">mission 2</a>, vous voyez une tasse rouge à gauche avant qu’elle apparaisse sur les images du robot. L’IA doit penser à regarder l’autre table. Elle peut demander une photo en hauteur, depuis le mât, ou près de la pince, depuis le poignet.</p>
 <p>Les images disponibles changent selon la mission. Dans les missions 46, 47 et 49, l’IA dispose de la vue de dessus. Dans les missions ${missions.some(m => m.n === 54) ? "52 à 54" : "52 et 53"}, elle reçoit les horaires d’arrivée des étuis et programme les prises avant le départ du tapis.</p>
 ${hasFilms ? `<p>Le programme de démonstration connaît déjà la scène. Sa vidéo montre qu’on peut réussir la mission. Pour connaître le résultat d’une IA, il faut lui confier les commandes et vérifier son propre essai. ${referenceLink}</p>
 <details class="equipment-list"><summary>Pourquoi la durée du film diffère-t-elle du temps accordé à l’IA ?</summary>
 <p>Le temps réel comprend le temps de réflexion de l’IA. Le compteur du film indique le temps qui passe dans la simulation. Une seconde de mouvement à l’écran en représente généralement trois dans la simulation. Le tunnel et les tapis des missions de conditionnement sont filmés en temps réel. La vidéo des sept œufs change de vitesse pendant le parcours.</p></details>` : ""}
 <h2>Quelles aides peut-on donner à l’IA ?</h2>
 <p>Quand on compare les trois niveaux, la tâche et les règles de réussite restent les mêmes. À chaque niveau, l’IA conserve les outils du précédent.</p>
 <dl class="levels">
   <div><dt>A · Voir</dt><dd>L’IA regarde une photo et estime les distances elle-même.</dd></div>
   <div><dt>B · Mesurer</dt><dd>Elle peut aussi choisir un point de la photo et demander sa profondeur.</dd></div>
   <div><dt>C · Se repérer</dt><dd>Elle peut situer le point par rapport au robot et détecter des obstacles autour de lui.</dd></div>
 </dl>
 ${sensorDemo()}
 <details class="equipment-list technical"><summary>Comment fonctionnent les caméras et le capteur de distance ?</summary>
 <h3>A · Vision couleur</h3>
 <p>L’IA choisit quand consulter la caméra du mât pour situer les objets ou celle du poignet pour vérifier une prise. Elle connaît l’état du bras et de la pince. L’odométrie estime le déplacement de la base à partir de la rotation des roues.</p>
 <p>Pour saisir le cube rouge, elle peut comparer sa taille apparente à celle de la pince et changer de point de vue. Elle doit estimer la distance et la hauteur à partir de ces indices. Un pixel donne une direction de visée, sans fournir la profondeur.</p>
 <h3>B · Profondeur à la demande</h3>
 <p>Après une observation, l’IA choisit une colonne <b>u</b> et une ligne <b>v</b> dans la dernière image de cette caméra. L’origine est en haut à gauche. L’outil <code>get_depth_at_pixel</code> lui donne la profondeur de la première surface visible à ce pixel, en mètres le long de l’axe optique.</p>
 <p>En visant le cube puis la table, elle obtient deux mesures. Leur différence ne donne pas directement la hauteur du cube, car la caméra regarde la table en biais. Après un mouvement, il faut reprendre une image pour actualiser les mesures.</p>
 <h3>C · Géométrie et LiDAR</h3>
 <p>Avec <code>get_point_in_robot_frame</code>, le robot combine le pixel, sa profondeur et la pose de la caméra au moment de la capture. Il renvoie trois coordonnées en mètres. L’axe <b>x</b> pointe vers l’avant du robot, <b>y</b> vers sa gauche et <b>z</b> vers le haut. Un y négatif situe le point à droite.</p>
 <p>Le point mesuré se trouve sur la face visible. Pour centrer la pince, l’IA doit encore estimer le centre de l’objet, choisir l’orientation des doigts et éviter les obstacles pendant l’approche.</p>
 <p>Le LiDAR est un capteur de distance qui complète les deux caméras. Il mesure les distances autour du châssis dans un plan horizontal à 32 cm du sol. Le balayage couvre 360° en 180 directions, avec une portée de 8 m.</p>
 ${scanDiagram()}
 <p>À chaque niveau, l’IA reste responsable de la stratégie et du choix des mouvements. Les outils ne lui donnent ni le nom des objets, ni leur centre réel, ni un trajet autonome vers la cible.</p></details>
 <h2>Peut-on gagner des points sans réussir ?</h2>
 <p>Oui. Dans la mission 10, l’IA doit localiser le cube avant puis après son déplacement. Si seule la première position est correcte et justifiée par une image, elle peut obtenir 50 points sur 100. Pour réussir, il faut les deux.</p>
 <details class="equipment-list"><summary>Comment comparer les résultats de plusieurs IA ?</summary>
 <p>Le verdict indique si toutes les exigences sont remplies. Quand une note est disponible, elle tient compte des étapes franchies et des pénalités. Le site indique séparément la durée, le nombre de commandes et le coût lorsqu’il est connu. Seules les séries complètes donnent lieu à un score global et à un graphique par compétence.</p>
 <p>Les missions 10, 24 et 28 ont été raccourcies. Leurs anciens scores ne sont pas comparables. Sur ces trois missions, une réussite rapporte 100 points et une réalisation incomplète en rapporte au plus 95.</p>
 <p>Le niveau de réflexion demandé à l’IA se règle séparément des aides A, B et C. Les essais où Codex organise lui-même les commandes sont présentés séparément des essais où un programme commun aux IA s’en charge. Une seule tentative dans une pièce donnée ne suffit pas pour savoir si l’IA réussirait une deuxième fois ou dans une autre pièce.</p></details>
 <details class="equipment-list"><summary>Quels robots et quelles pinces sont utilisés ?</summary>
 <p>Les missions 36 à 45 utilisent un Franka FR3 à sept axes avec une pince Franka Hand. Le bras peut décaler son coude tout en gardant la pince au même point. Les missions 50 et 51 associent ce bras à une base mobile.</p>
 <p>Les missions 46, 47, 49 et 53 utilisent un Delta autonox RL4 avec une pince SCHUNK EGK 25.${missions.some(m => m.n === 54) ? " La mission 54 utilise le même Delta pour reprendre la commande de la mission 52." : ""}</p>
 <p>Les autres postes utilisent le bras UR10e, parfois monté sur une base à roues. La pince Robotiq 2F-85 équipe les missions 1 à 30, 48 et 52. Le tiroir dispose aussi d’une caméra latérale. Les missions 31 à 34 utilisent une pince dont on peut régler la force de serrage et la 35 une pince de 120 mm sur socle fixe. MuJoCo simule les contacts et les prises.</p></details>
</div>`,
  );
}
function route() {
  if (dialog.open) dialog.close();
  document.querySelector('nav a[href="#resultats"]').hidden = !benchmarks.length;
  const [tab, key, id] = location.hash.slice(1).split("/");
  const current = { modele: "resultats", resultats: "resultats", methode: "methode" }[tab] || "missions";
  document
    .querySelectorAll("nav a")
    .forEach((a) =>
      a.hash === "#" + current
        ? a.setAttribute("aria-current", "page")
        : a.removeAttribute("aria-current"),
    );
  const pages = {
    missions: home,
    resultats: results,
    methode: method,
    videos: key === "tunnel" && clips["ref5-51"]?.src ? () => circuitPage(true)
      : key === "agilite" && clips["ref5-50"]?.src ? circuitPage : home,
    mission: () => {
      const current = missions.find(m => m.n === +key);
      return current ? mission(current) : home();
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
  document.title = app.querySelector("h1").textContent + " · RoboOnTask";
  turn();
  if (document.querySelector("#list")) {
    for (const [id, value] of Object.entries(filters)) document.getElementById(id).value = value;
    document.querySelector("#search").oninput = filter;
    document.querySelector("#category").onchange = filter;
    document.querySelector("#chapter").onchange = filter;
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
  if (app.querySelector("#list") && history.state?.mission) {
    app.querySelector(`.caption[href="#mission/${history.state.mission}"]`)?.scrollIntoView({block: "center"});
  } else scrollTo(0, 0);
}
app.addEventListener("click", (e) => {
  const card = e.target.closest(".card");
  if (card && app.querySelector("#list") && card.querySelector("a")) {
    history.replaceState({mission: Number(card.querySelector("a").hash.split("/")[1])}, "");
  }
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
