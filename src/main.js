import { createPano } from "./pano.js";
import { FLOORS, ROOMS } from "./content.js";

const $ = (id) => document.getElementById(id);
const M = (f) => `/media/${f}`;
const IMG_W = 1920, IMG_H = 1080; // every still/video is rendered 16:9
let data, level = 1, backAction = null;
const pano = createPano($("pano"));

// ---------------------------------------------------------------- layers
const vids = [$("vidA"), $("vidB")];
const imgs = [$("imgA"), $("imgB")];
let vi = 0, ii = 0;

function clearLayers(except = []) {
  [...vids, ...imgs, $("imgLit"), $("pano")].forEach((el) => {
    if (!except.includes(el)) el.classList.remove("on");
  });
  if (!except.includes($("pano"))) pano.stop();
}

function showImg(src, { kenburns = null } = {}) {
  return new Promise((resolve) => {
    ii ^= 1;
    const el = imgs[ii];
    el.classList.toggle("kenburns", !!kenburns);
    el.style.transform = "none";
    el.onload = () => {
      clearLayers([el]);
      el.classList.add("on");
      if (kenburns) {
        el.style.transformOrigin = `${kenburns.x * 100}% ${kenburns.y * 100}%`;
        requestAnimationFrame(() => requestAnimationFrame(() => (el.style.transform = `scale(${kenburns.scale})`)));
      }
      resolve(el);
    };
    el.src = src;
  });
}

function playVid(src) {
  return new Promise((resolve) => {
    vi ^= 1;
    const v = vids[vi];
    v.src = src;
    v.currentTime = 0;
    v.oncanplay = () => {
      v.oncanplay = null;
      clearLayers([v]);
      v.classList.add("on");
      v.play();
    };
    v.onended = () => resolve(v);
    v.onerror = () => resolve(v); // missing clip: just continue the flow
  });
}

// object-fit: cover mapping from image-normalised (u,v) to screen px
function cover(u, v) {
  const s = Math.max(innerWidth / IMG_W, innerHeight / IMG_H);
  const ox = (innerWidth - IMG_W * s) / 2, oy = (innerHeight - IMG_H * s) / 2;
  return [ox + u * IMG_W * s, oy + v * IMG_H * s];
}

function ui(show) {
  for (const id of ["intro", "chooser", "caption", "panoBar", "skip"]) $(id).classList.toggle("hidden", !show.includes(id));
  $("floorsvg").classList.toggle("on", show.includes("floorsvg"));
  $("floorsvg").innerHTML = show.includes("floorsvg") ? $("floorsvg").innerHTML : "";
  if (!show.includes("spots")) $("hotspots").innerHTML = "";
}

function setBack(fn, label = "Back") {
  backAction = fn;
  $("back").textContent = label;
  $("back").classList.toggle("hidden", !fn);
}
$("back").onclick = () => backAction && backAction();

// ---------------------------------------------------------------- 1. intro
let introToken = 0;
async function intro() {
  const t = ++introToken;
  ui(["intro", "skip"]);
  setBack(null);
  await playVid(M("map_zoom.mp4"));
  if (t !== introToken) return;
  $("introSub").textContent = "Jesselton Selatan, George Town";
  await showImg(M("surround.jpg"), { kenburns: { ...data.surroundFocus, scale: 2.6 } });
  await wait(6000);
  if (t !== introToken) return;
  ui([]);
  await playVid(M("site_descend.mp4"));
  if (t !== introToken) return;
  building();
}
$("skip").onclick = () => {
  introToken++;
  for (const v of vids) { v.pause(); v.classList.remove("on"); } // else the intro clip shows through the next fade
  building();
};
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// ---------------------------------------------------------------- 2. building / choose floor
async function building() {
  await showImg(M("hero.jpg"));
  ui(["chooser", "floorsvg"]);
  setBack(() => { introToken++; intro(); }, "Replay intro");
  const svg = $("floorsvg");
  svg.setAttribute("viewBox", `0 0 ${IMG_W} ${IMG_H}`);
  svg.setAttribute("preserveAspectRatio", "xMidYMid slice"); // same crop as object-fit: cover
  svg.innerHTML = "";
  for (const n of [1, 2]) {
    const p = document.createElementNS("http://www.w3.org/2000/svg", "polygon");
    p.setAttribute("points", data.floors[n].poly.map(([u, v]) => `${u * IMG_W},${v * IMG_H}`).join(" "));
    p.dataset.level = n;
    p.onmouseenter = () => setLevel(n);
    p.onclick = () => enter(n);
    svg.appendChild(p);
  }
  setLevel(level);
}

let litToken = 0;
function setLevel(n) {
  level = n;
  $("lvlNum").textContent = n;
  $("lvlSlider").value = n;
  $("lvlTitle").textContent = FLOORS[n].title;
  $("lvlDesc").textContent = FLOORS[n].desc;
  document.querySelectorAll("#floorsvg polygon").forEach((p) => p.classList.toggle("hot", +p.dataset.level === n));
  // the lit render of this floor fades over the base image
  const t = ++litToken;
  const lit = $("imgLit"); // dedicated layer: never touched by the Ken Burns zoom
  lit.classList.remove("on");
  lit.onload = () => t === litToken && lit.classList.add("on");
  lit.src = M(`hero_f${n}.jpg`);
  // "— 1" tag next to the floor
  $("hotspots").innerHTML = "";
  const [x, y] = cover(...data.floors[n].tag);
  const tag = document.createElement("div");
  tag.className = "floorTag";
  tag.textContent = n;
  tag.style.left = `${x}px`; tag.style.top = `${y}px`;
  $("hotspots").appendChild(tag);
}
$("lvlSlider").oninput = (e) => setLevel(+e.target.value);
$("enter").onclick = () => enter(level);
addEventListener("keydown", (e) => {
  if ($("chooser").classList.contains("hidden")) return;
  if (e.key === "Enter") enter(level);
  if (e.key === "ArrowUp" || e.key === "ArrowRight") setLevel(2);
  if (e.key === "ArrowDown" || e.key === "ArrowLeft") setLevel(1);
});

// ---------------------------------------------------------------- 3. inside a floor
async function enter(n) {
  ui([]);
  setBack(null);
  await playVid(M(`enter_f${n}.mp4`));
  interior(n);
}

async function interior(n) {
  await showImg(M(`interior_f${n}.jpg`));
  ui(["caption", "spots"]);
  $("capTitle").textContent = FLOORS[n].caption;
  $("capText").textContent = FLOORS[n].text;
  $("planBtn").onclick = () => plan(n);
  setBack(building, "Back to the building");
  spots(data.floors[n].interior, () => interior(n));
}

async function plan(n) {
  await showImg(M(`plan_f${n}.jpg`));
  ui(["spots"]);
  setBack(() => interior(n), "Back to the room");
  spots(data.floors[n].plan, () => plan(n));
}

function spots(list, returnTo) {
  const box = $("hotspots");
  box.innerHTML = "";
  for (const s of list) {
    const b = document.createElement("button");
    b.className = "spot";
    b.textContent = ROOMS[s.id].label;
    const place = () => {
      const [x, y] = cover(s.u, s.v), half = b.offsetWidth / 2 + 12; // keep the whole label on screen
      b.style.left = `${Math.min(Math.max(x, half), innerWidth - half)}px`;
      b.style.top = `${y}px`;
    };
    b.place = place; // re-run on resize
    b.onclick = () => openPano(s.id, returnTo);
    box.appendChild(b);
    place();
  }
}

// ---------------------------------------------------------------- 4. 360°
async function openPano(id, returnTo) {
  ui(["panoBar"]);
  setBack(returnTo, "Close 360°");
  $("panoTitle").textContent = ROOMS[id].label;
  await pano.load(M(`pano/${id}.jpg`), data.panoYaw?.[id] ?? 0);
  clearLayers([$("pano")]);
  $("pano").classList.add("on");
  pano.start();
  const bar = $("panoRooms");
  bar.innerHTML = "";
  for (const [rid, r] of Object.entries(ROOMS)) {
    if (r.floor !== ROOMS[id].floor) continue;
    const b = document.createElement("button");
    b.textContent = r.label;
    b.className = rid === id ? "cur" : "";
    b.onclick = () => openPano(rid, returnTo);
    bar.appendChild(b);
  }
}

addEventListener("resize", () => {
  // re-run current hotspot placement by re-rendering the screen that owns them
  if (!$("chooser").classList.contains("hidden")) setLevel(level);
  for (const b of $("hotspots").children) b.place?.();
});

// ---------------------------------------------------------------- boot
data = await (await fetch(M("data.json"))).json();
intro();
