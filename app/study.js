"use strict";
const $ = (id) => document.getElementById(id);
const video = $("film"),
  sound = $("listen"),
  experiment = $("explain");
let player = video,
  current = -1,
  shortcuts = true;
try {
  shortcuts = localStorage.getItem("membrane-transport-keys") !== "off";
} catch {}
// Browsers commonly block external caption requests under file://.
if (location.protocol === "file:" && typeof VTTCue === "function") {
  const track = video.querySelector("track");
  track.remove();
  const local = video.addTextTrack("captions", "English", "en");
  local.mode = "hidden";
  for (const ch of chapters)
    for (const [start, end, text] of ch.lines)
      local.addCue(new VTTCue(start, end + 0.14, text));
}
const slides = [
  "cover",
  "oxygen",
  "carrier",
  "tonicity",
  "filter",
  "pump",
  "vesicles",
  "across",
];
const descriptions = [
  "Two teal rows of phospholipid heads surround oily tails. Pairs of red spheres move through the bilayer. A gold glucose molecule travels by a violet carrier.",
  "More red oxygen pairs begin above the membrane. The two sides approach equal concentrations. Molecules keep moving in both directions.",
  "On the left a violet carrier changes shape around gold glucose. On the right ions pass through an open blue channel.",
  "The three cells start alike. The left cell stays disc-shaped, the middle cell shrinks and develops ridges, and the right cell swells. Blue dots represent water.",
  "Blue water and small gold solutes move through openings in a kidney filter. Red blood cells and large violet proteins remain above the barrier.",
  "A violet pump takes three orange sodium ions from below and releases them above. It brings two blue potassium ions back inside.",
  "On the left the membrane folds inward around a package and closes. On the right a vesicle merges with the surface and releases its cargo.",
  "A package enters at the upper surface. A vesicle carries it through the cell, fuses with the lower surface and releases the package below.",
];
const stamp = (t) =>
  String(Math.floor(t / 60)).padStart(2, "0") +
  ":" +
  String(Math.floor(t % 60)).padStart(2, "0");
const press = (el, b) => el.setAttribute("aria-pressed", String(b));
$("chapters").innerHTML = chapters
  .map(
    (ch, i) =>
      "<button><b>0" +
      (i + 1) +
      "</b><span>" +
      ch.title +
      "</span><time>" +
      stamp(ch.start) +
      "</time></button>",
  )
  .join("");
const buttons = [...$("chapters").children];
buttons.forEach(
  (b, i) => (b.onclick = () => jump(chapters[i].start + 0.46, !player.paused)),
);
function update() {
  const t = player.currentTime;
  const n = Math.max(
    0,
    chapters.findLastIndex((ch) => ch.start <= t),
  );
  const ch = chapters[n];
  if (n !== current) {
    buttons.forEach((b, i) => b.setAttribute("aria-current", String(i === n)));
    $("where").textContent = "0" + (n + 1) + "  /  " + ch.loc;
    const still = $("still").querySelector("img");
    still.src = "media/" + slides[n] + ".jpg";
    still.alt = descriptions[n];
    current = n;
  }
  const phrase = ch.lines.findLast((l) => l[0] <= t);
  $("words").textContent =
    t >= ch.end
      ? "Created by Dr. Victor Garcia Martinez, MSN-FNP, RN · Lone Star College-North Harris"
      : phrase?.[2] || descriptions[n];
  $("watch").textContent = player.ended
    ? "Replay journey"
    : player.paused
      ? "Play journey"
      : "Pause journey";
}
function toggle() {
  if (player.paused)
    player.play().catch(() => {
      $("words").textContent = "Use the media controls to start playback.";
    });
  else player.pause();
}
function jump(t, resume = false, focus = false) {
  experiment.pause();
  player.pause();
  player.currentTime = t;
  update();
  if (resume) toggle();
  if (focus) {
    $("journey").focus();
    $("journey").scrollIntoView({ block: "start" });
  }
}
function mode(reduce) {
  const next = reduce ? sound : video;
  if (next === player) return;
  player.pause();
  const t = player.currentTime;
  next.preload = "metadata";
  next.volume = player.volume;
  next.muted = player.muted;
  next.playbackRate = player.playbackRate;
  next.currentTime = t;
  player = next;
  video.hidden = reduce;
  $("still").hidden = !reduce;
  press($("motion"), reduce);
  $("cc").hidden = reduce;
  update();
}
$("watch").onclick = toggle;
$("motion").onclick = () => mode(player === video);
document.addEventListener("lsc-accessibility-change", (e) =>
  mode(e.detail.reduceMotion),
);
mode(window.LSCAccessibility?.prefersReducedMotion() || false);
for (const el of [sound, video]) {
  for (const ev of ["play", "timeupdate", "pause", "ended", "seeked"])
    el.addEventListener(ev, () => {
      if (el === player) update();
    });
  el.onplay = () => experiment.pause();
  el.onratechange = () => {
    if (el === player) {
      $("rate").value = el.playbackRate + "×";
      experiment.playbackRate = el.playbackRate;
    }
  };
  el.onvolumechange = () => {
    experiment.volume = el.volume;
    experiment.muted = el.muted;
  };
}
experiment.onplay = () => player.pause();
$("rate").onchange = () =>
  (player.defaultPlaybackRate = player.playbackRate =
    parseFloat($("rate").value));
function captions() {
  const track = video.textTracks[0];
  track.mode = track.mode === "showing" ? "disabled" : "showing";
  press($("cc"), track.mode === "showing");
}
$("cc").onclick = captions;
video.textTracks.onchange = () =>
  press($("cc"), video.textTracks[0].mode === "showing");
update();
function showDialog(script) {
  player.pause();
  experiment.pause();
  $("dialogtitle").textContent = script ? "Transcript" : "Keyboard shortcuts";
  $("inside").innerHTML = script
    ? '<a href="transcript.txt">Descriptive transcript</a>' +
      chapters
        .map(
          (ch, i) =>
            "<h3>" +
            ch.title +
            '</h3><p class="muted">' +
            descriptions[i] +
            "</p>" +
            ch.lines
              .map(
                ([t, end, s]) =>
                  '<button data-sec="' +
                  t +
                  '"><time>' +
                  stamp(t) +
                  "</time>" +
                  s +
                  "</button>",
              )
              .join(""),
        )
        .join("")
    : "<p><b>K</b> plays or pauses the journey.</p><p><b>J</b> goes back 10 seconds. <b>L</b> skips ahead 10 seconds.</p><p><b>C</b> toggles video captions.</p><p><b>T</b> opens the transcript. Select a line to hear it.</p><p><b>Alt + A</b> opens accessibility preferences.</p><p><b>Escape</b> closes a dialog.</p><p>These shortcuts are active outside media controls, form fields and dialogs.</p>";
  if (!script) {
    const label = document.createElement("label"),
      checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = shortcuts;
    checkbox.onchange = () => {
      shortcuts = checkbox.checked;
      try {
        localStorage.setItem(
          "membrane-transport-keys",
          shortcuts ? "on" : "off",
        );
      } catch {}
    };
    label.append(checkbox, "Enable single-letter shortcuts");
    $("inside").prepend(label);
  }
  $("modal").showModal();
  $("modal").scrollTop = 0;
}
$("inside").onclick = (e) => {
  const b = e.target.closest("[data-sec]");
  if (b) {
    $("modal").close();
    jump(+b.dataset.sec, true, true);
  }
};
$("script").onclick = () => showDialog(true);
$("keys").onclick = () => showDialog(false);
$("close").onclick = () => $("modal").close();
document.addEventListener("keydown", (e) => {
  if (
    !shortcuts ||
    e.altKey ||
    e.ctrlKey ||
    e.metaKey ||
    document.querySelector("dialog[open]") ||
    e.target.closest("input,select,audio,video,textarea")
  )
    return;
  const key = e.key.toLowerCase();
  if (key === "k") toggle();
  if (key === "j" || key === "l")
    jump(
      Math.max(
        0,
        Math.min(
          player.duration || 225.83,
          player.currentTime + (key === "j" ? -10 : 10),
        ),
      ),
      !player.paused,
    );
  if (key === "c" && player === video) captions();
  if (key === "t") showDialog(true);
});
const features = [
  [
    "Phospholipid head",
    "oxygen",
    42,
    43,
    "Water-facing heads line both surfaces of the bilayer.",
    21,
  ],
  [
    "Lipid tails",
    "oxygen",
    55,
    50,
    "Nonpolar tails form a barrier to ions and many polar molecules. Oxygen can dissolve here.",
    21,
  ],
  [
    "Carrier",
    "carrier",
    33,
    50,
    "Glucose binds to this protein. A change in shape exposes the binding site on the other side.",
    48,
  ],
  [
    "Channel",
    "carrier",
    67,
    50,
    "This selective pore allows ions to move down an electrochemical gradient.",
    48,
  ],
  [
    "Shrunken red cell",
    "tonicity",
    50,
    50,
    "An external hypertonic solution draws water out of this cell.",
    75,
  ],
  [
    "Red blood cell",
    "filter",
    15,
    32,
    "An intact kidney filtration barrier normally keeps blood cells in the circulation.",
    109,
  ],
  [
    "Ion pump",
    "pump",
    50,
    50,
    "One ATP powers a cycle that moves three sodium ions out and two potassium ions in.",
    134,
  ],
  [
    "Vesicle",
    "vesicles",
    27,
    65,
    "A small membrane-bound sac separates cargo from the cytoplasm.",
    167,
  ],
];
function selectFeature(i) {
  const [name, n, x, y, body] = features[i];
  $("anatomy").src = "media/" + n + ".jpg";
  $("anatomy").alt = "The ring marks " + name + ". " + body;
  $("pin").style.left = x + "%";
  $("pin").style.top = y + "%";
  $("structureText").innerHTML =
    "<h3>" + name + "</h3><p>" + body + "</p><button>Review the scene</button>";
  $("structureText").querySelector("button").onclick = () =>
    jump(features[i][5], true, true);
  [...$("structures").children].forEach((b, j) => press(b, i === j));
}
features.forEach(([name], i) => {
  const b = document.createElement("button");
  b.textContent = name;
  b.onclick = () => {
    player.pause();
    selectFeature(i);
  };
  $("structures").append(b);
});
selectFeature(0);
document.querySelectorAll("[data-view]").forEach(
  (b) =>
    (b.onclick = () => {
      player.pause();
      experiment.pause();
      document.querySelectorAll("[data-view]").forEach((a) => {
        press(a, a === b);
        $(a.dataset.view).hidden = a !== b;
      });
    }),
);
function condition() {
  player.pause();
  experiment.pause();
  const i = $("condition").selectedIndex;
  $("changed").textContent = $("condition").options[i].text;
  $("normal").textContent = [
    "Oxygen molecules move in both directions across the membrane.",
    "Water can cross the cell membrane more readily than many dissolved substances.",
    "The sodium–potassium pump uses ATP to maintain ion gradients.",
  ][i];
  $("result").textContent = cases[i];
  experiment.defaultPlaybackRate = player.playbackRate;
  experiment.src = "media/case" + i + ".mp3";
  experiment.playbackRate = player.playbackRate;
  document.querySelector(".review").onclick = () =>
    jump([40.4, 94.5, 134][i], true, true);
}
$("condition").onchange = condition;
condition();
const quiz = [
  [
    "At equilibrium, what happens to oxygen molecules?",
    [
      "They stop crossing.",
      "They cross both ways at equal rates.",
      "They cross only into the cell.",
    ],
    1,
    "Random motion continues. Equal rates mean no net movement.",
    40.4,
  ],
  [
    "Glucose moves down its concentration gradient through a carrier. Which process is this?",
    ["Active transport", "Simple diffusion", "Facilitated diffusion"],
    2,
    "A carrier provides a route. The concentration gradient drives the net movement.",
    52.6,
  ],
  [
    "A red blood cell loses water and shrinks. How does the surrounding solution compare with the cell?",
    ["Hypertonic", "Isotonic", "Hypotonic"],
    0,
    "A greater effective concentration of nonpenetrating solutes outside draws water out.",
    94.5,
  ],
  [
    "What drives filtration across the kidney barrier?",
    ["Glucose binding", "A net pressure difference", "Vesicle fusion"],
    1,
    "Pressure drives fluid and small dissolved substances through the filter.",
    112.9,
  ],
  [
    "A vesicle takes cargo in at one surface and releases it at the opposite surface. What describes the whole trip?",
    ["Osmosis", "Exocytosis alone", "Transcytosis"],
    2,
    "Endocytosis brings the cargo in. Exocytosis releases it on the other side.",
    200.5,
  ],
];
let index = 0,
  score = 0,
  marked = false;
function ask(focus) {
  marked = false;
  $("feedback").textContent = "";
  $("revisit").hidden = true;
  $("submit").hidden = false;
  $("submit").textContent = "Check answer";
  const [q, options] = quiz[index];
  $("practice").innerHTML =
    "<fieldset><legend>" +
    (index + 1) +
    " of 5 · " +
    q +
    "</legend>" +
    options
      .map(
        (s, i) =>
          '<label><input type="radio" name="option" value="' +
          i +
          '">' +
          s +
          "</label>",
      )
      .join("") +
    "</fieldset>";
  if (focus) $("practice").querySelector("input").focus();
}
$("reset").onclick = () => {
  index = score = 0;
  ask(true);
};
$("submit").onclick = () => {
  if (marked) {
    if (++index < quiz.length) return ask(true);
    $("submit").hidden = $("revisit").hidden = true;
    $("practice").textContent = "";
    $("feedback").textContent = "You answered " + score + " of 5 correctly.";
    $("reset").focus();
    return;
  }
  const answer = $("practice").querySelector("input:checked");
  if (!answer) {
    $("feedback").textContent = "Choose one answer first.";
    return;
  }
  const correct = +answer.value === quiz[index][2];
  if (correct) score++;
  $("feedback").textContent =
    (correct ? "Correct. " : "Review this idea. ") + quiz[index][3];
  $("practice").querySelector("fieldset").disabled = true;
  marked = true;
  $("revisit").hidden = false;
  $("revisit").onclick = () => jump(quiz[index][4], true, true);
  $("submit").textContent = index === 4 ? "See score" : "Next question";
};
ask(false);

const rounds = [
  [
    1,
    "Oxygen crosses the oily interior. Which route does it take?",
    ["Through the bilayer", "Inside a vesicle"],
    0,
    "Small nonpolar oxygen molecules can pass directly through the lipid layer.",
  ],
  [
    2,
    "The glucose carrier is present. Which way does glucose move overall in this example?",
    ["Toward higher concentration", "Toward lower concentration"],
    1,
    "The protein helps glucose cross. Net movement is down the glucose concentration gradient.",
  ],
  [
    3,
    "Which cell has lost water overall?",
    ["Middle", "Right"],
    0,
    "The middle cell shrinks in a hypertonic solution. The right cell gains water.",
  ],
  [
    5,
    "The pump has used one ATP. How many sodium ions did it move out?",
    ["Two", "Three"],
    1,
    "Three sodium ions move out, and two potassium ions move in.",
  ],
  [
    6,
    "Which process releases the contents of a vesicle outside the cell?",
    ["Endocytosis", "Exocytosis"],
    1,
    "The vesicle on the right fuses with the plasma membrane and releases its cargo.",
  ],
];
let stage = 0;
function setStage(focus = false) {
  const [scene, q, answers, answer, why] = rounds[stage];
  const view = $("scene");
  view.src = "media/" + slides[scene] + ".jpg";
  view.alt = descriptions[scene];
  $("step").textContent =
    "Step " +
    (stage + 1) +
    " of " +
    rounds.length +
    " · " +
    chapters[scene].title;
  $("prompt").textContent = q;
  $("choices").replaceChildren();
  $("hint").textContent = "";
  $("advance").hidden = true;
  answers.forEach((a, j) => {
    const b = document.createElement("button");
    b.textContent = a;
    b.onclick = () => {
      [...$("choices").children].forEach((el) => press(el, b === el));
      $("hint").textContent =
        (j === answer ? "Correct. " : "Look again. ") + why;
      $("advance").hidden = j !== answer;
      $("advance").textContent =
        stage === rounds.length - 1 ? "Start again" : "Next step";
    };
    $("choices").append(b);
  });
  $("replay").onclick = () => jump(chapters[scene].start + 0.46, true, true);
  if (focus) $("prompt").focus();
}
$("advance").onclick = () => {
  stage = (stage + 1) % rounds.length;
  setStage(true);
};
setStage();
