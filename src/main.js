import { createPano } from "./pano.js";
import { createClouds } from "./clouds.js";
import { FLOORS, ROOMS } from "./content.js";

const $ = (id) => document.getElementById(id);
const M = (f) => `/media/${f}`;
const IMG_W = 1920, IMG_H = 1080; // every still/video is rendered 16:9
let data, level = 1, backAction = null;
const pano = createPano($("pano"));
const clouds = createClouds($("clouds"));

// ---------------------------------------------------------------- layers
const imgs = [$("imgA"), $("imgB")];
let ii = 0;

function clearLayers(except = []) {
  [$("seq"), ...imgs, $("imgLit"), $("clouds"), $("pano")].forEach((el) => {
    if (!except.includes(el)) el.classList.remove("on");
  });
  if (!except.includes($("pano"))) pano.stop();
  if (!except.includes($("clouds"))) clouds.stop();
}

function showImg(src) {
  return new Promise((resolve) => {
    ii ^= 1;
    const el = imgs[ii];
    el.onload = () => {
      clearLayers([el]);
      el.classList.add("on");
      resolve(el);
    };
    el.onerror = () => resolve(el); // missing image: keep the flow going
    el.src = src;
  });
}

// ---------------------------------------------------------------- camera moves
// Each move is a folder of full-size rendered frames (media/<clip>/0001.webp ...), drawn on a canvas at 30 fps.
// Its first frame is the still we are on and its last frame the still we go to, so nothing jumps.
const FPS = 30, AHEAD = 12; // frames decoded ahead of the one on screen
let clips = {};
const loads = {};
function preload(clip) {
  // fetch every frame (compressed) once, in order; decoding happens just before each is drawn
  return (loads[clip] ??= (() => {
    const n = clips[clip] || 0, give = [];
    const frames = Array.from({ length: n }, (_, k) => new Promise((r) => (give[k] = r)));
    const get = async (k) => {
      const r = await fetch(M(`${clip}/${String(k + 1).padStart(4, "0")}.webp`));
      if (!r.ok) throw new Error(r.status);
      return r.blob();
    };
    let next = 0;
    const worker = async () => { while (next < n) { const k = next++; give[k](await get(k).catch(() => get(k)).catch(() => null)); } };
    for (let i = 0; i < 6; i++) worker();
    return frames;
  })());
}
let seqToken = 0;
async function playSeq(clip, under = [], onStart) {
  const t = ++seqToken;
  const blobs = preload(clip);
  if (!blobs.length) return; // missing clip: just continue the flow
  await Promise.all(blobs.slice(0, Math.ceil(blobs.length / 2))); // the second half arrives while the first plays
  if (t !== seqToken) return;
  const cv = $("seq"), ctx = cv.getContext("2d");
  const fit = () => { cv.width = innerWidth * devicePixelRatio; cv.height = innerHeight * devicePixelRatio; };
  const bmp = new Map();
  const want = (k) => { if (k < blobs.length && !bmp.has(k)) bmp.set(k, blobs[k].then((b) => b && createImageBitmap(b))); };
  const draw = (b) => { // same crop as object-fit: cover
    if (!b) return; // a frame that failed to download: keep the previous one
    const s = Math.max(cv.width / b.width, cv.height / b.height);
    ctx.drawImage(b, (cv.width - b.width * s) / 2, (cv.height - b.height * s) / 2, b.width * s, b.height * s);
  };
  fit();
  for (let k = 0; k < AHEAD; k++) want(k);
  draw(await bmp.get(0));
  clearLayers([cv, ...under]);
  cv.style.transition = "none"; // frame 1 = the still underneath: appear at once
  cv.classList.add("on");
  onStart?.();
  await new Promise((done) => {
    let shown = 0, clock = 0, last = performance.now();
    const tick = async () => {
      if (t !== seqToken) return done();
      const now = performance.now();
      clock += Math.min(now - last, 100); last = now; // a stall holds the frame, it never skips ahead
      const k = Math.min(blobs.length - 1, Math.floor((clock / 1000) * FPS));
      for (let j = k; j < k + AHEAD; j++) want(j);
      if (k !== shown) {
        const b = await bmp.get(k);
        if (t !== seqToken) return done();
        if (innerWidth * devicePixelRatio !== cv.width) fit();
        draw(b);
        for (const [j, p] of bmp) if (j < k) { p.then((x) => x?.close()); bmp.delete(j); }
        shown = k;
        last = performance.now(); // time spent waiting for the decode does not count
      }
      if (shown === blobs.length - 1) return done();
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
  cv.style.transition = "";
  for (const p of bmp.values()) p.then((x) => x?.close());
}

// object-fit: cover mapping from image-normalised (u,v) to screen px
function cover(u, v) {
  const s = Math.max(innerWidth / IMG_W, innerHeight / IMG_H);
  const ox = (innerWidth - IMG_W * s) / 2, oy = (innerHeight - IMG_H * s) / 2;
  return [ox + u * IMG_W * s, oy + v * IMG_H * s];
}

function ui(show) {
  for (const id of ["intro", "chooser", "caption", "panoBar", "skip", "credits"]) $(id).classList.toggle("hidden", !show.includes(id));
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
  setBack(null);
  await clouds.start(); // they drift until the click
  if (t !== introToken) return;
  clearLayers([$("clouds")]);
  $("clouds").classList.add("on");
  ui(["intro", "credits"]);
  await new Promise((r) => { addEventListener("pointerdown", r, { once: true }); addEventListener("keydown", r, { once: true }); });
  if (t !== introToken) return;
  await fadeUI();
  ui(["skip", "credits"]);
  // the clouds part over Penang; the camera drops to the complex, circles it and stops in front of the hero
  await playSeq("intro", [$("clouds")], () => clouds.part(2.6));
  if (t !== introToken) return;
  building();
}
$("skip").onclick = () => {
  introToken++;
  seqToken++; // stop the camera move; building() fades the still in over its last frame
  building();
};
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// fade the visible UI out before a camera move, instead of letting it vanish
async function fadeUI() {
  const els = ["intro", "chooser", "caption", "floorsvg", "hotspots"].map($);
  els.forEach((el) => el.classList.add("out"));
  await wait(450);
  els.forEach((el) => el.classList.remove("out"));
}

// ---------------------------------------------------------------- 2. building / choose floor
async function building() {
  await showImg(M("hero.jpg"));
  preload("enter_f1"); preload("enter_f2"); // ready before the user picks a floor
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
  const lit = $("imgLit");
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
  setBack(null);
  await fadeUI();
  ui([]);
  await playSeq(`enter_f${n}`); // starts on hero_f{n}.jpg and ends on interior_f{n}.jpg, frame for frame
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
clips = await fetch(M("clips.json")).then((r) => r.json()).catch(() => ({}));
preload("intro"); // downloads while the splash waits for the click
intro();
