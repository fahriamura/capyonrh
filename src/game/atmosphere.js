import * as THREE from 'three';

/**
 * Deterministic 2D hash & smooth value noise for organic Ghibli mountain sculpting
 */
function hash2(x, y) {
  const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return s - Math.floor(s);
}

function noise2(x, y) {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx);
  const uy = fy * fy * (3 - 2 * fy);
  const a = hash2(ix, iy);
  const b = hash2(ix + 1, iy);
  const c = hash2(ix, iy + 1);
  const d = hash2(ix + 1, iy + 1);
  return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
}

function fbm(x, y, octaves = 4) {
  let val = 0;
  let amp = 0.5;
  let freq = 1;
  for (let i = 0; i < octaves; i++) {
    val += amp * noise2(x * freq, y * freq);
    freq *= 2.05;
    amp *= 0.48;
  }
  return val;
}

function ridgedNoise(x, y, octaves = 4) {
  let val = 0;
  let amp = 0.55;
  let freq = 1;
  for (let i = 0; i < octaves; i++) {
    const n = 1.0 - Math.abs(noise2(x * freq, y * freq) * 2.0 - 1.0);
    val += amp * n * n;
    freq *= 2.1;
    amp *= 0.48;
  }
  return val;
}

/**
 * 24-Hour Continuous Aesthetic Keyframes (Studio Ghibli / Makoto Shinkai / Cozy Island Palette)
 */
const TIME_KEYFRAMES = [
  {
    hour: 0.0, // Midnight
    top: '#091029',
    mid: '#182452',
    horizon: '#323769',
    glowBand: '#4e5594',
    cloudLight: '#6371a8',
    cloudShadow: '#1e2752',
    fog: '#212a54',
    fogDensity: 0.0046,
    sunColor: '#a8c6ff',
    sunIntensity: 0.58,
    hemiSky: '#5871ba',
    hemiGround: '#24313d',
    hemiIntensity: 0.68,
    rimColor: '#9b8ce8',
    rimIntensity: 0.45,
    waterShallow: '#2d688a',
    waterDeep: '#13244a',
    waterSpecular: '#dbe8ff',
    mtnLit: '#3a4a7a',
    mtnShadow: '#1b2447',
    mtnSnow: '#9eb4e3',
    starStrength: 1.0,
    nightFactor: 1.0,
    exposure: 1.02,
  },
  {
    hour: 4.8, // Pre-dawn twilight
    top: '#18214d',
    mid: '#4a4378',
    horizon: '#b8768f',
    glowBand: '#f2a288',
    cloudLight: '#f5b8a4',
    cloudShadow: '#4d416e',
    fog: '#785a7d',
    fogDensity: 0.0052,
    sunColor: '#ffbe98',
    sunIntensity: 0.72,
    hemiSky: '#a88cb8',
    hemiGround: '#434a54',
    hemiIntensity: 0.78,
    rimColor: '#ffab9c',
    rimIntensity: 0.48,
    waterShallow: '#588aa6',
    waterDeep: '#33406e',
    waterSpecular: '#ffd7b8',
    mtnLit: '#70658f',
    mtnShadow: '#333159',
    mtnSnow: '#edd0d8',
    starStrength: 0.55,
    nightFactor: 0.65,
    exposure: 1.04,
  },
  {
    hour: 6.25, // 06:15 Golden Peach Sunrise!
    top: '#5278c9',
    mid: '#e6a5b8',
    horizon: '#ffdfb0',
    glowBand: '#ffbe7d',
    cloudLight: '#fff0d8',
    cloudShadow: '#cf8ea8',
    fog: '#f5ccb8',
    fogDensity: 0.0045,
    sunColor: '#ffd49c',
    sunIntensity: 1.38,
    hemiSky: '#ffd9cf',
    hemiGround: '#d8c2b2',
    hemiIntensity: 1.04,
    rimColor: '#c9b4ff',
    rimIntensity: 0.42,
    waterShallow: '#68c2cf',
    waterDeep: '#4d82b5',
    waterSpecular: '#ffe6ad',
    mtnLit: '#869e9c',
    mtnShadow: '#6c7296',
    mtnSnow: '#fff2e8',
    starStrength: 0.08,
    nightFactor: 0.2,
    exposure: 1.08,
  },
  {
    hour: 9.0, // Crisp Morning
    top: '#4498eb',
    mid: '#97d3ff',
    horizon: '#edf6f9',
    glowBand: '#fff7d6',
    cloudLight: '#ffffff',
    cloudShadow: '#c7ddf2',
    fog: '#cce7fa',
    fogDensity: 0.0036,
    sunColor: '#fff7e0',
    sunIntensity: 1.48,
    hemiSky: '#d9f0ff',
    hemiGround: '#ded4c2',
    hemiIntensity: 1.15,
    rimColor: '#e2d9ff',
    rimIntensity: 0.34,
    waterShallow: '#58d4dc',
    waterDeep: '#3593d4',
    waterSpecular: '#fffbe6',
    mtnLit: '#6fa88f',
    mtnShadow: '#588296',
    mtnSnow: '#ffffff',
    starStrength: 0.0,
    nightFactor: 0.0,
    exposure: 1.08,
  },
  {
    hour: 12.5, // 12:30 Bright Ghibli Midday
    top: '#3489e6',
    mid: '#87ccff',
    horizon: '#e6f5ff',
    glowBand: '#fffbe6',
    cloudLight: '#ffffff',
    cloudShadow: '#bfd8f2',
    fog: '#c4e4fc',
    fogDensity: 0.0034,
    sunColor: '#fff9e8',
    sunIntensity: 1.54,
    hemiSky: '#dcf2ff',
    hemiGround: '#e2d8c8',
    hemiIntensity: 1.18,
    rimColor: '#dce6ff',
    rimIntensity: 0.32,
    waterShallow: '#4fd6df',
    waterDeep: '#2b88cf',
    waterSpecular: '#ffffff',
    mtnLit: '#69a68b',
    mtnShadow: '#527e96',
    mtnSnow: '#ffffff',
    starStrength: 0.0,
    nightFactor: 0.0,
    exposure: 1.09,
  },
  {
    hour: 16.2, // Warm Late Afternoon
    top: '#4c79cf',
    mid: '#b3b9e8',
    horizon: '#ffe0b5',
    glowBand: '#ffc078',
    cloudLight: '#fff0d1',
    cloudShadow: '#b09cc4',
    fog: '#efd3bc',
    fogDensity: 0.0042,
    sunColor: '#ffcf8f',
    sunIntensity: 1.44,
    hemiSky: '#ffe0c4',
    hemiGround: '#d8c0a8',
    hemiIntensity: 1.05,
    rimColor: '#d9b0ff',
    rimIntensity: 0.42,
    waterShallow: '#5cc4c7',
    waterDeep: '#3f76ad',
    waterSpecular: '#ffe099',
    mtnLit: '#869a8a',
    mtnShadow: '#646e91',
    mtnSnow: '#fff0de',
    starStrength: 0.0,
    nightFactor: 0.12,
    exposure: 1.07,
  },
  {
    hour: 17.8, // 17:48 Dreamy Shinkai / Ghibli Golden Sunset!
    top: '#323478',
    mid: '#c25e84',
    horizon: '#ffa861',
    glowBand: '#ff8a4c',
    cloudLight: '#ffd29e',
    cloudShadow: '#854673',
    fog: '#e38f7c',
    fogDensity: 0.0052,
    sunColor: '#ffa359',
    sunIntensity: 1.4,
    hemiSky: '#ffb899',
    hemiGround: '#755f5c',
    hemiIntensity: 0.9,
    rimColor: '#a675db',
    rimIntensity: 0.56,
    waterShallow: '#7d8fa8',
    waterDeep: '#494778',
    waterSpecular: '#ffc470',
    mtnLit: '#8f6582',
    mtnShadow: '#463c6e',
    mtnSnow: '#ffd4b5',
    starStrength: 0.22,
    nightFactor: 0.65,
    exposure: 1.05,
  },
  {
    hour: 19.3, // 19:18 Blue-Hour Magic Dusk
    top: '#121a45',
    mid: '#313473',
    horizon: '#7d5682',
    glowBand: '#c9788b',
    cloudLight: '#8a6d9c',
    cloudShadow: '#2b2d5c',
    fog: '#3d396b',
    fogDensity: 0.005,
    sunColor: '#b5c8ff',
    sunIntensity: 0.68,
    hemiSky: '#6b75b5',
    hemiGround: '#323c4a',
    hemiIntensity: 0.72,
    rimColor: '#b08cf0',
    rimIntensity: 0.48,
    waterShallow: '#39688a',
    waterDeep: '#1d2b57',
    waterSpecular: '#e6d8ff',
    mtnLit: '#4c4e80',
    mtnShadow: '#252952',
    mtnSnow: '#b5b8e3',
    starStrength: 0.85,
    nightFactor: 0.95,
    exposure: 1.03,
  },
  {
    hour: 21.5, // Starry Cozy Night
    top: '#091029',
    mid: '#182452',
    horizon: '#323769',
    glowBand: '#4e5594',
    cloudLight: '#6371a8',
    cloudShadow: '#1e2752',
    fog: '#212a54',
    fogDensity: 0.0046,
    sunColor: '#a8c6ff',
    sunIntensity: 0.58,
    hemiSky: '#5871ba',
    hemiGround: '#24313d',
    hemiIntensity: 0.68,
    rimColor: '#9b8ce8',
    rimIntensity: 0.45,
    waterShallow: '#2d688a',
    waterDeep: '#13244a',
    waterSpecular: '#dbe8ff',
    mtnLit: '#3a4a7a',
    mtnShadow: '#1b2447',
    mtnSnow: '#9eb4e3',
    starStrength: 1.0,
    nightFactor: 1.0,
    exposure: 1.02,
  },
];

const _cA = new THREE.Color();
const _cB = new THREE.Color();
function lerpHex(hexA, hexB, t, out = new THREE.Color()) {
  _cA.set(hexA);
  _cB.set(hexB);
  return out.copy(_cA).lerp(_cB, t);
}

/**
 * Sample smoothly interpolated atmosphere state for any hour in [0, 24)
 */
function sampleTimeState(hourRaw) {
  const hour = ((hourRaw % 24) + 24) % 24;
  let k0 = TIME_KEYFRAMES[TIME_KEYFRAMES.length - 1];
  let k1 = TIME_KEYFRAMES[0];
  let span = 24 - k0.hour + k1.hour;
  let t = 0;

  for (let i = 0; i < TIME_KEYFRAMES.length - 1; i++) {
    if (hour >= TIME_KEYFRAMES[i].hour && hour <= TIME_KEYFRAMES[i + 1].hour) {
      k0 = TIME_KEYFRAMES[i];
      k1 = TIME_KEYFRAMES[i + 1];
      span = k1.hour - k0.hour;
      t = span > 0 ? (hour - k0.hour) / span : 0;
      break;
    }
  }
  if (hour > TIME_KEYFRAMES[TIME_KEYFRAMES.length - 1].hour) {
    k0 = TIME_KEYFRAMES[TIME_KEYFRAMES.length - 1];
    k1 = TIME_KEYFRAMES[0];
    span = 24 - k0.hour + k1.hour;
    t = (hour - k0.hour) / span;
  }

  // Smoothstep for silky transitions
  const s = t * t * (3 - 2 * t);
  const mixNum = (a, b) => a + (b - a) * s;

  return {
    top: lerpHex(k0.top, k1.top, s),
    mid: lerpHex(k0.mid, k1.mid, s),
    horizon: lerpHex(k0.horizon, k1.horizon, s),
    glowBand: lerpHex(k0.glowBand, k1.glowBand, s),
    cloudLight: lerpHex(k0.cloudLight, k1.cloudLight, s),
    cloudShadow: lerpHex(k0.cloudShadow, k1.cloudShadow, s),
    fog: lerpHex(k0.fog, k1.fog, s),
    fogDensity: mixNum(k0.fogDensity, k1.fogDensity),
    sunColor: lerpHex(k0.sunColor, k1.sunColor, s),
    sunIntensity: mixNum(k0.sunIntensity, k1.sunIntensity),
    hemiSky: lerpHex(k0.hemiSky, k1.hemiSky, s),
    hemiGround: lerpHex(k0.hemiGround, k1.hemiGround, s),
    hemiIntensity: mixNum(k0.hemiIntensity, k1.hemiIntensity),
    rimColor: lerpHex(k0.rimColor, k1.rimColor, s),
    rimIntensity: mixNum(k0.rimIntensity, k1.rimIntensity),
    waterShallow: lerpHex(k0.waterShallow, k1.waterShallow, s),
    waterDeep: lerpHex(k0.waterDeep, k1.waterDeep, s),
    waterSpecular: lerpHex(k0.waterSpecular, k1.waterSpecular, s),
    mtnLit: lerpHex(k0.mtnLit, k1.mtnLit, s),
    mtnShadow: lerpHex(k0.mtnShadow, k1.mtnShadow, s),
    mtnSnow: lerpHex(k0.mtnSnow, k1.mtnSnow, s),
    starStrength: mixNum(k0.starStrength, k1.starStrength),
    nightFactor: mixNum(k0.nightFactor, k1.nightFactor),
    exposure: mixNum(k0.exposure, k1.exposure),
  };
}

export function getPhaseFromHour(hourRaw) {
  const h = ((hourRaw % 24) + 24) % 24;
  if (h >= 5.0 && h < 8.2) return { id: 'sunrise', icon: '🌅', label: 'Sunrise' };
  if (h >= 8.2 && h < 16.5) return { id: 'day', icon: '☀️', label: 'Siang' };
  if (h >= 16.5 && h < 19.3) return { id: 'sunset', icon: '🌇', label: 'Sunset' };
  return { id: 'night', icon: '🌙', label: 'Malam' };
}

export function formatHourClock(hourRaw) {
  const h = ((hourRaw % 24) + 24) % 24;
  const hh = Math.floor(h);
  const mm = Math.floor((h - hh) * 60);
  return `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`;
}

export const PRESET_HOURS = {
  sunrise: 6.25, // 06:15
  day: 12.25,    // 12:15
  sunset: 17.8,  // 17:48
  night: 21.5,   // 21:30
};

/**
 * Build continuous organic FBM/Ridged sculpted 360° mountain range mesh (ZERO pointy cones!)
 */
function createSculptedMountainRing(innerR, outerR, maxHeight, seed, segAround = 156, segRadial = 12) {
  const geo = new THREE.BufferGeometry();
  const positions = [];
  const heightsNorm = [];
  const indices = [];

  for (let i = 0; i <= segAround; i++) {
    const u = i / segAround;
    const ang = u * Math.PI * 2;
    const ca = Math.cos(ang);
    const sa = Math.sin(ang);

    // Wide organic ridge variation around the 360° horizon (leaves scenic open bays between mountain massifs!)
    const bayMask = Math.max(
      0.14,
      0.55 +
        0.38 * Math.sin(ang * 3.0 + seed) +
        0.26 * Math.cos(ang * 5.0 - seed * 1.4) +
        0.16 * Math.sin(ang * 7.0 + seed * 0.7)
    );

    for (let j = 0; j <= segRadial; j++) {
      const v = j / segRadial; // 0 = inner shore, 0.5 = ridge spine, 1 = outer drop
      const r = innerR + (outerR - innerR) * v;
      const x = ca * r;
      const z = sa * r;

      // Smooth bell profile across radial slice so base sinks cleanly beneath ocean!
      const radialProfile = Math.sin(v * Math.PI);
      const sharpProfile = Math.pow(radialProfile, 1.35);

      const nFbm = fbm(ca * 3.2 + seed, sa * 3.2 + seed * 0.6, 4);
      const nRidge = ridgedNoise(ca * 4.8 - seed * 0.8, sa * 4.8 + seed * 1.1, 4);

      const elev = (nFbm * 0.45 + nRidge * 0.72) * bayMask * sharpProfile * maxHeight;
      const y = -1.6 + elev;

      positions.push(x, y, z);
      heightsNorm.push(Math.min(1, elev / (maxHeight * 0.78)));
    }
  }

  const stride = segRadial + 1;
  for (let i = 0; i < segAround; i++) {
    for (let j = 0; j < segRadial; j++) {
      const a = i * stride + j;
      const b = (i + 1) * stride + j;
      const c = (i + 1) * stride + (j + 1);
      const d = i * stride + (j + 1);
      indices.push(a, d, b);
      indices.push(b, d, c);
    }
  }

  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('aHeight', new THREE.Float32BufferAttribute(heightsNorm, 1));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

/**
 * Build a soft rounded Ghibli pine islet with a charming coastal lighthouse or trees!
 */
function createDistantIslet(x, z, radius, height, withLighthouse = false) {
  const group = new THREE.Group();
  group.position.set(x, -1.1, z);

  // Sculpted organic rounded island mound
  const moundGeo = new THREE.SphereGeometry(radius, 22, 14, 0, Math.PI * 2, 0, Math.PI * 0.55);
  const posAttr = moundGeo.attributes.position;
  for (let i = 0; i < posAttr.count; i++) {
    const vx = posAttr.getX(i);
    const vy = posAttr.getY(i);
    const vz = posAttr.getZ(i);
    const n = 0.85 + 0.3 * fbm(vx * 0.25 + x, vz * 0.25 + z, 3);
    posAttr.setXYZ(i, vx * n, vy * (height / radius) * n, vz * n);
  }
  moundGeo.computeVertexNormals();

  const isletMat = new THREE.MeshStandardMaterial({
    color: '#67a66a',
    roughness: 0.92,
  });
  const mound = new THREE.Mesh(moundGeo, isletMat);
  group.add(mound);

  // Soft sandy shoreline rim
  const beach = new THREE.Mesh(
    new THREE.CylinderGeometry(radius * 0.98, radius * 1.12, 0.7, 20),
    new THREE.MeshStandardMaterial({ color: '#e2cba5', roughness: 0.95 })
  );
  beach.position.y = 0.22;
  group.add(beach);

  // Cluster of cute miniature Ghibli pines
  const pineMat = new THREE.MeshStandardMaterial({ color: '#4d8c57', roughness: 0.88 });
  const trunkMat = new THREE.MeshStandardMaterial({ color: '#7d5a3f', roughness: 0.9 });
  const count = withLighthouse ? 5 : 7;
  for (let i = 0; i < count; i++) {
    const a = (i / count) * Math.PI * 2 + 0.4;
    const r = radius * (withLighthouse ? 0.48 : 0.32 + (i % 2) * 0.2);
    const tx = Math.cos(a) * r;
    const tz = Math.sin(a) * r;
    const ty = height * (1 - (r / radius) * 0.65);

    const tree = new THREE.Group();
    tree.position.set(tx, ty, tz);
    const tr = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.24, 1.1, 6), trunkMat);
    tr.position.y = 0.5;
    const crown1 = new THREE.Mesh(new THREE.SphereGeometry(1.15, 10, 8), pineMat);
    crown1.position.y = 1.65;
    crown1.scale.set(1.0, 0.82, 1.0);
    const crown2 = new THREE.Mesh(new THREE.SphereGeometry(0.82, 10, 8), pineMat);
    crown2.position.y = 2.45;
    tree.add(tr, crown1, crown2);
    group.add(tree);
  }

  let lighthouseBeacon = null;
  let lighthouseBeam = null;

  if (withLighthouse) {
    const lh = new THREE.Group();
    lh.position.set(0, height * 0.88, 0);

    const baseTower = new THREE.Mesh(
      new THREE.CylinderGeometry(0.75, 1.2, 5.2, 12),
      new THREE.MeshStandardMaterial({ color: '#faf4ea', roughness: 0.82 })
    );
    baseTower.position.y = 2.6;
    const stripe = new THREE.Mesh(
      new THREE.CylinderGeometry(0.92, 1.04, 1.35, 12),
      new THREE.MeshStandardMaterial({ color: '#d96b62', roughness: 0.8 })
    );
    stripe.position.y = 2.8;
    const gallery = new THREE.Mesh(
      new THREE.CylinderGeometry(0.95, 0.85, 0.35, 12),
      new THREE.MeshStandardMaterial({ color: '#5b4e57', roughness: 0.7 })
    );
    gallery.position.y = 5.25;

    const beaconMat = new THREE.MeshStandardMaterial({
      color: '#fff2b0',
      emissive: '#ffcf66',
      emissiveIntensity: 0.4,
      roughness: 0.2,
    });
    lighthouseBeacon = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.95, 10), beaconMat);
    lighthouseBeacon.position.y = 5.85;

    const roof = new THREE.Mesh(
      new THREE.ConeGeometry(0.86, 0.95, 10),
      new THREE.MeshStandardMaterial({ color: '#c95c55', roughness: 0.75 })
    );
    roof.position.y = 6.75;

    // Volumetric glowing rotating lighthouse beam (shines at Sunset & Malam!)
    lighthouseBeam = new THREE.Group();
    lighthouseBeam.position.y = 5.85;
    const beamMat = new THREE.MeshBasicMaterial({
      color: '#ffe9a3',
      transparent: true,
      opacity: 0.0,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
    });
    const beamCone = new THREE.Mesh(new THREE.ConeGeometry(3.8, 28, 12, 1, true), beamMat);
    beamCone.rotation.z = Math.PI / 2;
    beamCone.position.x = 14;
    const beamCone2 = beamCone.clone();
    beamCone2.rotation.z = -Math.PI / 2;
    beamCone2.position.x = -14;
    lighthouseBeam.add(beamCone, beamCone2);

    lh.add(baseTower, stripe, gallery, lighthouseBeacon, roof, lighthouseBeam);
    group.add(lh);
  }

  return { group, lighthouseBeacon, lighthouseBeam };
}

/**
 * Cute distant sailboat gently cruising the outer lagoon!
 */
function createSailboat() {
  const g = new THREE.Group();
  const hull = new THREE.Mesh(
    new THREE.BoxGeometry(1.1, 0.55, 2.7),
    new THREE.MeshStandardMaterial({ color: '#f7efe6', roughness: 0.75 })
  );
  hull.position.y = 0.25;
  const trim = new THREE.Mesh(
    new THREE.BoxGeometry(1.16, 0.16, 2.76),
    new THREE.MeshStandardMaterial({ color: '#d46d6a', roughness: 0.75 })
  );
  trim.position.y = 0.5;
  const mast = new THREE.Mesh(
    new THREE.CylinderGeometry(0.05, 0.06, 3.2, 6),
    new THREE.MeshStandardMaterial({ color: '#8f6240', roughness: 0.85 })
  );
  mast.position.y = 1.9;

  const sailShape = new THREE.Shape();
  sailShape.moveTo(0, 0);
  sailShape.lineTo(0, 2.6);
  sailShape.quadraticCurveTo(0.95, 1.3, 1.55, 0.15);
  sailShape.closePath();
  const sail = new THREE.Mesh(
    new THREE.ShapeGeometry(sailShape),
    new THREE.MeshStandardMaterial({
      color: '#fffaf0',
      roughness: 0.75,
      side: THREE.DoubleSide,
    })
  );
  sail.rotation.y = Math.PI / 2;
  sail.position.set(0, 0.75, 0.15);
  g.add(hull, trim, mast, sail);
  return g;
}

/**
 * Fluffy multi-sphere painterly Ghibli cloud puff (NO blocky cubes!)
 */
function createFluffyCloud(cloudMat, scale = 1) {
  const g = new THREE.Group();
  const puffs = [
    [0, 0, 0, 2.6, 1.6, 2.0],
    [2.1, -0.25, 0.3, 2.0, 1.25, 1.6],
    [-2.2, -0.3, -0.2, 1.9, 1.2, 1.55],
    [0.8, 0.95, -0.2, 1.85, 1.35, 1.6],
    [-0.95, 0.75, 0.35, 1.65, 1.2, 1.5],
  ];
  for (const [px, py, pz, sx, sy, sz] of puffs) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(1, 12, 10), cloudMat);
    m.position.set(px, py, pz);
    m.scale.set(sx, sy, sz);
    g.add(m);
  }
  g.scale.setScalar(scale);
  return g;
}

/**
 * =========================================================================
 *  BUILD COMPLETE STUDIO GHIBLI / COZY 24H ATMOSPHERE, OCEAN & HORIZON
 * =========================================================================
 */
export function buildAestheticEnvironment(scene, lights = {}) {
  // =========================================================================
  // 1. PROCEDURAL GHIBLI SKY DOME (Gradient + Sun/Moon + Cumulus Clouds + Stars + Milky Way!)
  // =========================================================================
  const skyUniforms = {
    uTime: { value: 0 },
    uTopColor: { value: new THREE.Color('#3489e6') },
    uMidColor: { value: new THREE.Color('#87ccff') },
    uHorizonColor: { value: new THREE.Color('#e6f5ff') },
    uGlowBandColor: { value: new THREE.Color('#fffbe6') },
    uCloudLight: { value: new THREE.Color('#ffffff') },
    uCloudShadow: { value: new THREE.Color('#bfd8f2') },
    uSunDir: { value: new THREE.Vector3(0.4, 0.65, 0.4).normalize() },
    uMoonDir: { value: new THREE.Vector3(-0.35, 0.55, 0.72).normalize() },
    uSunVis: { value: 1.0 },
    uMoonVis: { value: 0.0 },
    uStarStrength: { value: 0.0 },
  };

  const skyMat = new THREE.ShaderMaterial({
    uniforms: skyUniforms,
    side: THREE.BackSide,
    depthWrite: false,
    vertexShader: `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform vec3 uTopColor;
      uniform vec3 uMidColor;
      uniform vec3 uHorizonColor;
      uniform vec3 uGlowBandColor;
      uniform vec3 uCloudLight;
      uniform vec3 uCloudShadow;
      uniform vec3 uSunDir;
      uniform vec3 uMoonDir;
      uniform float uSunVis;
      uniform float uMoonVis;
      uniform float uStarStrength;
      varying vec3 vDir;

      float hash(vec2 p) {
        return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
      }

      float noise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        float a = hash(i);
        float b = hash(i + vec2(1.0, 0.0));
        float c = hash(i + vec2(0.0, 1.0));
        float d = hash(i + vec2(1.0, 1.0));
        return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
      }

      float fbm(vec2 p) {
        float v = 0.0;
        float a = 0.5;
        mat2 rot = mat2(0.8, 0.6, -0.6, 0.8);
        for (int i = 0; i < 4; i++) {
          v += a * noise(p);
          p = rot * p * 2.04 + vec2(17.1, 31.7);
          a *= 0.5;
        }
        return v;
      }

      void main() {
        vec3 d = normalize(vDir);
        float h = clamp(d.y, 0.0, 1.0);

        // Smooth 3-stop painterly sky gradient
        vec3 col = mix(uHorizonColor, uMidColor, smoothstep(0.0, 0.30, h));
        col = mix(col, uTopColor, smoothstep(0.22, 0.86, h));

        // Warm horizon atmospheric glow band around Sun azimuth
        vec3 sDir = normalize(uSunDir);
        float sunAmt = max(dot(d, sDir), 0.0);
        float horizBand = exp(-h * 5.2) * (0.35 + 0.65 * pow(sunAmt, 2.0));
        col = mix(col, uGlowBandColor, clamp(horizBand * 0.72, 0.0, 0.85));

        // Luminous Sun orb + Mie scattering bloom
        if (uSunVis > 0.01) {
          float sunHalo = pow(sunAmt, 10.0) * 0.42 + pow(sunAmt, 80.0) * 0.75;
          float sunDisk = smoothstep(0.9978, 0.9992, sunAmt);
          col += uGlowBandColor * sunHalo * uSunVis;
          col = mix(col, vec3(1.0, 0.98, 0.88), sunDisk * uSunVis);
        }

        // Luminous Moon orb + silver-lavender lunar halo + subtle crescent/crater shade
        vec3 mDir = normalize(uMoonDir);
        float moonAmt = max(dot(d, mDir), 0.0);
        if (uMoonVis > 0.01) {
          float moonHalo = pow(moonAmt, 18.0) * 0.32 + pow(moonAmt, 120.0) * 0.55;
          float moonDisk = smoothstep(0.9985, 0.9993, moonAmt);
          col += vec3(0.78, 0.85, 1.0) * moonHalo * uMoonVis;
          col = mix(col, vec3(1.0, 0.97, 0.88), moonDisk * uMoonVis);
        }

        // Procedural Twinkling Starfield + Subtle Milky Way Dust Band at Night!
        if (uStarStrength > 0.01 && h > 0.04) {
          vec2 skyUv = d.xz / (h + 0.35);
          // Milky Way soft diagonal ribbon
          float mwDist = abs(d.x * 0.65 - d.z * 0.45 + 0.25 - (h - 0.45) * 0.5);
          float mw = exp(-mwDist * 5.5) * fbm(skyUv * 2.4 + vec2(3.2, 1.7));
          col += vec3(0.42, 0.48, 0.78) * mw * 0.34 * uStarStrength * smoothstep(0.05, 0.3, h);

          // Crisp twinkling stars grid
          vec2 sg = floor(skyUv * 95.0);
          vec2 sf = fract(skyUv * 95.0) - 0.5;
          float rnd = hash(sg);
          if (rnd > 0.968) {
            float twinkle = 0.62 + 0.38 * sin(uTime * (2.2 + rnd * 4.0) + rnd * 62.0);
            float dist = length(sf);
            float star = smoothstep(0.24, 0.02, dist) * twinkle;
            vec3 starCol = mix(vec3(0.85, 0.92, 1.0), vec3(1.0, 0.94, 0.78), fract(rnd * 37.0));
            col += starCol * star * uStarStrength * smoothstep(0.04, 0.22, h);
          }
        }

        // Painterly Ghibli Cumulus Cloud Layer drifting softly across upper sky!
        if (h > 0.03) {
          vec2 cUv = (d.xz / (h + 0.22)) * 1.15 + vec2(uTime * 0.009, uTime * 0.004);
          float c1 = fbm(cUv);
          float c2 = fbm(cUv * 2.1 + vec2(-uTime * 0.005, 4.3));
          float cloudMask = smoothstep(0.50, 0.76, c1 * 0.72 + c2 * 0.32);
          // Fade clouds cleanly near horizon so mountains blend naturally
          cloudMask *= smoothstep(0.03, 0.22, h) * smoothstep(0.95, 0.55, h);

          // Painterly cel-soft sunlit rim shading on clouds!
          float cloudLit = clamp(0.38 + 0.62 * smoothstep(0.35, 0.85, c2 + sunAmt * 0.4), 0.0, 1.0);
          vec3 cCol = mix(uCloudShadow, uCloudLight, cloudLit);
          // Golden/pink rim glow on clouds near sunset/sunrise sun
          cCol += uGlowBandColor * pow(sunAmt, 5.0) * 0.38 * uSunVis;
          col = mix(col, cCol, cloudMask * 0.82);
        }

        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  const skyDome = new THREE.Mesh(new THREE.SphereGeometry(230, 36, 24), skyMat);
  scene.add(skyDome);

  // =========================================================================
  // 2. PAINTERLY GHIBLI OCEAN WATER SHADER (Waves + Foam + Sun/Moon Glitter!)
  // =========================================================================
  const waterUniforms = {
    uTime: { value: 0 },
    uShallowColor: { value: new THREE.Color('#4fd6df') },
    uDeepColor: { value: new THREE.Color('#2b88cf') },
    uHorizonColor: { value: new THREE.Color('#e6f5ff') },
    uSpecColor: { value: new THREE.Color('#ffffff') },
    uLightDir: { value: new THREE.Vector3(0.4, 0.65, 0.4).normalize() },
    uLightStrength: { value: 1.0 },
  };

  const waterMat = new THREE.ShaderMaterial({
    uniforms: waterUniforms,
    vertexShader: `
      uniform float uTime;
      varying vec3 vWorldPos;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        // Gentle rolling coastal swell
        float swell = sin(wp.x * 0.14 + uTime * 1.1) * cos(wp.z * 0.12 + uTime * 0.85) * 0.08;
        wp.y += swell;
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform vec3 uShallowColor;
      uniform vec3 uDeepColor;
      uniform vec3 uHorizonColor;
      uniform vec3 uSpecColor;
      uniform vec3 uLightDir;
      uniform float uLightStrength;
      varying vec3 vWorldPos;

      float hash(vec2 p) {
        return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
      }
      float noise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
          mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x),
          f.y
        );
      }

      void main() {
        vec2 p = vWorldPos.xz;
        float distFromIsland = length(p);

        // Animated layered stylized water ripple normal
        float r1 = noise(p * 0.28 + vec2(uTime * 0.35, uTime * 0.22));
        float r2 = noise(p * 0.58 - vec2(uTime * 0.28, -uTime * 0.40));
        float ripple = r1 * 0.6 + r2 * 0.4;

        // Shallow turquoise lagoon near our cozy island -> deep sea further out
        float shallowMask = 1.0 - smoothstep(23.5, 44.0, distFromIsland);
        vec3 col = mix(uDeepColor, uShallowColor, shallowMask);

        // Subtle stylized caustic sparkle shimmer in shallow lagoon
        float caustic = smoothstep(0.68, 0.88, ripple);
        col += vec3(0.22, 0.26, 0.28) * caustic * (0.25 + 0.55 * shallowMask);

        // Animated concentric shoreline foam rings lapping gently around island!
        float waveLap = sin(distFromIsland * 1.45 - uTime * 2.1 + r1 * 3.0);
        float shoreBand = (1.0 - smoothstep(23.6, 27.6, distFromIsland));
        float foam = smoothstep(0.45, 0.78, waveLap * 0.5 + 0.5) * shoreBand;
        float innerFoam = 1.0 - smoothstep(23.6, 24.9, distFromIsland + r2 * 0.5);
        col = mix(col, vec3(0.96, 0.99, 1.0), clamp(foam * 0.62 + innerFoam * 0.78, 0.0, 0.88));

        // Fresnel sky reflection + dancing Sun/Moon glitter path across the ocean!
        vec3 viewDir = normalize(cameraPosition - vWorldPos);
        vec3 norm = normalize(vec3((r1 - 0.5) * 0.26, 1.0, (r2 - 0.5) * 0.26));
        float fresnel = pow(1.0 - max(dot(viewDir, norm), 0.0), 3.2);
        col = mix(col, uHorizonColor, fresnel * 0.48);

        vec3 lDir = normalize(uLightDir);
        vec3 halfV = normalize(lDir + viewDir);
        float specBase = max(dot(norm, halfV), 0.0);
        float glitterPath = pow(specBase, 42.0) * 0.85 + pow(specBase, 190.0) * 1.45;
        float sparkleBreakup = smoothstep(0.44, 0.78, r2);
        col += uSpecColor * glitterPath * (0.45 + 0.85 * sparkleBreakup) * uLightStrength;

        // Seamless distance mist blend into sky horizon
        float distCam = length(cameraPosition - vWorldPos);
        float haze = smoothstep(75.0, 205.0, distCam);
        col = mix(col, uHorizonColor, haze);

        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });

  const water = new THREE.Mesh(new THREE.PlaneGeometry(420, 420, 72, 72), waterMat);
  water.rotation.x = -Math.PI / 2;
  water.position.y = -0.88;
  scene.add(water);

  // =========================================================================
  // 3. SCULPTED LAYERED GHIBLI MOUNTAIN RANGES (Atmospheric Perspective Shader!)
  // =========================================================================
  const makeMountainMat = (hazeStart, hazeEnd, snowStart, tintMix = 0.0) =>
    new THREE.ShaderMaterial({
      uniforms: {
        uSunDir: skyUniforms.uSunDir,
        uLitColor: { value: new THREE.Color('#69a68b') },
        uShadowColor: { value: new THREE.Color('#527e96') },
        uSnowColor: { value: new THREE.Color('#ffffff') },
        uHorizonColor: skyUniforms.uHorizonColor,
        uGlowColor: skyUniforms.uGlowBandColor,
        uHazeRange: { value: new THREE.Vector2(hazeStart, hazeEnd) },
        uSnowStart: { value: snowStart },
        uTintMix: { value: tintMix },
      },
      vertexShader: `
        attribute float aHeight;
        varying vec3 vNormal;
        varying vec3 vWorldPos;
        varying float vHeight;
        void main() {
          vHeight = aHeight;
          vNormal = normalize(mat3(modelMatrix) * normal);
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform vec3 uSunDir;
        uniform vec3 uLitColor;
        uniform vec3 uShadowColor;
        uniform vec3 uSnowColor;
        uniform vec3 uHorizonColor;
        uniform vec3 uGlowColor;
        uniform vec2 uHazeRange;
        uniform float uSnowStart;
        uniform float uTintMix;
        varying vec3 vNormal;
        varying vec3 vWorldPos;
        varying float vHeight;

        void main() {
          vec3 n = normalize(vNormal);
          vec3 s = normalize(uSunDir);
          float ndl = dot(n, s) * 0.5 + 0.5;
          // Painterly soft-stepped Ghibli cel shading
          float cel = smoothstep(0.32, 0.68, ndl);
          vec3 col = mix(uShadowColor, uLitColor, cel);

          // Soft atmospheric mist along mountain bases & snow/pastel ridges at peaks
          float snowMask = smoothstep(uSnowStart, uSnowStart + 0.22, vHeight) * smoothstep(0.35, 0.72, n.y);
          col = mix(col, uSnowColor, snowMask * 0.78);

          // Warm sunlit rim along ridges facing the sunset/sunrise sun!
          vec3 viewDir = normalize(cameraPosition - vWorldPos);
          float rim = pow(1.0 - max(dot(n, viewDir), 0.0), 2.5) * max(dot(viewDir, -s), 0.0);
          col += uGlowColor * rim * 0.35;

          // Base mist fade where mountain meets ocean
          float baseMist = 1.0 - smoothstep(0.0, 0.28, vHeight);
          col = mix(col, uHorizonColor, baseMist * 0.55);

          // Atmospheric perspective depth haze into horizon sky!
          float dist = length(cameraPosition - vWorldPos);
          float haze = smoothstep(uHazeRange.x, uHazeRange.y, dist);
          col = mix(col, uHorizonColor, clamp(haze + uTintMix, 0.0, 0.86));

          gl_FragColor = vec4(col, 1.0);
        }
      `,
    });

  // Mid-range organic Ghibli rolling mountain horizon (r = 92..132)
  const midMtnMat = makeMountainMat(78, 175, 0.76, 0.12);
  const midMtnMesh = new THREE.Mesh(createSculptedMountainRing(90, 134, 24, 2.4, 152, 12), midMtnMat);
  scene.add(midMtnMesh);

  // Far majestic misty alpine silhouette range (r = 138..185)
  const farMtnMat = makeMountainMat(95, 205, 0.62, 0.34);
  const farMtnMesh = new THREE.Mesh(createSculptedMountainRing(136, 188, 42, 7.9, 160, 12), farMtnMat);
  scene.add(farMtnMesh);

  // =========================================================================
  // 4. COZY DISTANT ARCHIPELAGO ISLETS, LIGHTHOUSE & SAILBOAT
  // =========================================================================
  const islets = [
    createDistantIslet(-48, 34, 10.5, 4.4, true),  // South-West Hero Lighthouse Islet (visible from Dock!)
    createDistantIslet(52, 26, 9.2, 3.8, false),   // South-East Cozy Pine Islet
    createDistantIslet(-42, -46, 11.0, 4.8, false), // North-West Misty Islet
    createDistantIslet(48, -44, 10.0, 4.2, false),  // North-East Islet
  ];
  islets.forEach((isl) => scene.add(isl.group));

  const sailboat = createSailboat();
  scene.add(sailboat);

  // =========================================================================
  // 5. FLUFFY PAINTERLY 3D CUMULUS CLOUD RING (NOT BLOCKY CUBES!)
  // =========================================================================
  const cloudMat = new THREE.MeshStandardMaterial({
    color: '#ffffff',
    emissive: '#fff4eb',
    emissiveIntensity: 0.24,
    roughness: 0.92,
  });
  const clouds = [];
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2 + 0.15;
    const rad = 58 + (i % 3) * 24;
    const sc = 1.65 + (i % 3) * 0.55;
    const c = createFluffyCloud(cloudMat, sc);
    c.position.set(Math.cos(a) * rad, 24 + (i % 3) * 5.5, Math.sin(a) * rad);
    c.rotation.y = -a;
    scene.add(c);
    clouds.push({ group: c, angle: a, rad, speed: 0.012 + (i % 3) * 0.004 });
  }

  // =========================================================================
  // 6. LIVING SKY: SOARING SEABIRDS + NIGHT SHOOTING STAR!
  // =========================================================================
  const birds = [];
  const birdMat = new THREE.MeshBasicMaterial({ color: '#3e4459', side: THREE.DoubleSide });
  for (let i = 0; i < 7; i++) {
    const bg = new THREE.Group();
    const wingL = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 0.22), birdMat);
    wingL.position.x = -0.27;
    const wingR = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 0.22), birdMat);
    wingR.position.x = 0.27;
    bg.add(wingL, wingR);
    scene.add(bg);
    birds.push({
      group: bg,
      wingL,
      wingR,
      angle: (i / 7) * Math.PI * 2,
      rad: 26 + (i % 3) * 7,
      height: 11 + (i % 4) * 2.2,
      speed: 0.14 + (i % 3) * 0.03,
      phase: i * 1.1,
    });
  }

  // Dreamy Night Shooting Star streak!
  const shootingStar = new THREE.Mesh(
    new THREE.ConeGeometry(0.18, 9.5, 6),
    new THREE.MeshBasicMaterial({
      color: '#fff6d1',
      transparent: true,
      opacity: 0.0,
      fog: false,
    })
  );
  shootingStar.rotation.z = Math.PI * 0.65;
  scene.add(shootingStar);
  let shootCooldown = 4.0;
  let shootProgress = -1;
  let shootOrigin = new THREE.Vector3();

  // =========================================================================
  // 7. 24-HOUR CONTINUOUS TIME ENGINE (Auto-Flows or Manual/Locked!)
  // =========================================================================
  // Starts at warm Golden Morning (06:40) so sunrise warmth is immediately felt and flows naturally into Day -> Sunset -> Night!
  let currentHour = 6.65;
  let autoCycle = true;
  // 1 full 24h cycle in ~2.6 minutes (0.155 hours/sec) -> player experiences Sunrise -> Day -> Sunset -> Night across a 3-min story!
  const HOURS_PER_SECOND = 0.145;
  let envTime = 0;
  let currentNightFactor = 0;

  function applyHour(hour, renderer, hooks = {}) {
    currentHour = ((hour % 24) + 24) % 24;
    const st = sampleTimeState(currentHour);
    currentNightFactor = st.nightFactor;

    // Sun orbital arc: rises East-South-East (~06:00), peaks high South (~12:30), sets South-West (~18:00) right behind Lighthouse & Mountains!
    const dayPhase = ((currentHour - 6.0) / 12.0) * Math.PI; // 0 at 06:00, PI/2 at 12:00, PI at 18:00
    const sunElev = Math.sin(dayPhase);
    const sunAz = -0.85 + (dayPhase / Math.PI) * 1.75; // Sweeps cleanly across Southern scenic mountain horizon!
    const sunDir = new THREE.Vector3(
      -Math.sin(sunAz) * Math.cos(Math.max(-0.2, sunElev * 0.85)),
      Math.max(-0.25, sunElev * 0.78),
      Math.cos(sunAz) * Math.cos(Math.max(-0.2, sunElev * 0.85))
    ).normalize();

    // Moon rises prominently in South-West sky at night (perfectly framed in Dock & Island photos!)
    const moonDir = new THREE.Vector3(-0.38, 0.36 + 0.14 * Math.sin(currentHour * 0.4), 0.84).normalize();

    const sunVis = THREE.MathUtils.clamp((sunElev + 0.12) / 0.25, 0, 1);
    const moonVis = THREE.MathUtils.clamp(st.starStrength * 1.15, 0, 1);

    // Update Sky Dome Uniforms
    skyUniforms.uTopColor.value.copy(st.top);
    skyUniforms.uMidColor.value.copy(st.mid);
    skyUniforms.uHorizonColor.value.copy(st.horizon);
    skyUniforms.uGlowBandColor.value.copy(st.glowBand);
    skyUniforms.uCloudLight.value.copy(st.cloudLight);
    skyUniforms.uCloudShadow.value.copy(st.cloudShadow);
    skyUniforms.uSunDir.value.copy(sunDir);
    skyUniforms.uMoonDir.value.copy(moonDir);
    skyUniforms.uSunVis.value = sunVis;
    skyUniforms.uMoonVis.value = moonVis;
    skyUniforms.uStarStrength.value = st.starStrength;

    // Update Ocean Water Uniforms (glitter follows Sun during day/sunset, Moon during night!)
    waterUniforms.uShallowColor.value.copy(st.waterShallow);
    waterUniforms.uDeepColor.value.copy(st.waterDeep);
    waterUniforms.uHorizonColor.value.copy(st.horizon);
    waterUniforms.uSpecColor.value.copy(st.waterSpecular);
    waterUniforms.uLightDir.value.copy(sunVis > 0.2 ? sunDir : moonDir);
    waterUniforms.uLightStrength.value = sunVis > 0.2 ? 0.95 : 0.75 * moonVis;

    // Update Layered Mountains Atmospheric Colors
    midMtnMat.uniforms.uLitColor.value.copy(st.mtnLit);
    midMtnMat.uniforms.uShadowColor.value.copy(st.mtnShadow);
    midMtnMat.uniforms.uSnowColor.value.copy(st.mtnSnow);
    farMtnMat.uniforms.uLitColor.value.copy(st.mtnLit);
    farMtnMat.uniforms.uShadowColor.value.copy(st.mtnShadow);
    farMtnMat.uniforms.uSnowColor.value.copy(st.mtnSnow);

    // Update Volumetric Clouds
    cloudMat.color.copy(st.cloudLight);
    cloudMat.emissive.copy(st.cloudShadow);
    cloudMat.emissiveIntensity = 0.22;

    // Update Fog & Scene Lights
    scene.fog.color.copy(st.fog);
    scene.fog.density = st.fogDensity;

    const activeDir = sunVis > 0.15 ? sunDir : moonDir;
    if (lights.sun) {
      lights.sun.color.copy(st.sunColor);
      lights.sun.intensity = st.sunIntensity;
      lights.sun.position.set(activeDir.x * 38, Math.max(11, activeDir.y * 42), activeDir.z * 38);
    }
    if (lights.hemi) {
      lights.hemi.color.copy(st.hemiSky);
      lights.hemi.groundColor.copy(st.hemiGround);
      lights.hemi.intensity = st.hemiIntensity;
    }
    if (lights.rim) {
      lights.rim.color.copy(st.rimColor);
      lights.rim.intensity = st.rimIntensity;
    }

    // Update Lighthouse Beam & Warm Lamps/Windows
    islets.forEach((isl) => {
      if (isl.lighthouseBeacon) {
        isl.lighthouseBeacon.material.emissiveIntensity = 0.35 + st.nightFactor * 1.45;
      }
      if (isl.lighthouseBeam) {
        isl.lighthouseBeam.children.forEach((cone) => {
          cone.material.opacity = st.nightFactor * 0.24;
        });
      }
    });

    if (hooks.onLightingFactor) {
      hooks.onLightingFactor(st.nightFactor, st.starStrength);
    }

    if (renderer) {
      renderer.toneMappingExposure = st.exposure;
    }
  }

  return {
    getHour: () => currentHour,
    isAutoCycle: () => autoCycle,
    setAutoCycle(val) {
      autoCycle = !!val;
    },
    setHour(hour, renderer, hooks) {
      applyHour(hour, renderer, hooks);
    },
    setPreset(presetId, renderer, hooks) {
      const target = PRESET_HOURS[presetId] ?? PRESET_HOURS.day;
      applyHour(target, renderer, hooks);
    },
    update(dt, renderer, hooks, allowAutoAdvance = true) {
      envTime += dt;
      skyUniforms.uTime.value = envTime;
      waterUniforms.uTime.value = envTime;

      if (autoCycle && allowAutoAdvance) {
        applyHour(currentHour + HOURS_PER_SECOND * dt, renderer, hooks);
      }

      // Gently drift puffy 3D clouds around outer sky
      for (const c of clouds) {
        c.angle += c.speed * dt;
        c.group.position.x = Math.cos(c.angle) * c.rad;
        c.group.position.z = Math.sin(c.angle) * c.rad;
        c.group.rotation.y = -c.angle;
      }

      // Gently sail the distant wooden boat around the lagoon!
      const boatAng = envTime * 0.045 + 0.9;
      sailboat.position.set(
        Math.cos(boatAng) * 40,
        -0.9 + Math.sin(envTime * 2.1) * 0.08,
        Math.sin(boatAng) * 40
      );
      sailboat.rotation.y = -boatAng;
      sailboat.rotation.z = Math.sin(envTime * 1.8) * 0.06;

      // Rotate Lighthouse golden beacon smoothly!
      islets.forEach((isl) => {
        if (isl.lighthouseBeam) {
          isl.lighthouseBeam.rotation.y = envTime * 0.55;
        }
      });

      // Glide distant seabirds during daytime/sunrise/sunset (hide deep night)
      const showBirds = currentNightFactor < 0.78;
      for (const b of birds) {
        b.group.visible = showBirds;
        if (!showBirds) continue;
        b.angle += b.speed * dt;
        b.group.position.set(
          Math.cos(b.angle) * b.rad,
          b.height + Math.sin(envTime * 1.4 + b.phase) * 0.7,
          Math.sin(b.angle) * b.rad
        );
        b.group.rotation.y = -b.angle;
        const flap = Math.sin(envTime * 5.8 + b.phase) * 0.48;
        b.wingL.rotation.z = flap;
        b.wingR.rotation.z = -flap;
      }

      // Occasional dreamy shooting star at night!
      if (skyUniforms.uStarStrength.value > 0.65) {
        if (shootProgress < 0) {
          shootCooldown -= dt;
          if (shootCooldown <= 0) {
            shootProgress = 0;
            shootCooldown = 6 + Math.random() * 7;
            const ang = (Math.random() - 0.5) * 1.8;
            shootOrigin.set(Math.sin(ang) * 120, 68 + Math.random() * 25, Math.cos(ang) * 120);
          }
        } else {
          shootProgress += dt * 1.35;
          if (shootProgress >= 1) {
            shootProgress = -1;
            shootingStar.material.opacity = 0;
          } else {
            shootingStar.position.set(
              shootOrigin.x + shootProgress * 36,
              shootOrigin.y - shootProgress * 22,
              shootOrigin.z - shootProgress * 12
            );
            shootingStar.material.opacity = Math.sin(shootProgress * Math.PI) * 0.9;
          }
        }
      } else {
        shootingStar.material.opacity = 0;
      }
    },
  };
}
