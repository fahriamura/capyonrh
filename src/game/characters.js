import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import {
  createRevvaFaceTexture,
  createOwnerFaceTexture,
  createOwnerShirtTexture,
} from './textures.js';

const gltfLoader = new GLTFLoader();

function mat(color, roughness = 0.82, extra = {}) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness,
    metalness: extra.metalness ?? 0.04,
    ...extra,
  });
}

function enableShadows(obj) {
  obj.traverse((child) => {
    if (child.isMesh) {
      child.castShadow = true;
      child.receiveShadow = true;
    }
  });
}

function buildWaterBucket() {
  const heldBucket = new THREE.Group();
  const bucketMat = mat('#8994b0', 0.5, { metalness: 0.25 });
  const bucketBody = new THREE.Mesh(
    new THREE.CylinderGeometry(0.16, 0.12, 0.25, 14),
    bucketMat
  );
  const bucketWater = new THREE.Mesh(
    new THREE.CylinderGeometry(0.14, 0.14, 0.04, 14),
    mat('#66cfff', 0.2, { emissive: '#2299dd', emissiveIntensity: 0.35 })
  );
  bucketWater.position.y = 0.085;
  const bucketRim = new THREE.Mesh(
    new THREE.TorusGeometry(0.16, 0.018, 8, 16),
    mat('#6e7894', 0.45)
  );
  bucketRim.rotation.x = Math.PI / 2;
  bucketRim.position.y = 0.125;
  heldBucket.add(bucketBody, bucketWater, bucketRim);
  enableShadows(heldBucket);
  return heldBucket;
}

/**
 * =========================================================================
 *  PLAYER CHARACTER (RERE / REVVA V2) — Blender 5.3 Sculpted Organic Rig!
 *  Supports 13 skeletal actions (Idle, Walk, Run, Jump, Interact,
 *  Pose_Peace, Pose_Cute, Pose_Rock, Pose_Wave, Pose_Sit, Pose_Think,
 *  Pose_Yay, Pose_Love), simple mitten hands that swap to dedicated
 *  Peace / Rock gesture hand meshes per pose, and facial expressions
 *  (default "normal" = open eyes + small smile, "happy" = closed ^^ eyes).
 * =========================================================================
 */
export function createRevvaCharacter() {
  const root = new THREE.Group();
  const modelHolder = new THREE.Group();
  modelHolder.position.y = 0.02; // Keeps chunky white platform sneaker soles cleanly atop grass & dock planks
  root.add(modelHolder);

  let mixer = null;
  const actions = {};
  let currentActionName = null;
  // Hand meshes: simple mittens by default, gesture hands only in their poses
  const hands = { mittenR: [], mittenL: [], peaceR: [], rockR: [], rockL: [] };
  let handRBone = null;
  const heldBucket = buildWaterBucket();
  heldBucket.visible = false;

  // Pose & expression state (default = "Normal" from the expression sheet: open eyes + small smile)
  let activePose = null;
  let manualExpression = null; // null = auto; or 'normal' | 'happy' | 'wink' | 'pout' | 'surprised'
  let currentExpression = 'normal';
  let tempHappyTimer = 0;
  let interactTimer = 0;
  let carryingWater = false;
  let handSwapTimer = 0;
  let pendingHandPose = null;

  // Face parts shown for each expression (same table as EXPRESSIONS in blender/hero_stage3_rig_anim.py)
  const EXPRESSIONS = {
    normal: ['EyesOpen3D', 'Brows3D', 'MouthSmile3D'],
    happy: ['EyesClosed3D', 'Brows3D', 'MouthSmile3D'],
    wink: ['EyesWink3D', 'Brows3D', 'MouthSmile3D'],
    surprised: ['EyesSurprised3D', 'BrowsSurprised3D', 'MouthO3D'],
    pout: ['EyesPout3D', 'BrowsPout3D', 'MouthPout3D'],
  };
  const FACE_PART_KEYS = [...new Set(Object.values(EXPRESSIONS).flat())];
  const faceParts = Object.fromEntries(FACE_PART_KEYS.map((k) => [k, []]));

  const applyExpression = (exprName) => {
    currentExpression = EXPRESSIONS[exprName] ? exprName : 'normal';
    const show = new Set(EXPRESSIONS[currentExpression]);
    FACE_PART_KEYS.forEach((k) => faceParts[k].forEach((m) => (m.visible = show.has(k))));
  };

  // Which gesture hand each pose shows (everything else keeps the simple mitten hands)
  const POSE_HANDS = {
    Pose_Peace: { R: 'peace' },
    Pose_Rock: { R: 'rock', L: 'rock' },
  };
  const applyHands = (poseName) => {
    const cfg = (poseName && POSE_HANDS[poseName]) || {};
    const show = (list, vis) => list.forEach((m) => (m.visible = vis));
    show(hands.mittenR, !cfg.R);
    show(hands.mittenL, !cfg.L);
    show(hands.peaceR, cfg.R === 'peace');
    show(hands.rockR, cfg.R === 'rock');
    show(hands.rockL, cfg.L === 'rock');
  };
  // Swap the hand meshes half-way through the animation cross-fade
  const scheduleHands = (poseName, delay = 0.12) => {
    pendingHandPose = poseName || null;
    handSwapTimer = delay;
  };

  const playClip = (name, fade = 0.22, loopOnce = false) => {
    if (!mixer || !actions[name] || currentActionName === name) return;
    const next = actions[name];
    const prev = currentActionName ? actions[currentActionName] : null;

    next.reset();
    next.setLoop(loopOnce ? THREE.LoopOnce : THREE.LoopRepeat, loopOnce ? 1 : Infinity);
    next.clampWhenFinished = loopOnce;
    next.enabled = true;
    next.setEffectiveWeight(1);
    next.play();

    if (prev && prev !== next) {
      prev.crossFadeTo(next, fade, true);
    }
    currentActionName = name;
  };

  // Load Revva V8 GLB (28-bone rig: simple mitten hands + peace/rock gesture hand meshes, 3D face)
  gltfLoader.load(
    './assets/models/revva.glb?v=10',
    (gltf) => {
      const scene = gltf.scene;
      enableShadows(scene);

      scene.traverse((obj) => {
        const n = obj.name || '';
        // Match both single-primitive meshes AND multi-primitive glTF Groups!
        const faceKey = FACE_PART_KEYS.find((k) => n.includes(`SM_Revva_${k}`));
        if (faceKey) faceParts[faceKey].push(obj);
        else if (n.includes('SM_Revva_HandPeace_R')) hands.peaceR.push(obj);
        else if (n.includes('SM_Revva_HandRock_R')) hands.rockR.push(obj);
        else if (n.includes('SM_Revva_HandRock_L')) hands.rockL.push(obj);
        else if (n.includes('SM_Revva_Hand_R')) hands.mittenR.push(obj);
        else if (n.includes('SM_Revva_Hand_L')) hands.mittenL.push(obj);

        if (obj.isMesh) {
          const isArr = Array.isArray(obj.material);
          const mats = isArr ? obj.material : [obj.material];
          const updatedMats = mats.map((m) => {
            if (!m) return m;
            if (m.name === 'Revva_FaceSkin' || m.name === 'Revva_Skin') {
              m.roughness = 0.62;
              m.emissive = new THREE.Color('#3e241d');
              m.emissiveIntensity = 0.13;
              m.needsUpdate = true;
              return m;
            } else if (m.name === 'Revva_GlassesLens') {
              m.transparent = true;
              m.opacity = 0.05;
              m.depthWrite = false;
              m.roughness = 0.05;
              m.needsUpdate = true;
              return m;
            } else if (m.name === 'Revva_Hair') {
              // Collectible Glossy Dark Brown-Black Hair Shader (MeshPhysicalMaterial + Sheen + PBR Normal/Roughness + EmissiveMap!)
              return new THREE.MeshPhysicalMaterial({
                name: 'Revva_Hair',
                color: new THREE.Color(2.35, 2.25, 2.38),
                map: m.map || null,
                normalMap: m.normalMap || null,
                normalScale: new THREE.Vector2(1.15, 1.15),
                roughnessMap: m.roughnessMap || null,
                roughness: m.roughnessMap ? 0.78 : 0.38,
                metalness: 0.04,
                sheen: 0.86,
                sheenRoughness: 0.42,
                sheenColor: new THREE.Color('#968094'),
                emissiveMap: m.map || null,
                emissive: new THREE.Color('#b69ea8'),
                emissiveIntensity: 1.05,
              });
            }
            return m;
          });
          obj.material = isArr ? updatedMats : updatedMats[0];
        }
        if (obj.isBone && obj.name === 'HandR') {
          handRBone = obj;
        }
      });

      if (handRBone) {
        heldBucket.position.set(0, 0.22, 0.06);
        heldBucket.rotation.set(Math.PI, 0, 0);
        handRBone.add(heldBucket);
      } else {
        heldBucket.position.set(-0.42, 0.78, 0.14);
        modelHolder.add(heldBucket);
      }
      heldBucket.visible = carryingWater;

      modelHolder.add(scene);

      mixer = new THREE.AnimationMixer(scene);
      gltf.animations.forEach((clip) => {
        actions[clip.name] = mixer.clipAction(clip);
      });

      const initialClip = activePose || 'Idle';
      playClip(initialClip, 0.05);
      applyHands(activePose);
      applyExpression(manualExpression || (tempHappyTimer > 0 ? 'happy' : 'normal'));
    },
    undefined,
    (err) => {
      console.error('Failed to load revva.glb:', err);
    }
  );

  return {
    root,
    setCarryingWater(val) {
      carryingWater = val;
      heldBucket.visible = val;
    },
    setPose(poseName) {
      activePose = poseName || null;
      if (activePose) playClip(activePose, 0.24, false);
      scheduleHands(activePose);
      // Poses keep the default "Normal" face (open eyes + small smile) unless the user picked one
      if (!manualExpression) {
        tempHappyTimer = 0;
        applyExpression('normal');
      }
    },
    getPose: () => activePose,
    setExpression(exprName) {
      manualExpression = exprName || null;
      applyExpression(manualExpression || 'normal');
    },
    getExpression: () => currentExpression,
    triggerHappy(duration = 1.6) {
      tempHappyTimer = Math.max(tempHappyTimer, duration);
      if (!manualExpression) applyExpression('happy');
    },
    triggerInteract() {
      interactTimer = 0.78;
      this.triggerHappy(1.3);
      if (!activePose) {
        playClip('Interact', 0.14, true);
      }
    },
    update(dt, speedRatio, isGrounded) {
      if (mixer) {
        mixer.update(dt);
      }

      if (tempHappyTimer > 0) {
        tempHappyTimer -= dt;
        if (tempHappyTimer <= 0 && !manualExpression) {
          applyExpression('normal');
        }
      }

      if (handSwapTimer > 0) {
        handSwapTimer -= dt;
        if (handSwapTimer <= 0) applyHands(pendingHandPose);
      }

      if (interactTimer > 0) {
        interactTimer = Math.max(0, interactTimer - dt);
      }

      // If user moves while in a pose, automatically exit the pose smoothly!
      if (activePose && speedRatio > 0.14) {
        activePose = null;
        scheduleHands(null);
        if (!manualExpression && tempHappyTimer <= 0) applyExpression('normal');
      }

      if (!mixer) return;

      if (activePose) {
        playClip(activePose, 0.22, false);
      } else if (!isGrounded) {
        playClip('Jump', 0.14, false);
      } else if (interactTimer > 0) {
        playClip('Interact', 0.12, true);
      } else if (speedRatio > 0.65) {
        playClip('Run', 0.18, false);
      } else if (speedRatio > 0.08) {
        playClip('Walk', 0.18, false);
      } else {
        playClip('Idle', 0.22, false);
      }
    },
  };
}

/**
 * =========================================================================
 *  NPC GRANDPA OWNER — Matching Reference Sheet 3!
 * =========================================================================
 */
export function createOwnerCharacter() {
  const root = new THREE.Group();
  const body = new THREE.Group();
  root.add(body);

  const skinMat = mat('#f8d2b4', 0.8);
  const shirtMat = mat('#efe2cf', 0.85);
  const shirtFrontMat = new THREE.MeshStandardMaterial({
    map: createOwnerShirtTexture(),
    roughness: 0.85,
  });
  const pantsMat = mat('#715442', 0.88);
  const shoeMat = mat('#4e382b', 0.8);
  const capMat = mat('#6f5546', 0.85);
  const hairWhiteMat = mat('#e5e3e9', 0.82);
  const glassMat = mat('#2a2324', 0.35, { metalness: 0.4 });

  // Torso
  const torso = new THREE.Mesh(
    new RoundedBoxGeometry(0.84, 0.84, 0.46, 4, 0.08),
    [shirtMat, shirtMat, shirtMat, shirtMat, shirtFrontMat, shirtMat]
  );
  torso.position.y = 1.32;
  body.add(torso);

  // Belt
  const belt = new THREE.Mesh(new RoundedBoxGeometry(0.86, 0.11, 0.48, 3, 0.02), mat('#4b3629', 0.7));
  belt.position.y = 0.94;
  body.add(belt);
  const buckle = new THREE.Mesh(
    new RoundedBoxGeometry(0.14, 0.12, 0.04, 2, 0.01),
    mat('#d9b468', 0.35, { metalness: 0.6 })
  );
  buckle.position.set(0, 0.94, 0.24);
  body.add(buckle);

  // Legs
  const makeLeg = (side) => {
    const g = new THREE.Group();
    g.position.set(side * 0.21, 0.88, 0);
    const pant = new THREE.Mesh(new RoundedBoxGeometry(0.36, 0.72, 0.38, 4, 0.06), pantsMat);
    pant.position.y = -0.35;
    const shoe = new THREE.Mesh(new RoundedBoxGeometry(0.35, 0.16, 0.45, 4, 0.05), shoeMat);
    shoe.position.set(0, -0.78, 0.04);
    g.add(pant, shoe);
    body.add(g);
    return g;
  };
  makeLeg(-1);
  makeLeg(1);

  // Arms
  const makeArm = (side) => {
    const pivot = new THREE.Group();
    pivot.position.set(side * 0.58, 1.6, 0);
    const sleeve = new THREE.Mesh(new RoundedBoxGeometry(0.32, 0.44, 0.34, 4, 0.06), shirtMat);
    sleeve.position.y = -0.18;
    const hand = new THREE.Mesh(new RoundedBoxGeometry(0.27, 0.44, 0.27, 4, 0.06), skinMat);
    hand.position.y = -0.56;
    pivot.add(sleeve, hand);
    body.add(pivot);
    return pivot;
  };
  const leftArm = makeArm(-1);
  const rightArm = makeArm(1);

  // Head
  const headGroup = new THREE.Group();
  headGroup.position.y = 2.12;
  body.add(headGroup);

  const faceMat = new THREE.MeshStandardMaterial({ map: createOwnerFaceTexture(), roughness: 0.78 });
  const head = new THREE.Mesh(
    new RoundedBoxGeometry(0.74, 0.66, 0.66, 5, 0.14),
    [skinMat, skinMat, skinMat, skinMat, faceMat, skinMat]
  );
  headGroup.add(head);

  const leftTuft = new THREE.Mesh(new RoundedBoxGeometry(0.22, 0.36, 0.58, 4, 0.09), hairWhiteMat);
  leftTuft.position.set(-0.37, 0.02, -0.06);
  const rightTuft = leftTuft.clone();
  rightTuft.position.x = 0.37;
  const backHair = new THREE.Mesh(new RoundedBoxGeometry(0.78, 0.44, 0.26, 4, 0.1), hairWhiteMat);
  backHair.position.set(0, 0.02, -0.28);
  headGroup.add(leftTuft, rightTuft, backHair);

  const stacheL = new THREE.Mesh(new RoundedBoxGeometry(0.24, 0.11, 0.12, 4, 0.05), hairWhiteMat);
  stacheL.position.set(-0.11, -0.1, 0.35);
  stacheL.rotation.z = 0.22;
  const stacheR = stacheL.clone();
  stacheR.position.x = 0.11;
  stacheR.rotation.z = -0.22;
  headGroup.add(stacheL, stacheR);

  const rimL = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.015, 8, 20), glassMat);
  rimL.position.set(-0.14, 0.01, 0.345);
  const rimR = rimL.clone();
  rimR.position.x = 0.14;
  const gBridge = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.02, 0.02), glassMat);
  gBridge.position.set(0, 0.02, 0.345);
  headGroup.add(rimL, rimR, gBridge);

  const capCrown = new THREE.Mesh(new RoundedBoxGeometry(0.84, 0.25, 0.8, 5, 0.11), capMat);
  capCrown.position.set(0, 0.36, -0.02);
  const capBrim = new THREE.Mesh(new RoundedBoxGeometry(0.68, 0.06, 0.32, 4, 0.025), mat('#5d4537', 0.85));
  capBrim.position.set(0, 0.25, 0.34);
  capBrim.rotation.x = 0.12;
  const capBtn = new THREE.Mesh(new THREE.SphereGeometry(0.05, 8, 8), mat('#553d30', 0.8));
  capBtn.position.set(0, 0.49, -0.02);
  headGroup.add(capCrown, capBrim, capBtn);

  // Floating Golden Quest Indicator (`!` / `💌`)
  const markerGroup = new THREE.Group();
  markerGroup.position.set(0, 3.1, 0);
  const markerMat = mat('#ffd257', 0.25, { emissive: '#ffaa22', emissiveIntensity: 0.5 });
  const exTop = new THREE.Mesh(new RoundedBoxGeometry(0.16, 0.42, 0.16, 3, 0.05), markerMat);
  exTop.position.y = 0.18;
  const exDot = new THREE.Mesh(new THREE.SphereGeometry(0.1, 10, 10), markerMat);
  exDot.position.y = -0.18;
  markerGroup.add(exTop, exDot);
  root.add(markerGroup);

  enableShadows(root);

  let t = 0;
  return {
    root,
    setMarkerVisible(visible, isLetterReady = false) {
      markerGroup.visible = visible;
      markerMat.color.set(isLetterReady ? '#ff84aa' : '#ffd257');
      markerMat.emissive.set(isLetterReady ? '#ff4488' : '#ffaa22');
    },
    update(dt, playerNear = false) {
      t += dt;
      body.position.y = Math.sin(t * 2.1) * 0.025;
      headGroup.rotation.y = Math.sin(t * 1.1) * 0.08;

      if (playerNear) {
        rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, -2.3, dt * 8);
        rightArm.rotation.z = -0.35 + Math.sin(t * 8) * 0.28;
      } else {
        rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, 0, dt * 6);
        rightArm.rotation.z = THREE.MathUtils.lerp(rightArm.rotation.z, -0.1, dt * 6);
      }
      leftArm.rotation.z = 0.1 + Math.sin(t * 2.1) * 0.03;

      if (markerGroup.visible) {
        markerGroup.position.y = 3.15 + Math.sin(t * 4) * 0.14;
        markerGroup.rotation.y = t * 1.8;
      }
    },
  };
}

/**
 * =========================================================================
 *  CAPYBARA — Blender 5.3 Rigged GLB + 3 Growth Stages + Head-Bone Accessories!
 * =========================================================================
 */
export function createCapybara() {
  const root = new THREE.Group();
  const rigHolder = new THREE.Group();
  root.add(rigHolder);

  // Build Store Accessories (mounted directly onto Blender's Head bone when GLB loads!)
  const accessoryRoot = new THREE.Group();

  // 1. Yuzu Orange on head
  const yuzuHat = new THREE.Group();
  yuzuHat.position.set(0, 0.36, 0.06);
  const yuzuFruit = new THREE.Mesh(new THREE.SphereGeometry(0.18, 14, 14), mat('#ffaa2b', 0.52));
  yuzuFruit.scale.set(1.06, 0.86, 1.06);
  const yuzuLeaf = new THREE.Mesh(
    new RoundedBoxGeometry(0.14, 0.03, 0.08, 2, 0.01),
    mat('#5bb85d', 0.7)
  );
  yuzuLeaf.position.set(0.09, 0.15, 0);
  yuzuLeaf.rotation.z = 0.35;
  yuzuHat.add(yuzuFruit, yuzuLeaf);
  yuzuHat.visible = false;
  accessoryRoot.add(yuzuHat);

  // 2. Pastel Flower Crown
  const flowerCrown = new THREE.Group();
  flowerCrown.position.set(0, 0.28, 0.06);
  const vine = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.028, 8, 20), mat('#6eb863', 0.8));
  vine.rotation.x = Math.PI / 2;
  flowerCrown.add(vine);
  const crownColors = ['#ff9ec4', '#ffe382', '#c8b4ff', '#ffffff', '#ffadc8', '#ffe382'];
  for (let i = 0; i < 6; i++) {
    const ang = (i / 6) * Math.PI * 2;
    const fl = new THREE.Mesh(new THREE.SphereGeometry(0.068, 8, 8), mat(crownColors[i], 0.65));
    fl.position.set(Math.cos(ang) * 0.28, 0.04, Math.sin(ang) * 0.28);
    fl.scale.set(1, 0.7, 1);
    flowerCrown.add(fl);
  }
  flowerCrown.visible = false;
  accessoryRoot.add(flowerCrown);

  // 3. Secret Golden Star Halo (3/3 stars!)
  const starHalo = new THREE.Group();
  starHalo.position.set(0, 0.62, 0.04);
  const haloRing = new THREE.Mesh(
    new THREE.TorusGeometry(0.32, 0.025, 8, 24),
    mat('#ffe066', 0.2, { emissive: '#ffbb22', emissiveIntensity: 0.75 })
  );
  haloRing.rotation.x = Math.PI / 2;
  starHalo.add(haloRing);
  starHalo.visible = false;
  accessoryRoot.add(starHalo);
  enableShadows(accessoryRoot);

  let mixer = null;
  const actions = {};
  let currentActionName = null;
  const accessoriesState = { yuzu_hat: false, flower_crown: false, star_halo: false };

  const playClip = (name, fade = 0.2) => {
    if (!mixer || !actions[name] || currentActionName === name) return;
    const next = actions[name];
    const prev = currentActionName ? actions[currentActionName] : null;
    next.reset();
    next.enabled = true;
    next.setEffectiveWeight(1);
    next.play();
    if (prev && prev !== next) {
      prev.crossFadeTo(next, fade, true);
    }
    currentActionName = name;
  };

  gltfLoader.load(
    './assets/models/capybara.glb',
    (gltf) => {
      const scene = gltf.scene;
      enableShadows(scene);
      let headBone = null;
      scene.traverse((o) => {
        if (o.isBone && o.name === 'Head') {
          headBone = o;
        }
      });

      rigHolder.add(scene);
      if (headBone) {
        // Attach accessories directly onto Capybara's Blender Head bone!
        // Note: Head bone tail points forward (+Z) and slightly upward in glTF space; place neatly atop head crown
        accessoryRoot.position.set(0, 0.22, -0.32);
        accessoryRoot.rotation.set(-Math.PI * 0.38, 0, 0);
        headBone.add(accessoryRoot);
      } else {
        accessoryRoot.position.set(0, 0.88, 0.52);
        rigHolder.add(accessoryRoot);
      }

      mixer = new THREE.AnimationMixer(scene);
      gltf.animations.forEach((clip) => {
        actions[clip.name] = mixer.clipAction(clip);
      });
      playClip('Idle', 0.05);
    },
    undefined,
    (err) => {
      console.error('Failed to load capybara.glb:', err);
    }
  );

  // Growth stage scales (Baby -> Growing -> Adult)
  const STAGE_SCALES = [0.62, 0.96, 1.38];
  let currentStage = 0;
  let currentScale = STAGE_SCALES[0];
  let targetScale = STAGE_SCALES[0];
  let scaleVel = 0;
  let happyTimer = 0;
  let photoSitMode = false;
  let t = 0;

  root.scale.setScalar(currentScale);

  return {
    root,
    getStage: () => currentStage,
    setStage(stageIdx) {
      currentStage = stageIdx;
      targetScale = STAGE_SCALES[stageIdx] ?? 1.38;
      scaleVel = 4.2;
      happyTimer = 1.6;
    },
    setAccessory(id, enabled = true) {
      accessoriesState[id] = enabled;
      if (id === 'yuzu_hat') yuzuHat.visible = enabled;
      if (id === 'flower_crown') flowerCrown.visible = enabled;
      if (id === 'star_halo') starHalo.visible = enabled;
    },
    toggleAccessory(id) {
      this.setAccessory(id, !accessoriesState[id]);
      return accessoriesState[id];
    },
    setPhotoSit(sitting) {
      photoSitMode = sitting;
    },
    triggerBounce(duration = 0.95) {
      happyTimer = Math.max(happyTimer, duration);
    },
    triggerWiggle(duration = 1.0) {
      happyTimer = Math.max(happyTimer, duration);
    },
    update(dt, walking = false) {
      t += dt;
      if (mixer) mixer.update(dt);

      // Elastic spring growth animation!
      const diff = targetScale - currentScale;
      scaleVel += diff * 34 * dt;
      scaleVel *= Math.exp(-6.5 * dt);
      currentScale = Math.max(0.45, currentScale + scaleVel * dt);
      root.scale.setScalar(currentScale);

      if (happyTimer > 0) {
        happyTimer = Math.max(0, happyTimer - dt);
        playClip('Happy', 0.14);
      } else if (walking) {
        playClip('Walk', 0.18);
      } else if (photoSitMode) {
        playClip('Sit', 0.22);
      } else {
        playClip('Idle', 0.22);
      }

      if (starHalo.visible) {
        starHalo.rotation.y = t * 1.8;
      }
    },
  };
}
