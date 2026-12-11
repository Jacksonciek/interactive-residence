// Minimal equirectangular 360° viewer: drag to look, wheel/pinch to zoom.
import * as THREE from "three";

export function createPano(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(75, 1, 0.1, 100);
  const geo = new THREE.SphereGeometry(50, 96, 64);
  geo.scale(-1, 1, 1); // view from inside
  const mat = new THREE.MeshBasicMaterial();
  scene.add(new THREE.Mesh(geo, mat));
  const loader = new THREE.TextureLoader();

  let lon = 0, lat = 0, running = false, drag = null;

  function resize() {
    const w = innerWidth, h = innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  addEventListener("resize", resize);
  resize();

  canvas.addEventListener("pointerdown", (e) => {
    drag = { x: e.clientX, y: e.clientY, lon, lat };
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const k = camera.fov / innerHeight;
    lon = drag.lon - (e.clientX - drag.x) * k;
    lat = Math.max(-85, Math.min(85, drag.lat + (e.clientY - drag.y) * k));
  });
  canvas.addEventListener("pointerup", () => (drag = null));
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    camera.fov = Math.max(35, Math.min(95, camera.fov + e.deltaY * 0.04));
    camera.updateProjectionMatrix();
  }, { passive: false });

  function frame() {
    if (!running) return;
    const phi = THREE.MathUtils.degToRad(90 - lat);
    const theta = THREE.MathUtils.degToRad(lon);
    camera.lookAt(Math.sin(phi) * Math.cos(theta), Math.cos(phi), Math.sin(phi) * Math.sin(theta));
    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  }

  return {
    load(url, startYaw = 0) {
      return new Promise((resolve, reject) => {
        loader.load(url, (tex) => {
          tex.colorSpace = THREE.SRGBColorSpace;
          mat.map?.dispose();
          mat.map = tex;
          mat.needsUpdate = true;
          lon = startYaw; lat = 0; camera.fov = 75; camera.updateProjectionMatrix();
          resolve();
        }, undefined, reject);
      });
    },
    start() { if (!running) { running = true; frame(); } },
    stop() { running = false; },
  };
}
