import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {
  createIslandGroundTexture,
  createAwningTexture,
  createStoreSignTexture,
  createCapySignTexture,
  createWindowTexture,
  createBarnPlankTexture,
} from './textures.js';
import { buildAestheticEnvironment, getPhaseFromHour, formatHourClock } from './atmosphere.js';

function mat(color, roughness = 0.84, extra = {}) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness,
    metalness: extra.metalness ?? 0.03,
    ...extra,
  });
}

function setShadows(obj, cast = true, receive = true) {
  obj.traverse((c) => {
    if (c.isMesh) {
      c.castShadow = cast;
      c.receiveShadow = receive;
    }
  });
}

function createTree(scale = 1, tint = '#6db85b') {
  const g = new THREE.Group();
  const trunk = new THREE.Mesh(
    new RoundedBoxGeometry(0.65, 2.2, 0.65, 3, 0.12),
    mat('#9b704e', 0.9)
  );
  trunk.position.y = 1.1;
  g.add(trunk);

  const leafMat = mat(tint, 0.85);
  const c1 = new THREE.Mesh(new RoundedBoxGeometry(2.5, 1.5, 2.5, 4, 0.38), leafMat);
  c1.position.y = 2.65;
  const c2 = new THREE.Mesh(new RoundedBoxGeometry(1.9, 1.25, 1.9, 4, 0.34), mat('#7ec968', 0.85));
  c2.position.y = 3.7;
  const c3 = new THREE.Mesh(new RoundedBoxGeometry(1.15, 0.8, 1.15, 4, 0.25), mat('#92d67a', 0.85));
  c3.position.y = 4.45;
  g.add(c1, c2, c3);

  g.scale.setScalar(scale);
  setShadows(g);
  return g;
}

function createStreetLamp() {
  const g = new THREE.Group();
  const postMat = mat('#4e4a59', 0.55, { metalness: 0.3 });
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.24, 0.35, 8), postMat);
  base.position.y = 0.175;
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 2.6, 8), postMat);
  pole.position.y = 1.48;
  const lanternMat = mat('#fff0a8', 0.2, { emissive: '#ffcf66', emissiveIntensity: 0.6 });
  const lantern = new THREE.Mesh(new RoundedBoxGeometry(0.42, 0.48, 0.42, 3, 0.06), lanternMat);
  lantern.position.y = 2.95;
  const cap = new THREE.Mesh(new THREE.ConeGeometry(0.36, 0.28, 4), postMat);
  cap.position.y = 3.3;
  cap.rotation.y = Math.PI / 4;
  g.add(base, pole, lantern, cap);

  const glow = new THREE.PointLight('#ffcc70', 0.0, 14, 1.6);
  glow.position.y = 2.95;
  g.add(glow);

  setShadows(g);
  return { group: g, lanternMat, glow };
}

function createFlowerPatch(color = '#ff9ec4') {
  const g = new THREE.Group();
  const stemMat = mat('#64ad52', 0.85);
  const petalMat = mat(color, 0.7);
  const centerMat = mat('#ffe36e', 0.6);

  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2 + i * 0.4;
    const r = 0.22 + (i % 2) * 0.18;
    const fx = Math.cos(a) * r;
    const fz = Math.sin(a) * r;
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.03, 0.28, 6), stemMat);
    stem.position.set(fx, 0.14, fz);
    const bloom = new THREE.Mesh(new THREE.SphereGeometry(0.1, 8, 8), petalMat);
    bloom.position.set(fx, 0.3, fz);
    bloom.scale.set(1.2, 0.65, 1.2);
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.045, 6, 6), centerMat);
    dot.position.set(fx, 0.34, fz);
    g.add(stem, bloom, dot);
  }
  return g;
}

function createBench() {
  const g = new THREE.Group();
  const seat = new THREE.Mesh(new RoundedBoxGeometry(2.1, 0.16, 0.74, 3, 0.04), mat('#b98253', 0.85));
  seat.position.y = 0.56;
  const backrest = new THREE.Mesh(new RoundedBoxGeometry(2.1, 0.55, 0.14, 3, 0.04), mat('#a87347', 0.85));
  backrest.position.set(0, 0.96, -0.32);
  const legL = new THREE.Mesh(new RoundedBoxGeometry(0.18, 0.56, 0.64, 2, 0.03), mat('#6f4d36', 0.85));
  legL.position.set(-0.82, 0.28, 0);
  const legR = legL.clone();
  legR.position.x = 0.82;
  g.add(seat, backrest, legL, legR);
  setShadows(g);
  return g;
}

function createFenceSegment(length = 2.4, color = '#b88356') {
  const g = new THREE.Group();
  const fMat = mat(color, 0.86);
  const postL = new THREE.Mesh(new RoundedBoxGeometry(0.2, 1.05, 0.2, 2, 0.03), fMat);
  postL.position.set(-length / 2, 0.52, 0);
  const postR = postL.clone();
  postR.position.x = length / 2;
  const railTop = new THREE.Mesh(new RoundedBoxGeometry(length, 0.14, 0.1, 2, 0.02), fMat);
  railTop.position.y = 0.8;
  const railBot = railTop.clone();
  railBot.position.y = 0.38;
  g.add(postL, postR, railTop, railBot);
  setShadows(g);
  return g;
}

function createCollectibleStar(x, z, id, hintName) {
  const group = new THREE.Group();
  group.position.set(x, 1.25, z);

  const shape = new THREE.Shape();
  const spikes = 5;
  const outerR = 0.52;
  const innerR = 0.24;
  for (let i = 0; i < spikes * 2; i++) {
    const r = i % 2 === 0 ? outerR : innerR;
    const ang = (i / (spikes * 2)) * Math.PI * 2 - Math.PI / 2;
    const sx = Math.cos(ang) * r;
    const sy = Math.sin(ang) * r;
    if (i === 0) shape.moveTo(sx, sy);
    else shape.lineTo(sx, sy);
  }
  shape.closePath();

  const starGeo = new THREE.ExtrudeGeometry(shape, {
    depth: 0.16,
    bevelEnabled: true,
    bevelThickness: 0.06,
    bevelSize: 0.05,
    bevelSegments: 2,
  });
  starGeo.center();

  const starMat = new THREE.MeshStandardMaterial({
    color: '#ffe066',
    emissive: '#ffb822',
    emissiveIntensity: 0.65,
    roughness: 0.25,
    metalness: 0.25,
  });
  const starMesh = new THREE.Mesh(starGeo, starMat);
  starMesh.castShadow = true;
  group.add(starMesh);

  const halo = new THREE.Mesh(
    new THREE.RingGeometry(0.42, 0.68, 24),
    new THREE.MeshBasicMaterial({
      color: '#ffe988',
      transparent: true,
      opacity: 0.5,
      side: THREE.DoubleSide,
    })
  );
  halo.rotation.x = -Math.PI / 2;
  halo.position.y = -1.16;
  group.add(halo);

  return { id, hintName, group, starMesh, halo, x, z, collected: false };
}

/**
 * =========================================================================
 *  BUILD COMPLETE CAPYBARA ISLAND WORLD + GHIBLI ATMOSPHERE + PRECISION COLLISIONS
 * =========================================================================
 */
export function buildIslandWorld(scene, lights = {}) {
  const colliders = [];
  const addCircleCollider = (x, z, r, tag = null, active = true) => {
    const c = { type: 'circle', x, z, r, tag, active };
    colliders.push(c);
    return c;
  };
  const addBoxCollider = (minX, maxX, minZ, maxZ, tag = null, active = true) => {
    const c = { type: 'box', minX, maxX, minZ, maxZ, tag, active };
    colliders.push(c);
    return c;
  };
  const addOBBCollider = (cx, cz, hx, hz, rot = 0, tag = null, active = true) => {
    const c = { type: 'obb', cx, cz, hx, hz, rot, tag, active };
    colliders.push(c);
    return c;
  };

  const lamps = [];
  const lanternMats = [];
  const windowMat = new THREE.MeshStandardMaterial({
    map: createWindowTexture(),
    emissive: '#ffd573',
    emissiveIntensity: 0.42,
    roughness: 0.4,
  });

  // =========================================================================
  // 1. STUDIO GHIBLI SKY, OCEAN SHADER, SCULPTED MOUNTAINS, LIGHTHOUSE & BIRDS
  // =========================================================================
  const atmosphere = buildAestheticEnvironment(scene, lights);

  const lightingHooks = {
    onLightingFactor: (nightFactor) => {
      windowMat.emissiveIntensity = 0.32 + nightFactor * 1.15;
      lamps.forEach((l) => {
        l.glow.intensity = nightFactor * 4.4;
        l.lanternMat.emissiveIntensity = 0.45 + nightFactor * 1.1;
      });
      lanternMats.forEach((lm) => {
        lm.emissiveIntensity = 0.55 + nightFactor * 1.05;
      });
    },
  };

  // =========================================================================
  // 2. ISLAND TERRAIN & SCENIC WOODEN DOCK
  // =========================================================================
  const sandBase = new THREE.Mesh(
    new THREE.CylinderGeometry(23.6, 25.0, 1.15, 48),
    mat('#e8cfa4', 0.92)
  );
  sandBase.position.y = -0.58;
  sandBase.receiveShadow = true;
  scene.add(sandBase);

  const groundTex = createIslandGroundTexture();
  const grassDisk = new THREE.Mesh(
    new THREE.CylinderGeometry(23.0, 23.4, 0.25, 48),
    [
      mat('#85bd63', 0.92),
      new THREE.MeshStandardMaterial({ map: groundTex, roughness: 0.92 }),
      mat('#85bd63', 0.92),
    ]
  );
  grassDisk.position.y = -0.125;
  grassDisk.receiveShadow = true;
  scene.add(grassDisk);

  const dockGroup = new THREE.Group();
  dockGroup.position.set(0, 0, 22.8);
  const woodMat = mat('#b98456', 0.88);
  for (let i = 0; i < 8; i++) {
    const plank = new THREE.Mesh(new RoundedBoxGeometry(3.6, 0.16, 0.62, 2, 0.03), woodMat);
    plank.position.set(0, 0.04, -2.2 + i * 0.72);
    dockGroup.add(plank);
  }
  for (const [px, pz] of [
    [-1.7, 2.7],
    [1.7, 2.7],
    [-1.7, -0.5],
    [1.7, -0.5],
  ]) {
    const p = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.18, 1.8, 8), mat('#8a5e3b', 0.9));
    p.position.set(px, -0.15, pz);
    dockGroup.add(p);
    addCircleCollider(px, 22.8 + pz, 0.26);
  }
  setShadows(dockGroup);
  scene.add(dockGroup);

  // =========================================================================
  // 3. POINT 1: RUMAH OWNER (WEST — Exact OBB Colliders)
  // =========================================================================
  const housePos = new THREE.Vector3(-14.2, 0, -2.5);
  const houseRot = 0.55;
  const houseGroup = new THREE.Group();
  houseGroup.position.copy(housePos);
  houseGroup.rotation.y = houseRot;

  const houseWalls = new THREE.Mesh(new RoundedBoxGeometry(6.6, 4.0, 5.4, 4, 0.12), mat('#f5ede0', 0.86));
  houseWalls.position.y = 2.0;
  houseGroup.add(houseWalls);

  const houseBase = new THREE.Mesh(new RoundedBoxGeometry(6.9, 0.6, 5.7, 3, 0.08), mat('#b7afa9', 0.9));
  houseBase.position.y = 0.3;
  houseGroup.add(houseBase);

  const timberMat = mat('#6e5548', 0.88);
  for (const sx of [-3.25, 3.25]) {
    for (const sz of [-2.65, 2.65]) {
      const beam = new THREE.Mesh(new RoundedBoxGeometry(0.28, 4.05, 0.28, 2, 0.04), timberMat);
      beam.position.set(sx, 2.02, sz);
      houseGroup.add(beam);
    }
  }

  const roofMat = mat('#635a68', 0.85);
  const roofLeft = new THREE.Mesh(new RoundedBoxGeometry(7.3, 0.32, 4.1, 3, 0.08), roofMat);
  roofLeft.position.set(0, 4.95, -1.55);
  roofLeft.rotation.x = -0.62;
  const roofRight = new THREE.Mesh(new RoundedBoxGeometry(7.3, 0.32, 4.1, 3, 0.08), roofMat);
  roofRight.position.set(0, 4.95, 1.55);
  roofRight.rotation.x = 0.62;
  houseGroup.add(roofLeft, roofRight);

  const gable = new THREE.Mesh(new THREE.ConeGeometry(3.8, 2.35, 4), mat('#efe4d4', 0.88));
  gable.position.set(0, 4.8, 0);
  gable.rotation.y = Math.PI / 4;
  gable.scale.set(1.22, 1, 1.0);
  houseGroup.add(gable);

  const chimney = new THREE.Mesh(new RoundedBoxGeometry(0.9, 2.2, 0.9, 3, 0.06), mat('#c8b8a8', 0.9));
  chimney.position.set(-1.9, 5.7, -1.1);
  houseGroup.add(chimney);

  const door = new THREE.Mesh(new RoundedBoxGeometry(1.25, 2.2, 0.16, 3, 0.05), mat('#8a5a3d', 0.82));
  door.position.set(-0.9, 1.4, 2.72);
  const doorKnob = new THREE.Mesh(new THREE.SphereGeometry(0.08, 8, 8), mat('#f2c866', 0.3, { metalness: 0.6 }));
  doorKnob.position.set(-0.45, 1.35, 2.84);
  const porchRoof = new THREE.Mesh(new RoundedBoxGeometry(3.2, 0.2, 1.6, 3, 0.05), roofMat);
  porchRoof.position.set(-0.9, 2.95, 3.35);
  porchRoof.rotation.x = 0.25;
  const porchStep = new THREE.Mesh(new RoundedBoxGeometry(2.6, 0.32, 1.5, 3, 0.05), mat('#d5be9e', 0.9));
  porchStep.position.set(-0.9, 0.16, 3.35);
  houseGroup.add(door, doorKnob, porchRoof, porchStep);

  const hWin1 = new THREE.Mesh(new THREE.BoxGeometry(1.3, 1.2, 0.12), windowMat);
  hWin1.position.set(1.65, 2.0, 2.72);
  const hWinTop = new THREE.Mesh(new THREE.BoxGeometry(1.05, 1.0, 0.12), windowMat);
  hWinTop.position.set(0, 4.45, 2.55);
  const flowerBox = new THREE.Mesh(new RoundedBoxGeometry(1.45, 0.34, 0.42, 2, 0.04), mat('#a47149', 0.86));
  flowerBox.position.set(1.65, 1.25, 2.86);
  houseGroup.add(hWin1, hWinTop, flowerBox);

  const wf1 = createFenceSegment(2.6, '#fff8f2');
  wf1.position.set(-4.7, 0, 2.6);
  const wf2 = createFenceSegment(2.6, '#fff8f2');
  wf2.position.set(4.5, 0, 2.3);
  houseGroup.add(wf1, wf2);

  setShadows(houseGroup);
  scene.add(houseGroup);

  const houseLocalToWorld = (lx, lz) => {
    const c = Math.cos(houseRot);
    const s = Math.sin(houseRot);
    return [housePos.x + lx * c + lz * s, housePos.z - lx * s + lz * c];
  };
  addOBBCollider(housePos.x, housePos.z, 3.55, 2.95, houseRot);
  const [pwx, pwz] = houseLocalToWorld(-0.9, 3.35);
  addOBBCollider(pwx, pwz, 1.38, 0.82, houseRot);
  const [wf1x, wf1z] = houseLocalToWorld(-4.7, 2.6);
  addOBBCollider(wf1x, wf1z, 1.4, 0.24, houseRot);
  const [wf2x, wf2z] = houseLocalToWorld(4.5, 2.3);
  addOBBCollider(wf2x, wf2z, 1.4, 0.24, houseRot);

  const houseLamp = createStreetLamp();
  houseLamp.group.position.set(-12.8, 0, 3.6);
  scene.add(houseLamp.group);
  lamps.push(houseLamp);
  addCircleCollider(-12.8, 3.6, 0.4);

  // =========================================================================
  // 4. POINT 2: STORE (NORTH — Exact Box + Props Colliders)
  // =========================================================================
  const storeGroup = new THREE.Group();
  storeGroup.position.set(0, 0, -14.8);

  const storeBody = new THREE.Mesh(new RoundedBoxGeometry(7.8, 4.2, 5.2, 4, 0.14), mat('#c99466', 0.85));
  storeBody.position.y = 2.1;
  storeGroup.add(storeBody);

  const storeFrontPanel = new THREE.Mesh(new RoundedBoxGeometry(7.3, 3.6, 0.25, 3, 0.08), mat('#f2e2cb', 0.86));
  storeFrontPanel.position.set(0, 1.9, 2.55);
  storeGroup.add(storeFrontPanel);

  const storeRoof = new THREE.Mesh(new RoundedBoxGeometry(8.3, 0.55, 5.7, 4, 0.12), mat('#8e6447', 0.86));
  storeRoof.position.y = 4.35;
  storeGroup.add(storeRoof);

  const awning = new THREE.Mesh(
    new RoundedBoxGeometry(7.6, 0.24, 2.0, 3, 0.08),
    new THREE.MeshStandardMaterial({ map: createAwningTexture(), roughness: 0.78 })
  );
  awning.position.set(0, 3.05, 3.35);
  awning.rotation.x = 0.28;
  storeGroup.add(awning);

  const signBoard = new THREE.Mesh(
    new RoundedBoxGeometry(4.4, 1.25, 0.28, 3, 0.06),
    [
      mat('#9c6e4b'),
      mat('#9c6e4b'),
      mat('#9c6e4b'),
      mat('#9c6e4b'),
      new THREE.MeshStandardMaterial({ map: createStoreSignTexture(), roughness: 0.72 }),
      mat('#9c6e4b'),
    ]
  );
  signBoard.position.set(0, 4.95, 2.6);
  storeGroup.add(signBoard);

  const cartTop = new THREE.Group();
  cartTop.position.set(0, 5.95, 2.6);
  const cartBasket = new THREE.Mesh(new RoundedBoxGeometry(1.15, 0.62, 0.65, 3, 0.08), mat('#f29ab2', 0.6));
  const cartHandle = new THREE.Mesh(new RoundedBoxGeometry(0.14, 0.4, 0.6, 2, 0.03), mat('#e37896', 0.6));
  cartHandle.position.set(-0.62, 0.25, 0);
  const wheelL = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.12, 10), mat('#7a6578', 0.6));
  wheelL.rotation.x = Math.PI / 2;
  wheelL.position.set(-0.32, -0.38, 0);
  const wheelR = wheelL.clone();
  wheelR.position.x = 0.32;
  cartTop.add(cartBasket, cartHandle, wheelL, wheelR);
  storeGroup.add(cartTop);

  const sWinL = new THREE.Mesh(new THREE.BoxGeometry(1.7, 1.5, 0.14), windowMat);
  sWinL.position.set(-2.25, 1.6, 2.7);
  const sWinR = sWinL.clone();
  sWinR.position.x = 2.25;
  const sDoor = new THREE.Mesh(new RoundedBoxGeometry(1.5, 2.35, 0.16, 3, 0.05), windowMat);
  sDoor.position.set(0, 1.25, 2.7);
  storeGroup.add(sWinL, sWinR, sDoor);

  const chalkFrame = new THREE.Mesh(new RoundedBoxGeometry(0.75, 1.05, 0.14, 2, 0.03), mat('#55484c', 0.85));
  chalkFrame.position.set(-3.3, 0.55, 3.4);
  chalkFrame.rotation.y = 0.3;
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.44, 0.92, 12), mat('#a57249', 0.86));
  barrel.position.set(3.4, 0.46, 3.2);
  storeGroup.add(chalkFrame, barrel);

  const storeMatFloor = new THREE.Mesh(new RoundedBoxGeometry(2.4, 0.08, 1.4, 2, 0.02), mat('#f2a6be', 0.85));
  storeMatFloor.position.set(0, 0.04, 3.9);
  storeGroup.add(storeMatFloor);

  setShadows(storeGroup);
  scene.add(storeGroup);

  addBoxCollider(-4.15, 4.15, -17.65, -12.0);
  addCircleCollider(-3.3, -11.4, 0.5);
  addCircleCollider(3.4, -11.6, 0.52);

  const storeLampL = createStreetLamp();
  storeLampL.group.position.set(-5.0, 0, -11.4);
  const storeLampR = createStreetLamp();
  storeLampR.group.position.set(5.0, 0, -11.4);
  scene.add(storeLampL.group, storeLampR.group);
  lamps.push(storeLampL, storeLampR);
  addCircleCollider(-5.0, -11.4, 0.4);
  addCircleCollider(5.0, -11.4, 0.4);

  // =========================================================================
  // 5. POINT 3: PETERNAKAN / FARM (EAST)
  // =========================================================================
  const barnPos = new THREE.Vector3(13.8, 0, -4.5);
  const barnRot = -0.5;
  const farmGroup = new THREE.Group();
  farmGroup.position.copy(barnPos);
  farmGroup.rotation.y = barnRot;

  const barnMat = new THREE.MeshStandardMaterial({ map: createBarnPlankTexture(), roughness: 0.86 });
  const trimWhiteMat = mat('#fff7ee', 0.82);

  const barnBody = new THREE.Mesh(new RoundedBoxGeometry(5.6, 3.8, 5.2, 4, 0.1), barnMat);
  barnBody.position.y = 1.9;
  farmGroup.add(barnBody);

  const bRoofL = new THREE.Mesh(new RoundedBoxGeometry(6.1, 0.28, 3.8, 3, 0.06), mat('#9f413c', 0.85));
  bRoofL.position.set(0, 4.65, -1.4);
  bRoofL.rotation.x = -0.62;
  const bRoofR = bRoofL.clone();
  bRoofR.position.z = 1.4;
  bRoofR.rotation.x = 0.62;
  const bGable = new THREE.Mesh(new THREE.ConeGeometry(3.4, 2.2, 4), barnMat);
  bGable.position.set(0, 4.5, 0);
  bGable.rotation.y = Math.PI / 4;
  bGable.scale.set(1.15, 1, 1.0);
  farmGroup.add(bRoofL, bRoofR, bGable);

  const barnDoorFrame = new THREE.Mesh(new RoundedBoxGeometry(2.2, 2.35, 0.16, 2, 0.03), trimWhiteMat);
  barnDoorFrame.position.set(0, 1.2, 2.62);
  const barnDoorInner = new THREE.Mesh(new RoundedBoxGeometry(1.92, 2.08, 0.18, 2, 0.02), barnMat);
  barnDoorInner.position.set(0, 1.2, 2.64);
  const cross1 = new THREE.Mesh(new THREE.BoxGeometry(2.35, 0.18, 0.22), trimWhiteMat);
  cross1.position.set(0, 1.2, 2.66);
  cross1.rotation.z = 0.82;
  const cross2 = cross1.clone();
  cross2.rotation.z = -0.82;
  const loftWin = new THREE.Mesh(new RoundedBoxGeometry(0.95, 0.95, 0.18, 2, 0.03), trimWhiteMat);
  loftWin.position.set(0, 3.6, 2.62);
  const loftGlass = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.72, 0.22), mat('#6c453c', 0.8));
  loftGlass.position.set(0, 3.6, 2.62);
  farmGroup.add(barnDoorFrame, barnDoorInner, cross1, cross2, loftWin, loftGlass);

  const windmillTower = new THREE.Group();
  windmillTower.position.set(4.1, 0, -0.5);
  const towerMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.92, 6.2, 4), mat('#9c6e48', 0.88));
  towerMesh.position.y = 3.1;
  towerMesh.rotation.y = Math.PI / 4;
  windmillTower.add(towerMesh);

  const windmillBlades = new THREE.Group();
  windmillBlades.position.set(0, 5.7, 0.58);
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.3, 10), mat('#754f33', 0.8));
  hub.rotation.x = Math.PI / 2;
  windmillBlades.add(hub);
  for (let i = 0; i < 6; i++) {
    const bladeWrap = new THREE.Group();
    bladeWrap.rotation.z = (i / 6) * Math.PI * 2;
    const blade = new THREE.Mesh(new RoundedBoxGeometry(0.38, 1.9, 0.08, 2, 0.02), mat('#d8b082', 0.85));
    blade.position.y = 1.05;
    bladeWrap.add(blade);
    windmillBlades.add(bladeWrap);
  }
  windmillTower.add(windmillBlades);
  farmGroup.add(windmillTower);

  const hayMat = mat('#f2cf6c', 0.92);
  const hay1 = new THREE.Mesh(new RoundedBoxGeometry(1.5, 0.85, 1.0, 3, 0.1), hayMat);
  hay1.position.set(-3.4, 0.42, 1.8);
  const hay2 = hay1.clone();
  hay2.position.set(-3.1, 1.22, 1.6);
  hay2.rotation.y = 0.25;
  farmGroup.add(hay1, hay2);

  setShadows(farmGroup);
  scene.add(farmGroup);

  const barnLocalToWorld = (lx, lz) => {
    const c = Math.cos(barnRot);
    const s = Math.sin(barnRot);
    return [barnPos.x + lx * c + lz * s, barnPos.z - lx * s + lz * c];
  };
  addOBBCollider(barnPos.x, barnPos.z, 2.98, 2.78, barnRot);
  const [wmx, wmz] = barnLocalToWorld(4.1, -0.5);
  addCircleCollider(wmx, wmz, 1.05);
  const [hx, hz] = barnLocalToWorld(-3.3, 1.75);
  addOBBCollider(hx, hz, 0.9, 0.65, barnRot);

  // Paddock Fences (all rails collided, wide open front gate!)
  const paddockFences = [
    { x: 16.4, z: 3.0, rot: Math.PI / 2, len: 3.2 },
    { x: 16.4, z: 6.2, rot: Math.PI / 2, len: 3.2 },
    { x: 16.4, z: 9.0, rot: Math.PI / 2, len: 2.6 },
    { x: 8.4, z: 10.2, rot: 0, len: 3.6 },
    { x: 12.0, z: 10.2, rot: 0, len: 3.6 },
    { x: 15.0, z: 10.2, rot: 0, len: 2.8 },
    { x: 6.6, z: 1.4, rot: Math.PI / 2, len: 2.6 },
    { x: 6.6, z: 9.0, rot: Math.PI / 2, len: 2.4 },
  ];
  for (const f of paddockFences) {
    const seg = createFenceSegment(f.len, '#bd8758');
    seg.position.set(f.x, 0, f.z);
    seg.rotation.y = f.rot;
    scene.add(seg);
  }
  addBoxCollider(16.15, 16.65, 1.35, 10.4);
  addBoxCollider(6.45, 16.65, 9.95, 10.45);
  addBoxCollider(6.35, 6.85, 0.05, 2.75);
  addBoxCollider(6.35, 6.85, 7.75, 10.35);

  // Capybara Signpost
  const capySign = new THREE.Group();
  capySign.position.set(6.8, 0, 2.7);
  capySign.rotation.y = -0.7;
  const signPost = new THREE.Mesh(new RoundedBoxGeometry(0.24, 1.8, 0.24, 2, 0.04), mat('#8f5f3c', 0.88));
  signPost.position.y = 0.9;
  const signFace = new THREE.Mesh(
    new RoundedBoxGeometry(1.45, 1.1, 0.18, 3, 0.05),
    [
      mat('#9c6b45'),
      mat('#9c6b45'),
      mat('#9c6b45'),
      mat('#9c6b45'),
      new THREE.MeshStandardMaterial({ map: createCapySignTexture(), roughness: 0.82 }),
      mat('#9c6b45'),
    ]
  );
  signFace.position.y = 1.65;
  capySign.add(signPost, signFace);
  setShadows(capySign);
  scene.add(capySign);
  addCircleCollider(6.8, 2.7, 0.45);

  // Water Trough
  const waterTroughPos = new THREE.Vector3(8.6, 0, 8.2);
  const troughGroup = new THREE.Group();
  troughGroup.position.copy(waterTroughPos);
  const troughBox = new THREE.Mesh(new RoundedBoxGeometry(2.2, 0.72, 1.15, 3, 0.08), mat('#9b6842', 0.86));
  troughBox.position.y = 0.36;
  const troughWater = new THREE.Mesh(
    new RoundedBoxGeometry(1.9, 0.14, 0.88, 2, 0.03),
    mat('#57ccff', 0.18, { emissive: '#22a6e8', emissiveIntensity: 0.4 })
  );
  troughWater.position.y = 0.68;
  const sideBucket = new THREE.Mesh(
    new THREE.CylinderGeometry(0.24, 0.18, 0.36, 12),
    mat('#8994b0', 0.5, { metalness: 0.2 })
  );
  sideBucket.position.set(1.38, 0.18, 0.1);
  const troughBeacon = new THREE.Mesh(
    new THREE.RingGeometry(1.35, 1.55, 28),
    new THREE.MeshBasicMaterial({
      color: '#5fd6ff',
      transparent: true,
      opacity: 0.55,
      side: THREE.DoubleSide,
    })
  );
  troughBeacon.rotation.x = -Math.PI / 2;
  troughBeacon.position.y = 0.05;
  troughGroup.add(troughBox, troughWater, sideBucket, troughBeacon);
  setShadows(troughGroup);
  scene.add(troughGroup);
  addBoxCollider(7.45, 9.75, 7.58, 8.82);
  addCircleCollider(9.98, 8.3, 0.3);

  // =========================================================================
  // 6. STORE-PURCHASABLE 3D FARM DECORATIONS (With Dynamic Colliders!)
  // =========================================================================
  const decorations = {};
  const decorColliders = {};

  const gardenDecor = new THREE.Group();
  const lanternColors = ['#ffadc8', '#ffe484', '#c9b7ff', '#a8e6cf', '#ffadc8'];
  for (let i = 0; i < 5; i++) {
    const px = 7.6 + i * 2.05;
    const pz = 9.5;
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 2.3, 8), mat('#8a5f42', 0.85));
    pole.position.set(px, 1.15, pz);
    const lMat = mat(lanternColors[i], 0.25, { emissive: lanternColors[i], emissiveIntensity: 0.65 });
    lanternMats.push(lMat);
    const lantern = new THREE.Mesh(new THREE.SphereGeometry(0.24, 12, 12), lMat);
    lantern.position.set(px, 2.38, pz);
    gardenDecor.add(pole, lantern);
    const fp = createFlowerPatch(lanternColors[i]);
    fp.position.set(px - 0.3, 0, pz - 0.65);
    gardenDecor.add(fp);
  }
  gardenDecor.visible = false;
  scene.add(gardenDecor);
  decorations.garden_lights = gardenDecor;

  const onsenDecor = new THREE.Group();
  onsenDecor.position.set(14.3, 0, 2.4);
  const poolWater = new THREE.Mesh(
    new THREE.CylinderGeometry(1.55, 1.55, 0.25, 20),
    mat('#77e0f7', 0.15, { emissive: '#38c0e6', emissiveIntensity: 0.42 })
  );
  poolWater.position.y = 0.24;
  onsenDecor.add(poolWater);
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2;
    const rock = new THREE.Mesh(
      new THREE.DodecahedronGeometry(0.36 + (i % 3) * 0.08, 1),
      mat(i % 2 === 0 ? '#a9a6b0' : '#c0bbc4', 0.88)
    );
    rock.position.set(Math.cos(a) * 1.68, 0.26, Math.sin(a) * 1.68);
    rock.scale.set(1.2, 0.72, 1.0);
    onsenDecor.add(rock);
  }
  for (const [ox, oz] of [
    [-0.5, 0.35],
    [0.45, -0.4],
    [0.2, 0.6],
  ]) {
    const yz = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 10), mat('#ffaa26', 0.45));
    yz.position.set(ox, 0.38, oz);
    onsenDecor.add(yz);
  }
  const steamPuffs = [];
  for (let i = 0; i < 4; i++) {
    const puff = new THREE.Mesh(
      new THREE.SphereGeometry(0.26, 8, 8),
      new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.42 })
    );
    puff.position.set((i - 1.5) * 0.45, 0.65 + i * 0.35, (i % 2 - 0.5) * 0.4);
    onsenDecor.add(puff);
    steamPuffs.push(puff);
  }
  onsenDecor.visible = false;
  setShadows(onsenDecor);
  scene.add(onsenDecor);
  decorations.mini_onsen = onsenDecor;
  decorColliders.mini_onsen = addCircleCollider(14.3, 2.4, 1.92, 'mini_onsen', false);

  const balloonDecor = new THREE.Group();
  balloonDecor.position.set(14.5, 0, 7.6);
  balloonDecor.rotation.y = -0.6;
  balloonDecor.add(createBench());

  const balloonCluster = new THREE.Group();
  balloonCluster.position.set(1.15, 0.6, -0.2);
  for (const [bx, by, bz, col] of [
    [-0.22, 1.9, 0.1, '#ff9ec4'],
    [0.2, 2.25, -0.1, '#c8b4ff'],
    [0.02, 2.55, 0.16, '#ffe082'],
  ]) {
    const str = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, by, 6), mat('#fff7ee', 0.9));
    str.position.set(bx * 0.5, by * 0.5, bz * 0.5);
    const ball = new THREE.Mesh(
      new THREE.SphereGeometry(0.32, 12, 12),
      mat(col, 0.35, { emissive: col, emissiveIntensity: 0.25 })
    );
    ball.scale.set(0.95, 1.15, 0.95);
    ball.position.set(bx, by, bz);
    balloonCluster.add(str, ball);
  }
  balloonDecor.add(balloonCluster);
  balloonDecor.visible = false;
  setShadows(balloonDecor);
  scene.add(balloonDecor);
  decorations.love_balloons = balloonDecor;
  decorColliders.love_balloons = addOBBCollider(14.5, 7.6, 1.15, 0.5, -0.6, 'love_balloons', false);

  // =========================================================================
  // 7. PLAZA BENCH, LAMPS, TREES, FLOWERS & STARS
  // =========================================================================
  const plazaBench = createBench();
  plazaBench.position.set(-4.2, 0, 8.2);
  plazaBench.rotation.y = 0.55;
  scene.add(plazaBench);
  addOBBCollider(-4.2, 8.2, 1.12, 0.45, 0.55);

  const plazaLamp = createStreetLamp();
  plazaLamp.group.position.set(-3.2, 0, 5.2);
  scene.add(plazaLamp.group);
  lamps.push(plazaLamp);
  addCircleCollider(-3.2, 5.2, 0.4);

  const dockLamp = createStreetLamp();
  dockLamp.group.position.set(2.4, 0, 19.6);
  scene.add(dockLamp.group);
  lamps.push(dockLamp);
  addCircleCollider(2.4, 19.6, 0.4);

  const treePlacements = [
    [-19.5, -6.5, 1.15, '#6cb85b'],
    [-17.8, -11.5, 1.05, '#7bc468'],
    [-11.8, -15.2, 1.18, '#65b056'],
    [-7.5, -18.2, 1.0, '#78c266'],
    [8.2, -17.5, 1.15, '#6db85c'],
    [13.8, -13.5, 1.2, '#7bc468'],
    [19.2, -8.0, 1.05, '#66b258'],
    [19.8, 3.0, 1.12, '#78c468'],
    [18.2, 11.2, 1.0, '#6db85c'],
    [13.2, 18.6, 1.12, '#76c065'],
    [-10.5, 16.0, 1.1, '#6eb95d'],
    [-17.5, 10.5, 1.18, '#78c367'],
    [-20.0, 2.5, 1.0, '#67b357'],
  ];
  for (const [tx, tz, sc, col] of treePlacements) {
    const tr = createTree(sc, col);
    tr.position.set(tx, 0, tz);
    tr.rotation.y = (tx + tz) * 0.7;
    scene.add(tr);
    addCircleCollider(tx, tz, 0.62 * sc);
  }

  for (const [fx, fz, col] of [
    [-5.5, 6.2, '#ff9ec4'],
    [-7.8, 4.8, '#ffffff'],
    [4.6, 8.2, '#ffe378'],
    [5.2, -6.5, '#ff9ec4'],
    [-6.5, -9.2, '#c8b4ff'],
    [3.8, 14.5, '#ffffff'],
    [-4.2, 14.8, '#ff9ec4'],
    [12.5, 12.2, '#ffe378'],
    [-13.0, 7.5, '#ff9ec4'],
    [1.8, -6.8, '#ffffff'],
  ]) {
    const fp = createFlowerPatch(col);
    fp.position.set(fx, 0, fz);
    scene.add(fp);
  }

  const stars = [
    createCollectibleStar(-15.5, 5.4, 'star_house', 'Bintang Taman Rumah Kakek'),
    createCollectibleStar(6.4, -12.6, 'star_store', 'Bintang Samping Toko'),
    createCollectibleStar(16.6, -0.6, 'star_farm', 'Bintang Kincir Peternakan'),
  ];
  stars.forEach((s) => scene.add(s.group));

  // Quest Beacon & Guide Arrow
  const targetBeacon = new THREE.Mesh(
    new THREE.RingGeometry(1.1, 1.5, 32),
    new THREE.MeshBasicMaterial({
      color: '#ffda66',
      transparent: true,
      opacity: 0.65,
      side: THREE.DoubleSide,
    })
  );
  targetBeacon.rotation.x = -Math.PI / 2;
  targetBeacon.position.y = 0.08;
  scene.add(targetBeacon);

  const guideArrow = new THREE.Group();
  const arrowShape = new THREE.Shape();
  arrowShape.moveTo(0, 0.42);
  arrowShape.lineTo(0.28, -0.18);
  arrowShape.lineTo(0.1, -0.1);
  arrowShape.lineTo(0.1, -0.36);
  arrowShape.lineTo(-0.1, -0.36);
  arrowShape.lineTo(-0.1, -0.1);
  arrowShape.lineTo(-0.28, -0.18);
  arrowShape.closePath();
  const arrowGeo = new THREE.ExtrudeGeometry(arrowShape, { depth: 0.08, bevelEnabled: false });
  arrowGeo.center();
  const arrowMesh = new THREE.Mesh(
    arrowGeo,
    new THREE.MeshStandardMaterial({
      color: '#ffd95e',
      emissive: '#ffaa22',
      emissiveIntensity: 0.6,
      roughness: 0.3,
    })
  );
  arrowMesh.rotation.x = -Math.PI / 2;
  guideArrow.add(arrowMesh);
  scene.add(guideArrow);

  // Kakek Owner personal space collider
  addCircleCollider(-10.2, 1.2, 0.52);

  const anchors = {
    spawn: new THREE.Vector3(0, 0, 19.5),
    owner: new THREE.Vector3(-10.2, 0, 1.2),
    store: new THREE.Vector3(0, 0, -10.4),
    farmCenter: new THREE.Vector3(11.4, 0, 5.2),
    waterTrough: waterTroughPos,
    seats: [
      {
        id: 'dock_edge',
        label: '🪑 Duduk di Dermaga',
        pos: new THREE.Vector3(0, 0.14, 24.55),
        facing: 0,
        triggerPos: new THREE.Vector3(0, 0, 23.6),
        unlocked: () => true,
      },
      {
        id: 'plaza_bench',
        label: '🪑 Duduk di Bangku Taman',
        pos: new THREE.Vector3(-4.05, 0.22, 8.42),
        facing: 0.55,
        triggerPos: new THREE.Vector3(-3.5, 0, 9.2),
        unlocked: () => true,
      },
      {
        id: 'farm_bench',
        label: '🪑 Duduk di Bangku Peternakan',
        pos: new THREE.Vector3(14.3, 0.22, 7.82),
        facing: -0.6,
        triggerPos: new THREE.Vector3(13.6, 0, 8.4),
        unlocked: () => balloonDecor.visible,
      },
    ],
  };

  function resolvePosition(pos, radius = 0.52) {
    for (let iter = 0; iter < 3; iter++) {
      const onDockZ = pos.z >= 19.0;
      if (onDockZ && Math.abs(pos.x) < 2.2) {
        pos.x = Math.max(-1.42, Math.min(1.42, pos.x));
        pos.z = Math.min(24.75, pos.z);
      } else {
        const distFromCenter = Math.hypot(pos.x, pos.z);
        if (distFromCenter > 21.6) {
          const s = 21.6 / distFromCenter;
          pos.x *= s;
          pos.z *= s;
        }
      }

      for (const c of colliders) {
        if (!c.active) continue;
        if (c.type === 'circle') {
          const dx = pos.x - c.x;
          const dz = pos.z - c.z;
          const dist = Math.hypot(dx, dz);
          const minDist = c.r + radius;
          if (dist < minDist) {
            if (dist > 0.0001) {
              const push = minDist - dist;
              pos.x += (dx / dist) * push;
              pos.z += (dz / dist) * push;
            } else {
              pos.z += minDist;
            }
          }
        } else if (c.type === 'box') {
          const cx = Math.max(c.minX, Math.min(pos.x, c.maxX));
          const cz = Math.max(c.minZ, Math.min(pos.z, c.maxZ));
          const dx = pos.x - cx;
          const dz = pos.z - cz;
          const dist = Math.hypot(dx, dz);
          if (dist < radius) {
            if (dist > 0.0001) {
              const push = radius - dist;
              pos.x += (dx / dist) * push;
              pos.z += (dz / dist) * push;
            } else {
              const dl = Math.abs(pos.x - c.minX);
              const dr = Math.abs(c.maxX - pos.x);
              const dt = Math.abs(pos.z - c.minZ);
              const db = Math.abs(c.maxZ - pos.z);
              const m = Math.min(dl, dr, dt, db);
              if (m === dl) pos.x = c.minX - radius;
              else if (m === dr) pos.x = c.maxX + radius;
              else if (m === dt) pos.z = c.minZ - radius;
              else pos.z = c.maxZ + radius;
            }
          }
        } else if (c.type === 'obb') {
          const cos = Math.cos(c.rot);
          const sin = Math.sin(c.rot);
          const rx = pos.x - c.cx;
          const rz = pos.z - c.cz;
          const lx = rx * cos - rz * sin;
          const lz = rx * sin + rz * cos;
          const clampedX = Math.max(-c.hx, Math.min(lx, c.hx));
          const clampedZ = Math.max(-c.hz, Math.min(lz, c.hz));
          const dx = lx - clampedX;
          const dz = lz - clampedZ;
          const dist = Math.hypot(dx, dz);
          if (dist < radius) {
            let pushLX = 0;
            let pushLZ = 0;
            if (dist > 0.0001) {
              const push = radius - dist;
              pushLX = (dx / dist) * push;
              pushLZ = (dz / dist) * push;
            } else {
              const penX = c.hx - Math.abs(lx) + radius;
              const penZ = c.hz - Math.abs(lz) + radius;
              if (penX < penZ) pushLX = lx >= 0 ? penX : -penX;
              else pushLZ = lz >= 0 ? penZ : -penZ;
            }
            pos.x += pushLX * cos + pushLZ * sin;
            pos.z += -pushLX * sin + pushLZ * cos;
          }
        }
      }
    }
  }

  // Apply initial dreamy golden morning sky!
  atmosphere.setHour(6.65, null, lightingHooks);
  let worldTime = 0;

  return {
    anchors,
    colliders,
    stars,
    decorations,
    resolvePosition,
    getHour: () => atmosphere.getHour(),
    getClockText: () => formatHourClock(atmosphere.getHour()),
    getPhase: () => getPhaseFromHour(atmosphere.getHour()),
    isAutoCycle: () => atmosphere.isAutoCycle(),
    setAutoCycle: (v) => atmosphere.setAutoCycle(v),
    setHour: (h, renderer) => atmosphere.setHour(h, renderer, lightingHooks),
    setTimeOfDay: (mode, renderer) => atmosphere.setPreset(mode, renderer, lightingHooks),
    getTimeOfDay: () => getPhaseFromHour(atmosphere.getHour()).id,
    setTargetBeacon(pos, visible = true) {
      targetBeacon.visible = visible;
      if (pos) {
        targetBeacon.position.x = pos.x;
        targetBeacon.position.z = pos.z;
      }
    },
    updateGuideArrow(playerPos, targetPos, visible) {
      guideArrow.visible = visible && !!targetPos;
      if (!guideArrow.visible) return;
      const dx = targetPos.x - playerPos.x;
      const dz = targetPos.z - playerPos.z;
      const dist = Math.hypot(dx, dz);
      if (dist < 3.4) {
        guideArrow.visible = false;
        return;
      }
      const dirX = dx / dist;
      const dirZ = dz / dist;
      guideArrow.position.set(
        playerPos.x + dirX * 1.45,
        0.28 + Math.sin(worldTime * 5) * 0.06,
        playerPos.z + dirZ * 1.45
      );
      guideArrow.rotation.y = Math.atan2(dirX, dirZ) + Math.PI;
    },
    unlockDecoration(id) {
      if (decorations[id]) decorations[id].visible = true;
      if (decorColliders[id]) decorColliders[id].active = true;
    },
    update(dt, renderer, allowAutoCycle = true) {
      worldTime += dt;
      atmosphere.update(dt, renderer, lightingHooks, allowAutoCycle);

      windmillBlades.rotation.z -= dt * 0.85;

      for (const s of stars) {
        if (!s.collected) {
          s.starMesh.rotation.y = worldTime * 2.1;
          s.group.position.y = 1.25 + Math.sin(worldTime * 3.2 + s.x) * 0.22;
          s.halo.scale.setScalar(1 + Math.sin(worldTime * 4) * 0.12);
        }
      }

      if (targetBeacon.visible) {
        targetBeacon.scale.setScalar(1 + Math.sin(worldTime * 4.5) * 0.16);
      }

      troughBeacon.scale.setScalar(1 + Math.sin(worldTime * 3.5) * 0.08);

      if (onsenDecor.visible) {
        steamPuffs.forEach((p, idx) => {
          const cycle = (worldTime * 0.65 + idx * 0.25) % 1;
          p.position.y = 0.55 + cycle * 1.35;
          p.scale.setScalar(0.6 + cycle * 0.9);
          p.material.opacity = Math.sin(cycle * Math.PI) * 0.45;
        });
      }

      if (balloonDecor.visible) {
        balloonCluster.rotation.z = Math.sin(worldTime * 2.2) * 0.08;
        balloonCluster.position.y = 0.6 + Math.sin(worldTime * 3) * 0.08;
      }
    },
  };
}
