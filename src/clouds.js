// Living clouds for the opening: rendered cumulus (blender/scripts/cloud.py) drifting in real 3D under the camera.
// They move for as long as the visitor waits; part() flies down through them while they spread apart.
import * as THREE from "three";

const N_SPRITES = 6, FOV = 50;
const LAYERS = [[26, 34], [19, 18], [12, 7]]; // [distance below the camera, clouds]; far ones are drawn first

export function createClouds(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(FOV, 1, 0.1, 100);
  const loader = new THREE.TextureLoader();
  const ready = Promise.all(Array.from({ length: N_SPRITES }, (_, k) =>
    loader.loadAsync(`/media/clouds/${k}.webp`).then((t) => { t.colorSpace = THREE.SRGBColorSpace; return t; })));

  // haze between the clouds: hides the city completely until the click
  const haze = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshBasicMaterial({ color: "#a995bf", transparent: true, depthWrite: false }));
  haze.position.z = -40; haze.renderOrder = -1;
  scene.add(haze);

  const clouds = [];
  let seed = 7;
  const rnd = (a, b) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * (seed / 2147483647); };
  const built = ready.then((tex) => {
    LAYERS.forEach(([dist, n], layer) => {
      const halfW = dist * 1.15, halfH = dist * 0.62;
      for (let k = 0; k < n; k++) {
        const a = k * 2.39996 + layer, r = Math.sqrt((k + 0.5) / n); // sunflower spread: even cover, no visible grid
        const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1),
          new THREE.MeshBasicMaterial({ map: tex[k % N_SPRITES], transparent: true, depthWrite: false }));
        m.scale.setScalar(dist * rnd(1.0, 1.45));
        m.rotation.z = rnd(-0.6, 0.6); // small turns only: every cloud keeps the same sun side
        m.renderOrder = layer * 100 + k;
        const c = { m, x: r * Math.cos(a) * halfW, y: r * Math.sin(a) * halfH, z: -dist * rnd(0.94, 1.06), halfW: halfW * 1.35,
          v: rnd(0.25, 0.45), turn: rnd(-0.012, 0.012) };
        clouds.push(c);
        scene.add(m);
      }
    });
  });

  function resize() {
    renderer.setSize(innerWidth, innerHeight, false);
    camera.aspect = innerWidth / innerHeight;
    // the field of clouds is laid out for 16:9; on tall screens it is simply cropped at the sides
    camera.updateProjectionMatrix();
  }
  addEventListener("resize", resize);
  resize();

  let running = false, t = 0, last = 0, parting = 0, partLen = 0, done = null;
  function frame(now) {
    if (!running) return;
    const dt = Math.min((now - last) / 1000, 0.1); last = now; // a hitch never makes the clouds jump
    t += dt;
    if (partLen) parting = Math.min(1, parting + dt / partLen);
    const p = parting * parting * (3 - 2 * parting);
    camera.position.z = -27 * p;
    haze.material.opacity = Math.max(0, 1 - parting / 0.55);
    for (const c of clouds) {
      c.x += c.v * dt; // evening breeze; wrap round outside the view
      if (c.x > c.halfW) c.x -= 2 * c.halfW;
      c.m.rotation.z += c.turn * dt;
      const spread = 1 + 1.5 * p;
      c.m.position.set(c.x * spread, c.y * spread, c.z);
      const near = camera.position.z - c.z; // dissolve just before passing the camera
      const edge = Math.min(1, (c.halfW - Math.abs(c.x)) / 3);
      c.m.material.opacity = Math.max(0, Math.min(1, (near - 0.5) / 5)) * edge * Math.min(1, (1 - parting) / 0.3);
      c.m.visible = c.m.material.opacity > 0;
    }
    renderer.render(scene, camera);
    if (partLen && parting >= 1) { const d = done; stop(); d?.(); return; }
    requestAnimationFrame(frame);
  }
  function stop() { running = false; partLen = 0; done = null; }

  return {
    async start() {
      await built;
      parting = 0; partLen = 0;
      if (running) return;
      running = true; last = performance.now();
      requestAnimationFrame(frame);
    },
    part(seconds) { return new Promise((r) => { done = r; partLen = seconds; }); },
    stop,
  };
}
