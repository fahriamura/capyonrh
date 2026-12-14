import * as THREE from 'three';
import { GAME_CONFIG, STORE_ITEMS } from '../config/letterConfig.js';
import { createRevvaCharacter, createOwnerCharacter, createCapybara } from './characters.js';
import { buildIslandWorld } from './world.js';
import { InputController } from './controls.js';

function makeEmojiSpriteTexture(symbol, bgGlow = null) {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  if (bgGlow) {
    const g = ctx.createRadialGradient(64, 64, 6, 64, 64, 58);
    g.addColorStop(0, bgGlow);
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 128, 128);
  }
  ctx.font = '76px "Segoe UI Emoji", "Apple Color Emoji", sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(symbol, 64, 68);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export class GameEngine {
  constructor(canvas, ui, sound) {
    this.canvas = canvas;
    this.ui = ui;
    this.sound = sound;

    // --- Game State ---
    this.started = false;
    this.pausedForModal = false;
    this.photoMode = false;
    this.photoCamDist = 5.4;
    // Gameplay camera distance (pinch / wheel / ＋－ zoom)
    this.camDist = 9.0;
    this.camDistMin = 3.6;
    this.camDistMax = 16.0;
    this.questStage = 'INTRO_OWNER';

    this.coins = 0;
    this.starsCollected = 0;
    this.playerName = GAME_CONFIG.defaultPlayerName; // replaced by the name typed on the title screen
    this.capybaraName = GAME_CONFIG.defaultCapybaraName;
    this.capybaraNamed = false;
    this.capybaraStage = 0; // 0: Bayi, 1: Remaja, 2: Dewasa

    this.foodBag = [];
    this.ownedDecor = new Set();
    this.carryingWater = false;
    this.letterUnlocked = false;
    this.seatedSpot = null;

    this.care = {
      food: 0,
      foodGoal: 1,
      water: 0,
      waterGoal: 1,
      love: 0,
      loveGoal: 1,
    };

    this.lastPetCoinTime = 0;
    this.activeContextActions = [];
    this.clock = new THREE.Clock();

    // --- Player Physics ---
    this.playerPos = new THREE.Vector3(0, 0, 19.5);
    this.playerVelY = 0;
    this.playerFacing = Math.PI; // looking North toward island (-Z)
    this.isGrounded = true;
    this.playerRadius = 0.52;

    // --- Capybara AI ---
    this.capyPos = new THREE.Vector3(11.8, 0, 5.4);
    this.capyFacing = -Math.PI * 0.6;
    this.capyFollowActive = false;

    // --- 3D Particles ---
    this.particles = [];
    this.ambientSparkles = [];

    this._initScene();
    this._initCharacters();
    this._initParticles();
    this._initControls();
    this._initResize();

    this._syncUI();
    this._animate();
  }

  _initScene() {
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color('#bce2ff');
    this.scene.fog = new THREE.FogExp2('#cde8ff', 0.0058);

    this.camera = new THREE.PerspectiveCamera(
      52,
      window.innerWidth / Math.max(1, window.innerHeight),
      0.1,
      260
    );
    this.camera.position.set(0, 10, 30);

    this.renderer = new THREE.WebGLRenderer({
      canvas: this.canvas,
      antialias: true,
      alpha: false,
      preserveDrawingBuffer: true,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.08;

    // Cozy Dynamic Lighting Rig (controlled by 4 Time-of-Day presets!)
    this.hemiLight = new THREE.HemisphereLight('#e3f2ff', '#8ac96c', 1.15);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight('#fff5df', 1.48);
    this.sunLight.position.set(18, 28, 16);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(1024, 1024);
    this.sunLight.shadow.camera.near = 2;
    this.sunLight.shadow.camera.far = 85;
    const d = 28;
    this.sunLight.shadow.camera.left = -d;
    this.sunLight.shadow.camera.right = d;
    this.sunLight.shadow.camera.top = d;
    this.sunLight.shadow.camera.bottom = -d;
    this.sunLight.shadow.bias = -0.0008;
    this.scene.add(this.sunLight);

    this.rimLight = new THREE.DirectionalLight('#e8d6ff', 0.35);
    this.rimLight.position.set(-16, 12, -14);
    this.scene.add(this.rimLight);

    // Soft Portrait Beauty Fill Light (gently illuminates Rere's sculpted front curls & eyes even when backlit!)
    this.portraitFillLight = new THREE.PointLight('#fff6f0', 1.4, 12, 1.4);
    this.scene.add(this.portraitFillLight);

    this.world = buildIslandWorld(this.scene, {
      sun: this.sunLight,
      hemi: this.hemiLight,
      rim: this.rimLight,
    });
    this.playerPos.copy(this.world.anchors.spawn);
  }

  _initCharacters() {
    this.player = createRevvaCharacter();
    this.player.root.position.copy(this.playerPos);
    this.player.root.rotation.y = this.playerFacing;
    this.scene.add(this.player.root);

    this.owner = createOwnerCharacter();
    this.owner.root.position.copy(this.world.anchors.owner);
    this.owner.root.rotation.y = 0.95;
    this.owner.setMarkerVisible(true, false);
    this.scene.add(this.owner.root);

    this.capybara = createCapybara();
    this.capybara.root.position.copy(this.capyPos);
    this.capybara.root.rotation.y = this.capyFacing;
    this.scene.add(this.capybara.root);
  }

  _initParticles() {
    this.particleTextures = {
      heart: makeEmojiSpriteTexture('💖', 'rgba(255,160,196,0.45)'),
      star: makeEmojiSpriteTexture('⭐', 'rgba(255,226,110,0.5)'),
      water: makeEmojiSpriteTexture('💧', 'rgba(100,210,255,0.45)'),
      sparkle: makeEmojiSpriteTexture('✨', 'rgba(255,240,170,0.45)'),
      food: makeEmojiSpriteTexture('🍓', 'rgba(255,180,150,0.4)'),
      coin: makeEmojiSpriteTexture('🪙', 'rgba(255,225,110,0.45)'),
    };

    // Ambient sunlit pollen / golden night fireflies!
    const dustGeo = new THREE.SphereGeometry(0.07, 6, 6);
    this.fireflyMat = new THREE.MeshBasicMaterial({
      color: '#fff8d4',
      transparent: true,
      opacity: 0.65,
    });
    for (let i = 0; i < 34; i++) {
      const m = new THREE.Mesh(dustGeo, this.fireflyMat);
      const a = Math.random() * Math.PI * 2;
      const r = 3 + Math.random() * 18;
      m.position.set(Math.cos(a) * r, 0.9 + Math.random() * 3.6, Math.sin(a) * r);
      this.scene.add(m);
      this.ambientSparkles.push({
        mesh: m,
        baseX: m.position.x,
        baseY: m.position.y,
        baseZ: m.position.z,
        phase: Math.random() * Math.PI * 2,
        speed: 0.7 + Math.random() * 0.85,
      });
    }
  }

  _initControls() {
    this.controls = new InputController(
      this.canvas,
      document.getElementById('joystick-zone'),
      document.getElementById('joystick-knob'),
      document.getElementById('btn-jump'),
      {
        onPrimaryAction: () => {
          if (this.activeContextActions.length > 0 && !this.pausedForModal && !this.photoMode) {
            this.activeContextActions[0].onClick();
          }
        },
        onZoom: (factor) => this.zoomCamera(factor),
      },
      {
        zoomIn: document.getElementById('btn-zoom-in'),
        zoomOut: document.getElementById('btn-zoom-out'),
      }
    );
  }

  /** factor < 1 = closer (zoom in), > 1 = farther (zoom out). Works in gameplay and Photo Mode. */
  zoomCamera(factor) {
    if (this.photoMode) {
      this.setPhotoZoom(this.photoCamDist * factor);
      this.ui.syncPhotoZoom(this.photoCamDist);
    } else {
      this.camDist = Math.max(this.camDistMin, Math.min(this.camDistMax, this.camDist * factor));
    }
  }

  _initResize() {
    const onResize = () => {
      const w = window.innerWidth;
      const h = Math.max(1, window.innerHeight);
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(w, h);
    };
    window.addEventListener('resize', onResize);
    window.addEventListener('orientationchange', () => setTimeout(onResize, 120));
  }

  setPlayerName(name) {
    const clean = String(name || '').trim();
    this.playerName = clean || GAME_CONFIG.defaultPlayerName;
  }

  startGame() {
    this.started = true;
    this.sound.unlock();
    this.controls.setEnabled(true);
    this._syncUI();
    this.ui.showToast('✨ Selamat datang! Temui Kakek Owner dulu ya — atau coba Mode Foto & ganti langit 🌅');
  }

  setModalPaused(paused) {
    this.pausedForModal = paused;
    this.controls.setEnabled(this.started && !paused);
  }

  // =========================================================================
  // 24-HOUR CONTINUOUS DAY-NIGHT CYCLE, USER POSES & PHOTO STUDIO MODE!
  // =========================================================================
  _syncFirefliesAndClock() {
    const hour = this.world.getHour();
    const phase = this.world.getPhase();
    if (this.fireflyMat) {
      if (phase.id === 'night') {
        this.fireflyMat.color.set('#ffe985');
        this.fireflyMat.opacity = 0.95;
      } else if (phase.id === 'sunset') {
        this.fireflyMat.color.set('#ffcf85');
        this.fireflyMat.opacity = 0.8;
      } else if (phase.id === 'sunrise') {
        this.fireflyMat.color.set('#ffe6c7');
        this.fireflyMat.opacity = 0.65;
      } else {
        this.fireflyMat.color.set('#fff9e0');
        this.fireflyMat.opacity = 0.45;
      }
    }
    this.ui.updateClockUI({
      hour,
      clockText: this.world.getClockText(),
      phase,
      autoCycle: this.world.isAutoCycle(),
    });
  }

  setTimeOfDay(mode, pauseAuto = true) {
    this.sound.playClick();
    if (pauseAuto) this.world.setAutoCycle(false);
    this.world.setTimeOfDay(mode, this.renderer);
    this._syncFirefliesAndClock();
  }

  setExactHour(hour, pauseAuto = true) {
    if (pauseAuto) this.world.setAutoCycle(false);
    this.world.setHour(hour, this.renderer);
    this._syncFirefliesAndClock();
  }

  toggleAutoTimeCycle() {
    this.sound.playClick();
    const next = !this.world.isAutoCycle();
    this.world.setAutoCycle(next);
    this._syncFirefliesAndClock();
    return next;
  }

  getTimeOfDay() {
    return this.world.getTimeOfDay();
  }

  getHour() {
    return this.world.getHour();
  }

  setUserPose(poseName) {
    this.sound.playClick();
    if (poseName !== 'Pose_Sit') {
      this.seatedSpot = null;
      this.playerPos.y = 0;
    }
    this.player.setPose(poseName);
    if (poseName === 'Pose_Love' || poseName === 'Pose_Cute') {
      this.spawnParticles('heart', this.playerPos, 9, 1.0, 2.2);
    } else if (poseName === 'Pose_Yay' || poseName === 'Pose_Peace' || poseName === 'Pose_Rock') {
      this.spawnParticles('sparkle', this.playerPos, 8, 0.9, 2.1);
    }
    this.ui.updatePoseButtons(poseName);
    this.ui.updateExpressionButtons(this.player.getExpression());
  }

  setUserExpression(exprName) {
    this.sound.playClick();
    this.player.setExpression(exprName);
    this.ui.updateExpressionButtons(exprName);
  }

  sitAtSpot(seat) {
    this.sound.playClick();
    this.seatedSpot = seat;
    this.playerPos.copy(seat.pos);
    this.playerFacing = seat.facing;
    this.player.setPose('Pose_Sit');
    this.ui.updatePoseButtons('Pose_Sit');
    this.ui.showToast('🪑 Nyaman banget! Putar kamera atau buka Mode Foto 📸 buat foto berlatar gunung!');
  }

  callCapybaraHere() {
    this.sound.playPet();
    // Place Capybara neatly to Revva's right side facing the same direction!
    const rightX = Math.cos(this.playerFacing);
    const rightZ = -Math.sin(this.playerFacing);
    const target = new THREE.Vector3(
      this.playerPos.x + rightX * 1.45,
      0,
      this.playerPos.z + rightZ * 1.45
    );
    this.world.resolvePosition(target, 0.52);
    this.capyPos.copy(target);
    this.capyFacing = this.playerFacing;
    this.capybara.triggerBounce(0.75);
    this.spawnParticles('heart', this.capyPos, 7, 0.8, 2.0);
    this.ui.showToast(`🐾 ${this.capybaraNamed ? this.capybaraName : 'Capybara'} datang berpose di sampingmu!`);
  }

  toggleCapybaraSit() {
    this.sound.playClick();
    this._capyPhotoSit = !this._capyPhotoSit;
    this.capybara.setPhotoSit(this._capyPhotoSit);
    return this._capyPhotoSit;
  }

  enterPhotoMode() {
    if (!this.started) return;
    this.sound.playClick();
    this._savedPrePhotoYaw = this.controls.yaw;
    this.photoMode = true;
    this.photoCamDist = 4.2;
    // Swing camera around to face Revva's front nicely so she immediately sees her cute face & pose!
    this.controls.yaw = this.playerFacing;
    this.controls.pitch = 0.12;
    this.controls.setEnabled(true);
    this.controls.setJoystickActive(false); // whole screen = camera orbit / pinch zoom in Photo Mode
    // Default into her iconic ✌️ Peace Sign pose if currently idle!
    if (!this.player.getPose()) {
      this.player.setPose('Pose_Peace');
      this.ui.updatePoseButtons('Pose_Peace');
    }
    this.ui.setPhotoModeUI(true);
  }

  exitPhotoMode() {
    this.sound.playClick();
    this.photoMode = false;
    this._capyPhotoSit = false;
    this.capybara.setPhotoSit(false);
    if (typeof this._savedPrePhotoYaw === 'number') {
      this.controls.yaw = this._savedPrePhotoYaw;
    }
    this.controls.pitch = 0.42;
    this.controls.setJoystickActive(true);
    this.ui.setPhotoModeUI(false);
  }

  setPhotoZoom(dist) {
    this.photoCamDist = Math.max(2.6, Math.min(11.5, dist));
  }

  // =========================================================================
  // 3D PARTICLE SPAWNERS
  // =========================================================================
  spawnParticles(type, origin, count = 7, spread = 0.85, upward = 2.1) {
    const tex = this.particleTextures[type] || this.particleTextures.sparkle;
    for (let i = 0; i < count; i++) {
      const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false });
      const sp = new THREE.Sprite(mat);
      sp.position.set(
        origin.x + (Math.random() - 0.5) * spread,
        origin.y + 0.6 + Math.random() * 0.6,
        origin.z + (Math.random() - 0.5) * spread
      );
      const scale = 0.42 + Math.random() * 0.34;
      sp.scale.set(scale, scale, 1);
      this.scene.add(sp);
      this.particles.push({
        sprite: sp,
        vx: (Math.random() - 0.5) * 1.4,
        vy: upward * (0.7 + Math.random() * 0.65),
        vz: (Math.random() - 0.5) * 1.4,
        life: 0,
        maxLife: 1.0 + Math.random() * 0.65,
        baseScale: scale,
      });
    }
  }

  spawnCelebration(origin) {
    this.spawnParticles('star', origin, 10, 1.5, 3.0);
    this.spawnParticles('heart', origin, 10, 1.6, 2.7);
    this.spawnParticles('sparkle', origin, 12, 1.8, 3.3);
  }

  // =========================================================================
  // GAMEPLAY ACTIONS (OWNER, STORE, NAMING, FEED, WATER, PET, STARS)
  // =========================================================================
  talkToOwner() {
    this.sound.playClick();
    this.player.triggerInteract();

    if (this.questStage === 'INTRO_OWNER') {
      this.setModalPaused(true);
      this.ui.showDialogue(
        [
          {
            speaker: 'Kakek Owner',
            portrait: './assets/portraits/owner_happy.png',
            isOwner: true,
            text: `Halo ${this.playerName} yang manis! Senang sekali kamu mampir ke Pulau Capybara hari ini.`,
          },
          {
            speaker: 'Kakek Owner',
            portrait: './assets/portraits/owner_excited.png',
            isOwner: true,
            text: 'Kakek baru saja kedatangan bayi Capybara mungil di Peternakan, tapi punggung Kakek lagi pegal nih. Mau bantu Kakek merawatnya sampai tumbuh dewasa?',
          },
          {
            speaker: this.playerName,
            portrait: './assets/portraits/revva_happy.png',
            isOwner: false,
            text: 'Wah, bayi Capybara?! Mau banget dong Kek! Pasti gemes banget!',
          },
          {
            speaker: 'Kakek Owner',
            portrait: './assets/portraits/owner_happy.png',
            isOwner: true,
            text: `Makasih banyak ya! Ini Kakek kasih ${GAME_CONFIG.startingCoinsFromOwner} Koin buat beli makanan Capybara (dan dekorasi lucu!) di Store. Nanti kalau dia sudah tumbuh dewasa, kembali ke sini ya — Kakek punya titipan surat spesial buat kamu!`,
          },
        ],
        () => {
          this.coins += GAME_CONFIG.startingCoinsFromOwner;
          this.sound.playCoin();
          this.spawnParticles('coin', this.playerPos, 9, 1.2, 2.5);
          this.questStage = 'VISIT_STORE';
          this.owner.setMarkerVisible(false);
          this.setModalPaused(false);
          this._syncUI();
          this.ui.showToast(`🪙 Dapat ${GAME_CONFIG.startingCoinsFromOwner} Koin! Yuk belanja ke Store 🛒`);
        }
      );
      return;
    }

    if (this.questStage === 'RETURN_OWNER') {
      this.setModalPaused(true);
      this.ui.showDialogue(
        [
          {
            speaker: 'Kakek Owner',
            portrait: './assets/portraits/owner_excited.png',
            isOwner: true,
            text: `Waaah!! Lihat ${this.capybaraName}, sekarang sudah tumbuh besar, sehat, dan bahagia banget mengikuti kamu!`,
          },
          {
            speaker: this.playerName,
            portrait: './assets/portraits/revva_happy.png',
            isOwner: false,
            text: `Hehe iya Kek, ${this.capybaraName} lucu banget pas dikasih makan, minum, dan dielus!`,
          },
          {
            speaker: 'Kakek Owner',
            portrait: './assets/portraits/owner_happy.png',
            isOwner: true,
            text: 'Kamu merawatnya dengan penuh kasih sayang. Sesuai janji Kakek... ini dia hadiah surat spesial yang dititipkan khusus untukmu. Buka pelan-pelan ya!',
          },
        ],
        () => {
          this.letterUnlocked = true;
          this.questStage = 'COMPLETE';
          this.owner.setMarkerVisible(false);
          this.spawnCelebration(this.playerPos);
          this._syncUI();
          this.ui.openLetterModal(this.capybaraName, this.starsCollected >= 3);
        }
      );
      return;
    }

    if (this.questStage === 'COMPLETE') {
      this.setModalPaused(true);
      this.ui.showDialogue(
        [
          {
            speaker: 'Kakek Owner',
            portrait: './assets/portraits/owner_happy.png',
            isOwner: true,
            text:
              this.starsCollected >= 3
                ? `Hebat banget ${this.playerName}! Semua 3 Bintang sudah ketemu dan ${this.capybaraName} super bahagia! Kamu juga bisa coba Mode Foto 📸 dengan latar gunung sunset atau malam ya.`
                : `Senang lihat kamu & ${this.capybaraName} jalan-jalan bareng! Psst... coba cari semua 3 Bintang emas di pulau ini ya (${this.starsCollected}/3), ada catatan rahasia di suratmu!`,
          },
        ],
        () => this.setModalPaused(false)
      );
      return;
    }

    this.setModalPaused(true);
    const tipText =
      this.questStage === 'VISIT_STORE'
        ? 'Yuk mampir ke Store di sebelah utara dulu untuk beli makanan Capybara! Kamu juga bisa beli dekorasi lucu loh.'
        : 'Bayi Capybara sudah menunggumu di Peternakan sebelah timur! Jangan lupa kasih makan, air, dan elus sampai dewasa ya.';
    this.ui.showDialogue(
      [
        {
          speaker: 'Kakek Owner',
          portrait: './assets/portraits/owner_happy.png',
          isOwner: true,
          text: tipText,
        },
      ],
      () => this.setModalPaused(false)
    );
  }

  openStore() {
    this.sound.playClick();
    this.setModalPaused(true);
    this.ui.openStoreModal(this.coins, this.foodBag, this.ownedDecor);
  }

  buyStoreItem(category, itemId) {
    const list = category === 'food' ? STORE_ITEMS.food : STORE_ITEMS.decor;
    const item = list.find((i) => i.id === itemId);
    if (!item) return { ok: false, reason: 'Item tidak ditemukan.' };

    if (category === 'decor' && this.ownedDecor.has(item.id)) {
      return { ok: false, reason: 'Dekorasi ini sudah kamu miliki!' };
    }

    if (this.coins < item.price) {
      return {
        ok: false,
        reason: 'Koin belum cukup! Coba kumpulkan Bintang ⭐ atau elus Capybara untuk bonus koin.',
      };
    }

    this.coins -= item.price;
    this.sound.playCoin();

    if (category === 'food') {
      this.foodBag.push({
        id: item.id,
        name: item.name,
        emoji: item.emoji,
        nutrition: item.nutrition,
      });
      if (this.questStage === 'VISIT_STORE') {
        this.questStage = 'MEET_CAPYBARA';
      }
      this.ui.showToast(`${item.emoji} Membeli ${item.name}!`);
    } else {
      this.ownedDecor.add(item.id);
      if (item.id === 'yuzu_hat' || item.id === 'flower_crown') {
        this.capybara.setAccessory(item.id, true);
        this.spawnCelebration(this.capyPos);
      } else {
        this.world.unlockDecoration(item.id);
        this.spawnCelebration(this.world.anchors.farmCenter);
      }
      this.ui.showToast(`✨ ${item.name} langsung terpasang di Peternakan!`);
    }

    this._syncUI();
    return { ok: true };
  }

  openNamingCapybara() {
    this.sound.playClick();
    this.setModalPaused(true);
    this.ui.openNamingModal((chosenName) => {
      this.capybaraName = chosenName || GAME_CONFIG.defaultCapybaraName;
      this.capybaraNamed = true;
      this.questStage = 'CARE_BABY';
      this.care = { food: 0, foodGoal: 1, water: 0, waterGoal: 1, love: 0, loveGoal: 1 };
      this.capybara.triggerBounce(1.1);
      this.sound.playPet();
      this.spawnParticles('heart', this.capyPos, 10, 1.0, 2.4);
      this.setModalPaused(false);
      this._syncUI();
      this.ui.showToast(`🐾 Halo ${this.capybaraName}! Ayo kasih makan, air, dan elus dia ♡`);
    });
  }

  scoopWater() {
    if (this.carryingWater) {
      this.ui.showToast('💧 Embermu sudah penuh air! Bawa ke Capybara ya!');
      return;
    }
    this.carryingWater = true;
    this.player.setCarryingWater(true);
    this.player.triggerInteract();
    this.sound.playWater();
    this.spawnParticles('water', this.world.anchors.waterTrough, 9, 0.9, 2.1);
    this._syncUI();
    this.ui.showToast(`💧 Ember air terisi! Berikan ke ${this.capybaraName} ya!`);
  }

  feedCapybara() {
    if (!this.capybaraNamed) {
      this.openNamingCapybara();
      return;
    }
    if (this.foodBag.length === 0) {
      this.sound.playClick();
      this.ui.showToast('🍓 Makanan habis! Yuk beli lagi di Store (utara) 🛒');
      return;
    }

    const snack = this.foodBag.shift();
    this.player.triggerInteract();
    this.capybara.triggerBounce(1.0);
    this.sound.playFeed();
    this.spawnParticles('food', this.capyPos, 6, 0.9, 2.0);
    this.spawnParticles('heart', this.capyPos, 6, 1.0, 2.4);

    if (this.questStage === 'CARE_BABY' || this.questStage === 'CARE_GROWING') {
      this.care.food = Math.min(this.care.foodGoal, this.care.food + snack.nutrition);
      this.ui.showToast(`${snack.emoji} Nyam nyam! ${this.capybaraName} suka banget ${snack.name}!`);
      this._checkGrowthProgress();
    } else {
      this.ui.showToast(`${snack.emoji} ${this.capybaraName} kenyang & senang banget!`);
    }
    this._syncUI();
  }

  giveWaterToCapybara() {
    if (!this.capybaraNamed) {
      this.openNamingCapybara();
      return;
    }
    if (!this.carryingWater) {
      this.ui.showToast('🪣 Ambil air dulu di Tempat Air (bak kayu biru di sudut kandang)!');
      return;
    }

    this.carryingWater = false;
    this.player.setCarryingWater(false);
    this.player.triggerInteract();
    this.capybara.triggerBounce(0.95);
    this.sound.playWater();
    this.spawnParticles('water', this.capyPos, 10, 1.0, 2.2);
    this.spawnParticles('heart', this.capyPos, 5, 0.8, 2.1);

    if (this.questStage === 'CARE_BABY' || this.questStage === 'CARE_GROWING') {
      this.care.water = Math.min(this.care.waterGoal, this.care.water + 1);
      this.ui.showToast(`💧 Segar banget! ${this.capybaraName} minum dengan lahap!`);
      this._checkGrowthProgress();
    } else {
      this.ui.showToast(`💧 ${this.capybaraName} merasa super segar!`);
    }
    this._syncUI();
  }

  petCapybara() {
    if (!this.capybaraNamed) {
      this.openNamingCapybara();
      return;
    }
    this.player.triggerInteract();
    this.capybara.triggerWiggle(1.0);
    this.sound.playPet();
    this.spawnParticles('heart', this.capyPos, 11, 1.15, 2.6);

    const now = performance.now();
    let bonusMsg = '';
    if (now - this.lastPetCoinTime > 2600) {
      this.lastPetCoinTime = now;
      this.coins += GAME_CONFIG.petBonusCoins;
      bonusMsg = ` (+${GAME_CONFIG.petBonusCoins} 🪙)`;
    }

    if (this.questStage === 'CARE_BABY' || this.questStage === 'CARE_GROWING') {
      this.care.love = Math.min(this.care.loveGoal, this.care.love + 1);
      this.ui.showToast(`💕 ${this.capybaraName} senang sekali dielus!${bonusMsg}`);
      this._checkGrowthProgress();
    } else {
      this.ui.showToast(`💕 ${this.capybaraName} merem keenakan dielus kamu!${bonusMsg}`);
    }
    this._syncUI();
  }

  _checkGrowthProgress() {
    const done =
      this.care.food >= this.care.foodGoal &&
      this.care.water >= this.care.waterGoal &&
      this.care.love >= this.care.loveGoal;
    if (!done) return;

    if (this.questStage === 'CARE_BABY') {
      this.capybaraStage = 1;
      this.capybara.setStage(1);
      this.questStage = 'CARE_GROWING';
      this.care = { food: 0, foodGoal: 2, water: 0, waterGoal: 2, love: 0, loveGoal: 1 };
      this.sound.playGrowthFanfare();
      this.spawnCelebration(this.capyPos);
      this.player.triggerHappy(2.4);
      this.ui.showGrowthBanner(
        `✨ ${this.capybaraName} Tumbuh Remaja! ✨`,
        'Rawat sedikit lagi (makan, air & elus) sampai dia tumbuh Dewasa!'
      );
    } else if (this.questStage === 'CARE_GROWING') {
      this.capybaraStage = 2;
      this.capybara.setStage(2);
      this.capyFollowActive = true;
      this.questStage = 'RETURN_OWNER';
      this.owner.setMarkerVisible(true, true);
      this.sound.playGrowthFanfare();
      this.spawnCelebration(this.capyPos);
      this.player.triggerHappy(3.0);
      this.ui.showGrowthBanner(
        `🎉 ${this.capybaraName} Sudah Dewasa! 🎉`,
        `${this.capybaraName} sekarang ikut berjalan di belakangmu! Yuk kembali ke Kakek Owner untuk hadiah surat spesial!`
      );
    }
  }

  _collectStar(star) {
    star.collected = true;
    star.group.visible = false;
    this.starsCollected++;
    this.coins += GAME_CONFIG.starBonusCoins;
    this.sound.playStar();
    this.player.triggerHappy(1.8);
    this.spawnCelebration(new THREE.Vector3(star.x, 0.8, star.z));

    if (this.starsCollected >= 3) {
      this.capybara.setAccessory('star_halo', true);
      this.ui.showToast(
        `🌟 Semua 3 Bintang terkumpul! +${GAME_CONFIG.starBonusCoins} Koin & Aura Bintang + Catatan Rahasia terbuka!`
      );
    } else {
      this.ui.showToast(
        `⭐ Dapat ${star.hintName} (${this.starsCollected}/3)! +${GAME_CONFIG.starBonusCoins} Koin!`
      );
    }
    this._syncUI();
  }

  captureSouvenirPhoto() {
    this.sound.playClick();
    // Temporarily hide guide beacon/arrow if any, render crisp frame!
    this.world.setTargetBeacon(null, false);
    this.world.updateGuideArrow(this.playerPos, null, false);
    this.renderer.render(this.scene, this.camera);
    return this.canvas.toDataURL('image/png');
  }

  // =========================================================================
  // QUEST TARGET & CONTEXT BUTTONS (INCLUDES BENCH / DOCK SEATING!)
  // =========================================================================
  _getCurrentQuestTarget() {
    switch (this.questStage) {
      case 'INTRO_OWNER':
      case 'RETURN_OWNER':
        return this.world.anchors.owner;
      case 'VISIT_STORE':
        return this.world.anchors.store;
      case 'MEET_CAPYBARA':
        return this.capyPos;
      case 'CARE_BABY':
      case 'CARE_GROWING':
        if (this.care.food < this.care.foodGoal && this.foodBag.length === 0) {
          return this.world.anchors.store;
        }
        if (this.care.water < this.care.waterGoal && !this.carryingWater) {
          return this.world.anchors.waterTrough;
        }
        return this.capyPos;
      default:
        return null;
    }
  }

  _getQuestDisplayInfo() {
    const cname = this.capybaraNamed ? this.capybaraName : 'Bayi Capybara';
    switch (this.questStage) {
      case 'INTRO_OWNER':
        return {
          title: 'Temui Kakek Owner di Rumah Owner',
          sub: 'Ikuti panah emas ke barat untuk menerima misi & koin 🏠',
        };
      case 'VISIT_STORE':
        return {
          title: 'Belanja Makanan di Store',
          sub: 'Beli makanan Capybara (dan dekorasi lucu!) di Toko utara 🛒',
        };
      case 'MEET_CAPYBARA':
        return {
          title: 'Temui Bayi Capybara di Peternakan',
          sub: 'Berjalan ke kandang timur & beri nama Capybara-mu 🐾',
        };
      case 'CARE_BABY':
      case 'CARE_GROWING': {
        const nextStage = this.questStage === 'CARE_BABY' ? 'Remaja' : 'Dewasa';
        if (this.care.food < this.care.foodGoal && this.foodBag.length === 0) {
          return {
            title: `Beli Makanan Lagi untuk ${cname}`,
            sub: 'Stok makanan habis — mampir sebentar ke Store ya 🛒',
          };
        }
        if (this.care.water < this.care.waterGoal && !this.carryingWater) {
          return {
            title: `Rawat ${cname} hingga ${nextStage}`,
            sub: `Ambil air di Tempat Air 🪣, beri makan 🍓, & elus ${cname} 💕`,
          };
        }
        return {
          title: `Rawat ${cname} hingga ${nextStage}`,
          sub: `Makan ${this.care.food}/${this.care.foodGoal} · Air ${this.care.water}/${this.care.waterGoal} · Elus ${this.care.love}/${this.care.loveGoal}`,
        };
      }
      case 'RETURN_OWNER':
        return {
          title: 'Kembali ke Rumah Kakek Owner!',
          sub: `${cname} sudah dewasa! Ambil hadiah Surat Spesial darinya 💌`,
        };
      case 'COMPLETE':
        return {
          title: 'Petualangan Selesai! ♡',
          sub:
            this.starsCollected < 3
              ? `Jalan-jalan bebas, foto sunset 📸, & cari sisa Bintang (${this.starsCollected}/3) ⭐`
              : `Semua Bintang (3/3) & Surat Spesial terbuka! Nikmati Pulau Capybara ✨`,
        };
      default:
        return { title: '', sub: '' };
    }
  }

  _updateProximityActions() {
    const actions = [];

    const dOwner = this.playerPos.distanceTo(this.world.anchors.owner);
    if (dOwner < 3.6) {
      actions.push({
        id: 'owner',
        label: this.questStage === 'RETURN_OWNER' ? '💌 Ambil Surat' : '💬 Bicara Kakek',
        style: this.questStage === 'RETURN_OWNER' ? 'pink' : 'gold',
        onClick: () => this.talkToOwner(),
      });
    }

    const dStore = this.playerPos.distanceTo(this.world.anchors.store);
    if (dStore < 3.8) {
      actions.push({
        id: 'store',
        label: '🛒 Buka Store',
        style: 'lavender',
        onClick: () => this.openStore(),
      });
    }

    const dWater = this.playerPos.distanceTo(this.world.anchors.waterTrough);
    if (dWater < 3.0 && !this.carryingWater && this.capybaraNamed) {
      actions.push({
        id: 'water_scoop',
        label: '🪣 Ambil Air',
        style: 'blue',
        onClick: () => this.scoopWater(),
      });
    }

    const dCapy = this.playerPos.distanceTo(this.capyPos);
    if (dCapy < 3.5) {
      if (!this.capybaraNamed && this.questStage !== 'INTRO_OWNER') {
        actions.push({
          id: 'name_capy',
          label: '🐾 Beri Nama',
          style: 'pink',
          onClick: () => this.openNamingCapybara(),
        });
      } else if (this.capybaraNamed) {
        if (this.carryingWater) {
          actions.push({
            id: 'give_water',
            label: '💧 Beri Minum',
            style: 'blue',
            onClick: () => this.giveWaterToCapybara(),
          });
        }
        if (this.foodBag.length > 0) {
          actions.push({
            id: 'feed_capy',
            label: `🍓 Beri Makan (${this.foodBag.length})`,
            style: 'gold',
            onClick: () => this.feedCapybara(),
          });
        }
        actions.push({
          id: 'pet_capy',
          label: '💕 Elus',
          style: 'pink',
          onClick: () => this.petCapybara(),
        });
      }
    }

    // Interactive Scenic Seats (Dock edge, Plaza bench, Farm bench!)
    if (!this.seatedSpot) {
      for (const seat of this.world.anchors.seats) {
        if (seat.unlocked() && this.playerPos.distanceTo(seat.triggerPos) < 2.2) {
          actions.push({
            id: `seat_${seat.id}`,
            label: seat.label,
            style: 'lavender',
            onClick: () => this.sitAtSpot(seat),
          });
          break;
        }
      }
    }

    const sig = actions.map((a) => `${a.id}:${a.label}`).join('|');
    if (sig !== this._lastActionSig) {
      this._lastActionSig = sig;
      this.activeContextActions = actions;
      this.ui.renderContextActions(actions);
    }
  }

  _syncUI() {
    const q = this._getQuestDisplayInfo();
    this.ui.updateHUD({
      coins: this.coins,
      stars: this.starsCollected,
      foodCount: this.foodBag.length,
      carryingWater: this.carryingWater,
      questTitle: q.title,
      questSub: q.sub,
      capybaraNamed: this.capybaraNamed,
      capybaraName: this.capybaraName,
      capybaraStage: this.capybaraStage,
      care: this.care,
      letterUnlocked: this.letterUnlocked,
    });
  }

  _updateFloatingWorldTags() {
    if (!this.started || this.photoMode) {
      this.ui.updateFloatingTags([]);
      return;
    }
    const tags = [
      {
        id: 'capy',
        text: this.capybaraNamed
          ? `${this.capybaraName} ${['🐾', '✨', '👑'][this.capybaraStage]} ♡`
          : 'Bayi Capybara 🐾',
        worldPos: new THREE.Vector3(
          this.capyPos.x,
          this.capyPos.y + (this.capybaraStage === 2 ? 2.4 : this.capybaraStage === 1 ? 1.85 : 1.45),
          this.capyPos.z
        ),
        highlight: true,
      },
      {
        id: 'owner',
        text: '🏠 Rumah Kakek',
        worldPos: new THREE.Vector3(-14.2, 6.2, -2.5),
      },
      {
        id: 'store',
        text: '🏪 Store',
        worldPos: new THREE.Vector3(0, 6.7, -14.8),
      },
      {
        id: 'farm',
        text: '🌾 Peternakan',
        worldPos: new THREE.Vector3(13.8, 6.0, -4.5),
      },
    ];

    const w = window.innerWidth;
    const h = window.innerHeight;
    const projected = [];

    for (const t of tags) {
      const v = t.worldPos.clone().project(this.camera);
      if (v.z < 1 && v.x > -1.05 && v.x < 1.05 && v.y > -1.05 && v.y < 1.05) {
        projected.push({
          id: t.id,
          text: t.text,
          highlight: t.highlight,
          x: (v.x * 0.5 + 0.5) * w,
          y: (-v.y * 0.5 + 0.5) * h,
        });
      }
    }
    this.ui.updateFloatingTags(projected);
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    const dt = Math.min(this.clock.getDelta(), 0.05);
    const elapsed = this.clock.elapsedTime;

    this.world.update(dt, this.renderer, !this.pausedForModal);
    // Refresh live clock UI smoothly (~6x/sec so zero DOM overhead!)
    this._clockUiAccum = (this._clockUiAccum || 0) + dt;
    if (this._clockUiAccum >= 0.16) {
      this._clockUiAccum = 0;
      this._syncFirefliesAndClock();
    }

    // --- 1. Player Movement, Precision Collisions & Seating ---
    let speedRatio = 0;
    if (this.started && !this.pausedForModal && !this.photoMode) {
      const move = this.controls.getMovementVector();
      const mag = Math.min(1, Math.hypot(move.x, move.y));
      speedRatio = mag;

      if (mag > 0.08) {
        if (this.seatedSpot) {
          this.seatedSpot = null;
          this.playerPos.y = 0;
          this.ui.updatePoseButtons(null);
        }
        const sinY = Math.sin(this.controls.yaw);
        const cosY = Math.cos(this.controls.yaw);
        const forwardX = -sinY;
        const forwardZ = -cosY;
        const rightX = cosY;
        const rightZ = -sinY;

        const dirX = forwardX * move.y + rightX * move.x;
        const dirZ = forwardZ * move.y + rightZ * move.x;
        const dLen = Math.hypot(dirX, dirZ) || 1;
        const nx = dirX / dLen;
        const nz = dirZ / dLen;

        const moveSpeed = 7.4 * mag;
        this.playerPos.x += nx * moveSpeed * dt;
        this.playerPos.z += nz * moveSpeed * dt;

        // Precision OBB + Box + Circle + Dock collision resolver!
        this.world.resolvePosition(this.playerPos, this.playerRadius);

        // Soft personal-space separation from Capybara so Revva never clips inside Mochi!
        const cDx = this.playerPos.x - this.capyPos.x;
        const cDz = this.playerPos.z - this.capyPos.z;
        const cDist = Math.hypot(cDx, cDz);
        const minCapyDist = 0.85 + this.capybaraStage * 0.16;
        if (cDist < minCapyDist && cDist > 0.001) {
          const push = minCapyDist - cDist;
          this.playerPos.x += (cDx / cDist) * push;
          this.playerPos.z += (cDz / cDist) * push;
        }

        const targetAngle = Math.atan2(nx, nz);
        let deltaAng = targetAngle - this.playerFacing;
        while (deltaAng > Math.PI) deltaAng -= Math.PI * 2;
        while (deltaAng < -Math.PI) deltaAng += Math.PI * 2;
        this.playerFacing += deltaAng * Math.min(1, dt * 12);
      }

      if (this.controls.consumeJump() && this.isGrounded) {
        if (this.seatedSpot) {
          this.seatedSpot = null;
          this.player.setPose(null);
          this.ui.updatePoseButtons(null);
        }
        this.playerVelY = 8.4;
        this.isGrounded = false;
        this.sound.playJump();
      }

      if (!this.isGrounded) {
        this.playerVelY -= 24.0 * dt;
        this.playerPos.y += this.playerVelY * dt;
        if (this.playerPos.y <= 0) {
          this.playerPos.y = 0;
          this.playerVelY = 0;
          this.isGrounded = true;
        }
      }

      // Check Star Collectibles proximity
      for (const s of this.world.stars) {
        if (!s.collected) {
          const dist = Math.hypot(this.playerPos.x - s.x, this.playerPos.z - s.z);
          if (dist < 1.65) {
            this._collectStar(s);
          }
        }
      }
    }

    this.player.root.position.copy(this.playerPos);
    this.player.root.rotation.y = this.playerFacing;
    this.player.update(dt, speedRatio, this.isGrounded);

    // --- 2. Owner NPC ---
    const distToOwner = this.playerPos.distanceTo(this.world.anchors.owner);
    if (distToOwner < 6.0) {
      const lookAng = Math.atan2(
        this.playerPos.x - this.world.anchors.owner.x,
        this.playerPos.z - this.world.anchors.owner.z
      );
      let dAng = lookAng - this.owner.root.rotation.y;
      while (dAng > Math.PI) dAng -= Math.PI * 2;
      while (dAng < -Math.PI) dAng += Math.PI * 2;
      this.owner.root.rotation.y += dAng * Math.min(1, dt * 5);
    }
    this.owner.update(dt, distToOwner < 5.5);

    // --- 3. Capybara AI (with real World Collisions!) ---
    let capyWalking = false;
    if (this.capyFollowActive && !this.photoMode) {
      const dx = this.playerPos.x - this.capyPos.x;
      const dz = this.playerPos.z - this.capyPos.z;
      const dist = Math.hypot(dx, dz);
      if (dist > 2.45) {
        const speed = Math.min(6.2, (dist - 2.1) * 3.0);
        this.capyPos.x += (dx / dist) * speed * dt;
        this.capyPos.z += (dz / dist) * speed * dt;
        this.world.resolvePosition(this.capyPos, 0.56);
        capyWalking = true;
      }
      const lookAng = Math.atan2(dx, dz);
      let dAng = lookAng - this.capyFacing;
      while (dAng > Math.PI) dAng -= Math.PI * 2;
      while (dAng < -Math.PI) dAng += Math.PI * 2;
      this.capyFacing += dAng * Math.min(1, dt * 7);
    } else if (!this.photoMode) {
      const dx = this.playerPos.x - this.capyPos.x;
      const dz = this.playerPos.z - this.capyPos.z;
      if (Math.hypot(dx, dz) < 7.5) {
        const lookAng = Math.atan2(dx, dz);
        let dAng = lookAng - this.capyFacing;
        while (dAng > Math.PI) dAng -= Math.PI * 2;
        while (dAng < -Math.PI) dAng += Math.PI * 2;
        this.capyFacing += dAng * Math.min(1, dt * 4);
      }
    }
    this.capybara.root.position.copy(this.capyPos);
    this.capybara.root.rotation.y = this.capyFacing;
    this.capybara.update(dt, capyWalking);

    // --- 4. Quest Beacon & Guide Arrow (hidden in Photo Mode!) ---
    const targetPos = this._getCurrentQuestTarget();
    const showGuide = this.started && !this.pausedForModal && !this.photoMode;
    this.world.setTargetBeacon(targetPos, showGuide && !!targetPos);
    this.world.updateGuideArrow(this.playerPos, targetPos, showGuide);

    if (showGuide) {
      this._updateProximityActions();
    }

    // --- 5. Particles & Glowing Fireflies ---
    for (let i = this.particles.length - 1; i >= 0; i--) {
      const p = this.particles[i];
      p.life += dt;
      if (p.life >= p.maxLife) {
        this.scene.remove(p.sprite);
        p.sprite.material.dispose();
        this.particles.splice(i, 1);
        continue;
      }
      p.sprite.position.x += p.vx * dt;
      p.sprite.position.y += p.vy * dt;
      p.sprite.position.z += p.vz * dt;
      p.vy *= 0.96;
      const ratio = p.life / p.maxLife;
      p.sprite.material.opacity = ratio < 0.2 ? ratio / 0.2 : 1 - (ratio - 0.2) / 0.8;
      const sc = p.baseScale * (0.8 + Math.sin(ratio * Math.PI) * 0.45);
      p.sprite.scale.set(sc, sc, 1);
    }

    for (const a of this.ambientSparkles) {
      a.mesh.position.y = a.baseY + Math.sin(elapsed * a.speed + a.phase) * 0.48;
      a.mesh.position.x = a.baseX + Math.cos(elapsed * 0.45 + a.phase) * 0.35;
    }

    // --- 6. Camera (Title Panorama / Gameplay / Close-Up Photo Studio) ---
    if (!this.started) {
      const camAng = elapsed * 0.14;
      this.camera.position.set(Math.sin(camAng) * 26, 11.5, Math.cos(camAng) * 26);
      this.camera.lookAt(0, 2.0, -1.5);
    } else if (this.photoMode) {
      const camDist = this.photoCamDist;
      const cosP = Math.cos(this.controls.pitch);
      const sinP = Math.sin(this.controls.pitch);
      const desiredX = this.playerPos.x + Math.sin(this.controls.yaw) * cosP * camDist;
      const desiredY = Math.max(0.75, this.playerPos.y + 1.45 + sinP * camDist);
      const desiredZ = this.playerPos.z + Math.cos(this.controls.yaw) * cosP * camDist;

      this.camera.position.lerp(new THREE.Vector3(desiredX, desiredY, desiredZ), Math.min(1, dt * 10));
      this.camera.lookAt(this.playerPos.x, this.playerPos.y + 1.38, this.playerPos.z);

      // Position soft beauty fill slightly upper-left of camera so front curly waves catch silky 3D highlights!
      const toCamX = this.camera.position.x - this.playerPos.x;
      const toCamZ = this.camera.position.z - this.playerPos.z;
      const toCamLen = Math.hypot(toCamX, toCamZ) || 1;
      const fx = toCamX / toCamLen;
      const fz = toCamZ / toCamLen;
      const rx = -fz;
      const rz = fx;
      this.portraitFillLight.position.set(
        this.playerPos.x + fx * 2.1 + rx * 0.9,
        this.playerPos.y + 2.75,
        this.playerPos.z + fz * 2.1 + rz * 0.9
      );
      this.portraitFillLight.intensity = 5.2;
    } else {
      this.controls.tickZoom(dt);
      const camDist = this.camDist;
      const cosP = Math.cos(this.controls.pitch);
      const sinP = Math.sin(this.controls.pitch);
      const desiredX = this.playerPos.x + Math.sin(this.controls.yaw) * cosP * camDist;
      const desiredY = this.playerPos.y + 2.0 + sinP * camDist;
      const desiredZ = this.playerPos.z + Math.cos(this.controls.yaw) * cosP * camDist;

      this.camera.position.lerp(new THREE.Vector3(desiredX, desiredY, desiredZ), Math.min(1, dt * 9));
      this.camera.lookAt(this.playerPos.x, this.playerPos.y + 1.65, this.playerPos.z);

      this.portraitFillLight.position.set(
        this.playerPos.x + Math.sin(this.playerFacing) * 1.8,
        this.playerPos.y + 2.9,
        this.playerPos.z + Math.cos(this.playerFacing) * 1.8
      );
      this.portraitFillLight.intensity = 2.2;
    }

    this._updateFloatingWorldTags();
    this.renderer.render(this.scene, this.camera);
  }
}
