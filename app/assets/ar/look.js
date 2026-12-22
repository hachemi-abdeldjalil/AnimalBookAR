// How the 3D models look: light, reflections, smooth shading and surfaces.
// Shared by the AR screen (ar.js) and the map stickers (tool/make_stickers.html), so both match.
import * as THREE from './vendor/three/three.module.js';
import { toCreasedNormals } from './vendor/three/addons/utils/BufferGeometryUtils.js';

// A small photo studio (pale walls, bright panels) baked into a reflection map: no image file to load.
let studioMap = null; // baked once
function studio(renderer) {
  if (studioMap) return studioMap;
  const room = new THREE.Scene();
  const panel = (w, h, d, x, y, z, light) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: new THREE.Color().setScalar(light), side: THREE.DoubleSide }));
    m.position.set(x, y, z);
    room.add(m);
  };
  panel(20, 12, 20, 0, 4, 0, 0.3); // the room
  panel(20, 0.1, 20, 0, -1.9, 0, 0.14); // darker floor, so undersides read as undersides
  panel(8, 0.1, 6, 0, 9, 2, 4); // big soft light above
  panel(0.1, 5, 7, -9, 4, 1, 3); // window on the left
  panel(0.1, 4, 3, 9, 3, 3, 1.8); // smaller one on the right
  const pmrem = new THREE.PMREMGenerator(renderer);
  const map = pmrem.fromScene(room, 0.03).texture;
  pmrem.dispose();
  room.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } });
  studioMap = map;
  return map;
}

export function addLight(renderer, scene) {
  scene.environment = studio(renderer);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8d7b68, 0.45));
  const sun = new THREE.DirectionalLight(0xfffaf0, 1.75); // a touch warm: more would turn orange into yellow
  sun.position.set(-0.7, 1, 1.2);
  scene.add(sun);
}

// [roughness, metalness, crease angle in degrees: edges sharper than this stay sharp]
const SURFACE = {
  animals: [0.78, 0, 62],
  vehicles: [0.3, 0.12, 32],
  heritage: [0.7, 0, 50],
  toy: [0.26, 0, 0], // letters, shapes, numbers, paint balls: glossy toy; 0 = keep their own normals
};

export function polish(model, kind) {
  const [roughness, metalness, crease] = SURFACE[kind] || SURFACE.toy;
  model.traverse((o) => {
    if (!o.isMesh) return;
    if (crease) o.geometry = toCreasedNormals(o.geometry, THREE.MathUtils.degToRad(crease));
    for (const m of [o.material].flat()) {
      if (!m.isMeshStandardMaterial) continue;
      if (crease) m.flatShading = false;
      if (kind !== 'heritage' || m.metalness < 0.3) { // the teapot and tray stay metal
        m.roughness = roughness;
        m.metalness = metalness;
      }
      m.needsUpdate = true;
    }
  });
}
