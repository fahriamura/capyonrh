import { GAME_CONFIG, SPECIAL_LETTER, STORE_ITEMS } from '../config/letterConfig.js';

const PLAYER_NAME_KEY = 'capybaraIsland.playerName';

export class UIManager {
  constructor(sound) {
    this.sound = sound;
    this.engine = null;

    this.el = {
      landscapeGuard: document.getElementById('landscape-guard'),
      btnForceLandscape: document.getElementById('btn-force-landscape'),

      titleScreen: document.getElementById('title-screen'),
      titleHeading: document.getElementById('title-heading'),
      titleSubtitle: document.getElementById('title-subtitle'),
      btnStartGame: document.getElementById('btn-start-game'),
      titleNameForm: document.getElementById('title-name-form'),
      playerNameInput: document.getElementById('player-name-input'),
      titleNameHint: document.getElementById('title-name-hint'),

      hud: document.getElementById('hud'),
      hudNormalTL: document.getElementById('hud-normal-tl'),
      hudNormalTR: document.getElementById('hud-normal-tr'),
      hudClockWrap: document.getElementById('hud-clock-wrap'),
      btnClockPill: document.getElementById('btn-clock-pill'),
      hudClockIcon: document.getElementById('hud-clock-icon'),
      hudClockTime: document.getElementById('hud-clock-time'),
      hudClockPhase: document.getElementById('hud-clock-phase'),
      hudClockAuto: document.getElementById('hud-clock-auto'),
      timePopover: document.getElementById('time-popover'),
      hudTimeSlider: document.getElementById('hud-time-slider'),
      btnAutoTime: document.getElementById('btn-auto-time'),
      controlsLayer: document.getElementById('controls-layer'),
      quickPoseBar: document.getElementById('quick-pose-bar'),

      hudPlayerName: document.getElementById('hud-player-name'),
      hudCoins: document.getElementById('hud-coins'),
      hudStars: document.getElementById('hud-stars'),
      hudFood: document.getElementById('hud-food'),
      hudWaterChip: document.getElementById('hud-water-chip'),
      hudQuestText: document.getElementById('hud-quest-text'),
      hudQuestSub: document.getElementById('hud-quest-sub'),

      capybaraHud: document.getElementById('capybara-hud'),
      hudCapyName: document.getElementById('hud-capy-name'),
      hudCapyStage: document.getElementById('hud-capy-stage'),
      barFood: document.getElementById('bar-food'),
      txtFood: document.getElementById('txt-food'),
      barWater: document.getElementById('bar-water'),
      txtWater: document.getElementById('txt-water'),
      barLove: document.getElementById('bar-love'),
      txtLove: document.getElementById('txt-love'),

      btnPhotoMode: document.getElementById('btn-photo-mode'),
      btnPoseDrawer: document.getElementById('btn-pose-drawer'),
      btnReadLetterHud: document.getElementById('btn-read-letter-hud'),
      btnSound: document.getElementById('btn-sound'),
      btnFullscreen: document.getElementById('btn-fullscreen'),

      // Photo Studio Mode
      photoStudioUI: document.getElementById('photo-studio-ui'),
      btnExitPhoto: document.getElementById('btn-exit-photo'),
      btnSummonCapy: document.getElementById('btn-summon-capy'),
      btnCapySit: document.getElementById('btn-capy-sit'),
      photoZoomSlider: document.getElementById('photo-zoom-slider'),
      studioTimeSlider: document.getElementById('studio-time-slider'),
      studioClockReadout: document.getElementById('studio-clock-readout'),
      btnStudioSnap: document.getElementById('btn-studio-snap'),

      toastContainer: document.getElementById('toast-container'),
      growthBanner: document.getElementById('growth-banner'),
      growthTitle: document.getElementById('growth-title'),
      growthDesc: document.getElementById('growth-desc'),
      floatingTags: document.getElementById('floating-tags'),
      contextActions: document.getElementById('context-actions'),

      dialogueOverlay: document.getElementById('dialogue-overlay'),
      dialoguePortrait: document.getElementById('dialogue-portrait'),
      dialogueSpeaker: document.getElementById('dialogue-speaker'),
      dialogueText: document.getElementById('dialogue-text'),
      btnDialogueNext: document.getElementById('btn-dialogue-next'),

      storeModal: document.getElementById('store-modal'),
      storeCoins: document.getElementById('store-coins'),
      storeGrid: document.getElementById('store-grid'),
      storeTip: document.getElementById('store-tip'),
      btnCloseStore: document.getElementById('btn-close-store'),

      namingModal: document.getElementById('naming-modal'),
      namePresets: document.getElementById('name-presets'),
      capyNameInput: document.getElementById('capy-name-input'),
      btnConfirmName: document.getElementById('btn-confirm-name'),

      letterModal: document.getElementById('letter-modal'),
      envelopeStage: document.getElementById('envelope-stage'),
      btnOpenEnvelope: document.getElementById('btn-open-envelope'),
      envelopeMonogram: document.getElementById('envelope-monogram'),
      envelopeLabel: document.getElementById('envelope-label'),
      envelopeSub: document.getElementById('envelope-sub'),
      letterPaperStage: document.getElementById('letter-paper-stage'),
      letterDate: document.getElementById('letter-date'),
      letterTitle: document.getElementById('letter-title'),
      letterGreeting: document.getElementById('letter-greeting'),
      letterParagraphs: document.getElementById('letter-paragraphs'),
      letterClosing: document.getElementById('letter-closing'),
      letterSender: document.getElementById('letter-sender'),
      letterSecretPS: document.getElementById('letter-secret-ps'),
      letterSecretPSText: document.getElementById('letter-secret-ps-text'),
      letterStarHint: document.getElementById('letter-star-hint'),
      btnCloseLetter: document.getElementById('btn-close-letter'),
      btnKeepPlaying: document.getElementById('btn-keep-playing'),
      btnTakePhoto: document.getElementById('btn-take-photo'),

      photoModal: document.getElementById('photo-modal'),
      polaroidImg: document.getElementById('polaroid-img'),
      polaroidCaption: document.getElementById('polaroid-caption'),
      btnDownloadPhoto: document.getElementById('btn-download-photo'),
      btnClosePhoto: document.getElementById('btn-close-photo'),
      btnClosePhoto2: document.getElementById('btn-close-photo-2'),
    };

    this.activeStoreTab = 'food';
    this.dialogueQueue = [];
    this.dialogueDoneCb = null;
    this.typingTimer = null;
    this.fullLineText = '';
    this.isTyping = false;
    this.tagNodes = new Map();
    this.growthTimeout = null;

    this._initStaticText();
    this._bindEvents();
    this._setupLandscapeGuard();
  }

  attachEngine(engine) {
    this.engine = engine;
  }

  _initStaticText() {
    this.el.titleHeading.textContent = GAME_CONFIG.gameTitle;
    this.el.titleSubtitle.textContent = GAME_CONFIG.subtitle;
    this.el.envelopeSub.textContent = SPECIAL_LETTER.envelopeSub || 'Ketuk segel lilin untuk membuka';
    // Pre-fill the name typed last time on this device (still editable)
    try {
      const saved = window.localStorage.getItem(PLAYER_NAME_KEY);
      if (saved) this.el.playerNameInput.value = saved;
    } catch {
      // storage unavailable (private mode) -> just start empty
    }
  }

  /** Player name typed on the title screen (falls back to the config default). */
  getPlayerName() {
    return this.engine?.playerName || GAME_CONFIG.defaultPlayerName;
  }

  /** Replace {playerName} / {capybaraName} placeholders in configurable texts. */
  _fillNames(str, capybaraName) {
    return String(str || '')
      .replace(/\{playerName\}/g, this.getPlayerName())
      .replace(/\{capybaraName\}/g, capybaraName || GAME_CONFIG.defaultCapybaraName);
  }

  // =========================================================================
  // FORCED LANDSCAPE GUARD + FULLSCREEN ORIENTATION LOCK (MOBILE)
  // =========================================================================
  async requestLandscapeAndFullscreen() {
    try {
      const root = document.documentElement;
      if (!document.fullscreenElement && root.requestFullscreen) {
        await root.requestFullscreen().catch(() => {});
      }
      if (window.screen?.orientation?.lock) {
        await window.screen.orientation.lock('landscape').catch(() => {});
      }
    } catch {
      // Graceful fallback
    }
    this._checkOrientation();
  }

  _checkOrientation() {
    const isPortrait = window.innerHeight > window.innerWidth;
    const isLikelyMobileOrSmall =
      window.innerWidth <= 920 ||
      'ontouchstart' in window ||
      navigator.maxTouchPoints > 0;

    if (isPortrait && isLikelyMobileOrSmall) {
      this.el.landscapeGuard.classList.remove('hidden');
    } else {
      this.el.landscapeGuard.classList.add('hidden');
    }
  }

  _setupLandscapeGuard() {
    this._checkOrientation();
    window.addEventListener('resize', () => this._checkOrientation());
    window.addEventListener('orientationchange', () => {
      setTimeout(() => this._checkOrientation(), 120);
    });
    this.el.btnForceLandscape.addEventListener('click', () => {
      this.requestLandscapeAndFullscreen();
    });
  }

  _bindEvents() {
    // Start Game (the player must write their own name first)
    const nameMax = GAME_CONFIG.playerNameMaxLength || 14;
    this.el.playerNameInput.addEventListener('input', () => {
      this.el.titleNameHint.classList.add('hidden');
      this.el.playerNameInput.classList.remove('shake');
    });
    this.el.titleNameForm.addEventListener('submit', (e) => {
      e.preventDefault();
      this.sound.unlock();
      const name = Array.from(this.el.playerNameInput.value.replace(/\s+/g, ' ').trim())
        .slice(0, nameMax)
        .join('')
        .trim();
      if (!name) {
        this.el.titleNameHint.classList.remove('hidden');
        this.el.playerNameInput.classList.remove('shake');
        void this.el.playerNameInput.offsetWidth; // restart the shake animation
        this.el.playerNameInput.classList.add('shake');
        this.el.playerNameInput.focus();
        return;
      }
      this.sound.playClick();
      this.el.playerNameInput.blur();
      try {
        window.localStorage.setItem(PLAYER_NAME_KEY, name);
      } catch {
        // ignore storage errors
      }
      this.engine?.setPlayerName(name);
      this.el.hudPlayerName.textContent = name;
      this.requestLandscapeAndFullscreen();
      this.el.titleScreen.classList.add('hidden');
      this.el.hud.classList.remove('hidden');
      this.engine?.startGame();
    });

    // Sound Toggle
    this.el.btnSound.addEventListener('click', () => {
      this.sound.unlock();
      const muted = this.sound.toggleMute();
      this.el.btnSound.textContent = muted ? '🔇' : '🔊';
    });

    // Fullscreen Toggle
    this.el.btnFullscreen.addEventListener('click', () => {
      this.sound.playClick();
      if (document.fullscreenElement) {
        document.exitFullscreen?.().catch(() => {});
      } else {
        this.requestLandscapeAndFullscreen();
      }
    });

    // Live Clock Pill Popover Toggle (24h Scrubber + 4 Presets + Auto Toggle)
    this.el.btnClockPill.addEventListener('click', (e) => {
      e.stopPropagation();
      this.sound.playClick();
      this.el.timePopover.classList.toggle('hidden');
    });

    this.el.hudTimeSlider.addEventListener('input', (e) => {
      this.engine?.setExactHour(parseFloat(e.target.value), true);
    });

    this.el.studioTimeSlider.addEventListener('input', (e) => {
      this.engine?.setExactHour(parseFloat(e.target.value), true);
    });

    this.el.btnAutoTime.addEventListener('click', () => {
      const autoOn = this.engine?.toggleAutoTimeCycle();
      this.showToast(
        autoOn
          ? '🕒 Siklus waktu otomatis aktif (Sunrise → Siang → Sunset → Malam)'
          : '⏸️ Waktu dikunci pada suasana pilihanmu'
      );
    });

    // Quick Pose Drawer Toggle in HUD
    this.el.btnPoseDrawer.addEventListener('click', () => {
      this.sound.playClick();
      this.el.quickPoseBar.classList.toggle('hidden');
    });

    // All Pose Chips (both Quick Pose Bar & Photo Studio)
    document.querySelectorAll('.pose-chip').forEach((btn) => {
      btn.addEventListener('click', () => {
        const pose = btn.dataset.pose || null;
        this.engine?.setUserPose(pose);
      });
    });

    // Expression Chips (Photo Studio)
    document.querySelectorAll('.expr-chip').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.engine?.setUserExpression(btn.dataset.expr);
      });
    });

    // Sky Backdrop Chips (HUD Popover + Photo Studio)
    document.querySelectorAll('.sky-chip').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.engine?.setTimeOfDay(btn.dataset.time, true);
      });
    });

    // Photo Studio Enter / Exit / Controls
    this.el.btnPhotoMode.addEventListener('click', () => {
      this.el.quickPoseBar.classList.add('hidden');
      this.el.timePopover.classList.add('hidden');
      this.engine?.enterPhotoMode();
    });

    this.el.btnExitPhoto.addEventListener('click', () => {
      this.engine?.exitPhotoMode();
    });

    this.el.btnSummonCapy.addEventListener('click', () => {
      this.engine?.callCapybaraHere();
    });

    this.el.btnCapySit.addEventListener('click', () => {
      const sitting = this.engine?.toggleCapybaraSit();
      this.el.btnCapySit.classList.toggle('active', !!sitting);
      this.el.btnCapySit.textContent = sitting ? '🐾 Capy Berdiri' : '🪑 Capy Duduk';
    });

    this.el.photoZoomSlider.addEventListener('input', (e) => {
      this.engine?.setPhotoZoom(parseFloat(e.target.value));
    });

    this.el.btnStudioSnap.addEventListener('click', () => {
      this._openSouvenirPhoto();
    });

    // HUD Quick Letter Button
    this.el.btnReadLetterHud.addEventListener('click', () => {
      if (!this.engine) return;
      this.sound.playClick();
      this.engine.setModalPaused(true);
      this.openLetterModal(this.engine.capybaraName, this.engine.starsCollected >= 3);
    });

    // Dialogue Advance
    const advanceDialogue = () => this._handleDialogueNext();
    this.el.btnDialogueNext.addEventListener('click', (e) => {
      e.stopPropagation();
      advanceDialogue();
    });
    this.el.dialogueOverlay.addEventListener('click', advanceDialogue);

    // Store Modal Tabs & Close
    document.querySelectorAll('.store-tab').forEach((tab) => {
      tab.addEventListener('click', () => {
        this.sound.playClick();
        this.activeStoreTab = tab.dataset.tab;
        document.querySelectorAll('.store-tab').forEach((t) => t.classList.remove('active'));
        tab.classList.add('active');
        this._renderStoreGrid();
      });
    });

    this.el.btnCloseStore.addEventListener('click', () => {
      this.sound.playClick();
      this.el.storeModal.classList.add('hidden');
      this.engine?.setModalPaused(false);
    });

    // Naming Modal Presets
    this.el.namePresets.innerHTML = '';
    GAME_CONFIG.capybaraNamePresets.forEach((preset) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'preset-chip';
      btn.textContent = preset;
      btn.addEventListener('click', () => {
        this.sound.playClick();
        this.el.capyNameInput.value = preset;
      });
      this.el.namePresets.appendChild(btn);
    });

    this.el.btnConfirmName.addEventListener('click', () => {
      const clean = this.el.capyNameInput.value.trim().slice(0, 14);
      const chosen = clean || GAME_CONFIG.defaultCapybaraName;
      this.el.namingModal.classList.add('hidden');
      if (this._namingDoneCb) {
        const cb = this._namingDoneCb;
        this._namingDoneCb = null;
        cb(chosen);
      }
    });

    this.el.capyNameInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') this.el.btnConfirmName.click();
    });

    // Bespoke Linen Envelope Open
    const openEnv = () => {
      this.sound.playLetterOpen();
      this.el.envelopeStage.classList.add('opening');
      setTimeout(() => {
        this.el.envelopeStage.classList.add('hidden');
        this.el.envelopeStage.classList.remove('opening');
        this.el.letterPaperStage.classList.remove('hidden');
      }, 420);
    };
    this.el.btnOpenEnvelope.addEventListener('click', openEnv);

    const closeLetter = () => {
      this.sound.playClick();
      this.el.letterModal.classList.add('hidden');
      this.engine?.setModalPaused(false);
    };
    this.el.btnCloseLetter.addEventListener('click', closeLetter);
    this.el.btnKeepPlaying.addEventListener('click', closeLetter);

    this.el.btnTakePhoto.addEventListener('click', () => {
      this.el.letterModal.classList.add('hidden');
      this.engine?.setModalPaused(false);
      this.engine?.enterPhotoMode();
    });

    // Close Polaroid Modal
    const closePhoto = () => {
      this.sound.playClick();
      this.el.photoModal.classList.add('hidden');
      if (!this.engine?.photoMode) {
        this.engine?.setModalPaused(false);
      } else {
        this.engine.pausedForModal = false;
        this.engine.controls.setEnabled(true);
      }
    };
    this.el.btnClosePhoto.addEventListener('click', closePhoto);
    this.el.btnClosePhoto2.addEventListener('click', closePhoto);
  }

  // =========================================================================
  // PHOTO STUDIO, 24H CLOCK & BUTTON STATE SYNC
  // =========================================================================
  setPhotoModeUI(active) {
    this.el.hudNormalTL.classList.toggle('hidden', active);
    this.el.hudNormalTR.classList.toggle('hidden', active);
    this.el.hudClockWrap.classList.toggle('hidden', active);
    this.el.controlsLayer.classList.toggle('hidden', active);
    this.el.photoStudioUI.classList.toggle('hidden', !active);
    if (active && this.engine) {
      this.el.photoZoomSlider.value = String(this.engine.photoCamDist);
      this.engine._syncFirefliesAndClock();
      this.updatePoseButtons(this.engine.player.getPose());
      this.updateExpressionButtons(this.engine.player.getExpression());
      this.el.btnCapySit.classList.remove('active');
      this.el.btnCapySit.textContent = '🪑 Capy Duduk';
    }
  }

  syncPhotoZoom(dist) {
    this.el.photoZoomSlider.value = String(dist);
  }

  updateClockUI({ hour, clockText, phase, autoCycle }) {
    this.el.hudClockIcon.textContent = phase.icon;
    this.el.hudClockTime.textContent = clockText;
    this.el.hudClockPhase.textContent = phase.label;
    this.el.hudClockAuto.textContent = autoCycle ? 'AUTO' : 'LOCK';
    this.el.hudClockAuto.classList.toggle('locked', !autoCycle);

    this.el.btnAutoTime.classList.toggle('active', autoCycle);
    this.el.btnAutoTime.textContent = autoCycle ? '▶ Auto' : '⏸ Kunci';

    if (this.el.studioClockReadout) {
      this.el.studioClockReadout.textContent = clockText;
    }

    // Update sliders only if user is not actively dragging them
    if (document.activeElement !== this.el.hudTimeSlider) {
      this.el.hudTimeSlider.value = hour.toFixed(2);
    }
    if (document.activeElement !== this.el.studioTimeSlider) {
      this.el.studioTimeSlider.value = hour.toFixed(2);
    }

    document.querySelectorAll('.sky-chip').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.time === phase.id);
    });
  }

  updatePoseButtons(poseName) {
    const val = poseName || '';
    document.querySelectorAll('.pose-chip').forEach((btn) => {
      btn.classList.toggle('active', (btn.dataset.pose || '') === val);
    });
  }

  updateExpressionButtons(exprName) {
    document.querySelectorAll('.expr-chip').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.expr === exprName);
    });
  }

  // =========================================================================
  // HUD UPDATES & FLOATING WORLD TAGS
  // =========================================================================
  updateHUD(state) {
    this.el.hudCoins.textContent = state.coins;
    this.el.hudStars.textContent = `${state.stars}/3`;
    this.el.hudFood.textContent = state.foodCount;
    this.el.hudWaterChip.classList.toggle('hidden', !state.carryingWater);

    this.el.hudQuestText.textContent = state.questTitle;
    this.el.hudQuestSub.textContent = state.questSub;

    if (state.capybaraNamed) {
      this.el.capybaraHud.classList.remove('hidden');
      this.el.hudCapyName.textContent = state.capybaraName;
      const stageNames = ['Bayi', 'Remaja', 'Dewasa ♡'];
      this.el.hudCapyStage.textContent = stageNames[state.capybaraStage] || 'Dewasa ♡';
      this.el.hudCapyStage.className = `stage-pill stage-${state.capybaraStage}`;

      const isAdult = state.capybaraStage >= 2;
      const fPct = isAdult ? 100 : (state.care.food / state.care.foodGoal) * 100;
      const wPct = isAdult ? 100 : (state.care.water / state.care.waterGoal) * 100;
      const lPct = isAdult ? 100 : (state.care.love / state.care.loveGoal) * 100;

      this.el.barFood.style.width = `${Math.min(100, fPct)}%`;
      this.el.barWater.style.width = `${Math.min(100, wPct)}%`;
      this.el.barLove.style.width = `${Math.min(100, lPct)}%`;

      this.el.txtFood.textContent = isAdult ? '✓' : `${state.care.food}/${state.care.foodGoal}`;
      this.el.txtWater.textContent = isAdult ? '✓' : `${state.care.water}/${state.care.waterGoal}`;
      this.el.txtLove.textContent = isAdult ? '✓' : `${state.care.love}/${state.care.loveGoal}`;
    }

    this.el.btnReadLetterHud.classList.toggle('hidden', !state.letterUnlocked);
  }

  renderContextActions(actions) {
    this.el.contextActions.innerHTML = '';
    actions.forEach((act) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `ctx-btn ctx-${act.style || 'gold'}`;
      btn.textContent = act.label;
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        act.onClick();
      });
      this.el.contextActions.appendChild(btn);
    });
  }

  updateFloatingTags(projectedTags) {
    const activeIds = new Set(projectedTags.map((t) => t.id));
    for (const [id, node] of this.tagNodes.entries()) {
      if (!activeIds.has(id)) node.style.display = 'none';
    }
    for (const t of projectedTags) {
      let node = this.tagNodes.get(t.id);
      if (!node) {
        node = document.createElement('div');
        node.className = t.highlight ? 'world-tag world-tag-capy' : 'world-tag';
        this.el.floatingTags.appendChild(node);
        this.tagNodes.set(t.id, node);
      }
      node.style.display = 'block';
      node.textContent = t.text;
      node.style.transform = `translate3d(${t.x.toFixed(1)}px, ${t.y.toFixed(1)}px, 0) translate(-50%, -100%)`;
    }
  }

  showToast(message) {
    const toast = document.createElement('div');
    toast.className = 'toast-pill';
    toast.textContent = message;
    this.el.toastContainer.appendChild(toast);
    while (this.el.toastContainer.children.length > 2) {
      this.el.toastContainer.firstChild.remove();
    }
    setTimeout(() => {
      toast.classList.add('fade-out');
      setTimeout(() => toast.remove(), 350);
    }, 3200);
  }

  showGrowthBanner(title, desc) {
    this.el.growthTitle.textContent = title;
    this.el.growthDesc.textContent = desc;
    this.el.growthBanner.classList.remove('hidden');
    if (this.growthTimeout) clearTimeout(this.growthTimeout);
    this.growthTimeout = setTimeout(() => {
      this.el.growthBanner.classList.add('hidden');
    }, 4500);
  }

  // =========================================================================
  // DIALOGUE SYSTEM
  // =========================================================================
  showDialogue(lines, onComplete) {
    this.dialogueQueue = [...lines];
    this.dialogueDoneCb = onComplete;
    this.el.dialogueOverlay.classList.remove('hidden');
    this._showNextDialogueLine();
  }

  _showNextDialogueLine() {
    if (this.typingTimer) clearInterval(this.typingTimer);
    if (this.dialogueQueue.length === 0) {
      this.el.dialogueOverlay.classList.add('hidden');
      const cb = this.dialogueDoneCb;
      this.dialogueDoneCb = null;
      if (cb) cb();
      return;
    }

    const line = this.dialogueQueue.shift();
    this.el.dialogueSpeaker.textContent = line.speaker;
    this.el.dialoguePortrait.src = line.portrait;
    this.fullLineText = line.text;
    this.el.dialogueText.textContent = '';
    this.isTyping = true;

    let idx = 0;
    this.typingTimer = setInterval(() => {
      idx++;
      this.el.dialogueText.textContent = this.fullLineText.slice(0, idx);
      if (idx % 3 === 0) this.sound.playDialogueBlip(line.isOwner);
      if (idx >= this.fullLineText.length) {
        clearInterval(this.typingTimer);
        this.isTyping = false;
      }
    }, 20);
  }

  _handleDialogueNext() {
    if (this.isTyping) {
      clearInterval(this.typingTimer);
      this.el.dialogueText.textContent = this.fullLineText;
      this.isTyping = false;
      return;
    }
    this.sound.playClick();
    this._showNextDialogueLine();
  }

  // =========================================================================
  // STORE MODAL
  // =========================================================================
  openStoreModal(coins, foodBag, ownedDecor) {
    this.el.storeCoins.textContent = coins;
    this.el.storeModal.classList.remove('hidden');
    this._renderStoreGrid();
  }

  _renderStoreGrid() {
    if (!this.engine) return;
    this.el.storeCoins.textContent = this.engine.coins;
    const isFood = this.activeStoreTab === 'food';
    const items = isFood ? STORE_ITEMS.food : STORE_ITEMS.decor;
    this.el.storeGrid.innerHTML = '';

    items.forEach((item) => {
      const owned = !isFood && this.engine.ownedDecor.has(item.id);
      const canAfford = this.engine.coins >= item.price;

      const card = document.createElement('div');
      card.className = `store-item-card ${owned ? 'owned' : ''}`;

      const iconHtml = item.icon
        ? `<img src="${item.icon}" alt="${item.name}" class="store-item-img" />`
        : `<div class="store-item-emoji">${item.emoji}</div>`;

      const badgeText = isFood ? item.badge : item.category;

      card.innerHTML = `
        <div class="store-item-top">
          ${iconHtml}
          <span class="store-item-badge">${badgeText}</span>
        </div>
        <div class="store-item-name">${item.name}</div>
        <div class="store-item-desc">${item.desc}</div>
        <button class="store-buy-btn ${owned ? 'btn-owned' : !canAfford ? 'btn-cant' : ''}" ${owned ? 'disabled' : ''}>
          ${owned ? '✓ Terpasang' : `🪙 ${item.price} Beli`}
        </button>
      `;

      const buyBtn = card.querySelector('.store-buy-btn');
      if (!owned) {
        buyBtn.addEventListener('click', () => {
          const res = this.engine.buyStoreItem(this.activeStoreTab, item.id);
          if (!res.ok) {
            this.el.storeTip.textContent = `⚠️ ${res.reason}`;
          } else {
            this.el.storeTip.textContent = isFood
              ? `✅ ${item.name} masuk tas! (Total stok makanan: ${this.engine.foodBag.length})`
              : `✨ ${item.name} langsung terpasang cantik! Cek di Peternakan ya!`;
          }
          this._renderStoreGrid();
        });
      }
      this.el.storeGrid.appendChild(card);
    });
  }

  // =========================================================================
  // CAPYBARA NAMING MODAL
  // =========================================================================
  openNamingModal(onConfirm) {
    this._namingDoneCb = onConfirm;
    this.el.capyNameInput.value = GAME_CONFIG.defaultCapybaraName;
    this.el.namingModal.classList.remove('hidden');
  }

  // =========================================================================
  // BESPOKE HANDCRAFTED STATIONERY LETTER MODAL
  // =========================================================================
  openLetterModal(capybaraName, allStarsFound) {
    const sub = (str) => this._fillNames(str, capybaraName);
    const pName = this.getPlayerName();
    this.el.envelopeMonogram.textContent =
      SPECIAL_LETTER.envelopeMonogram || Array.from(pName)[0]?.toUpperCase() || '♡';
    this.el.envelopeLabel.textContent = sub(SPECIAL_LETTER.envelopeLabel);

    this.el.letterDate.textContent = SPECIAL_LETTER.dateLabel;
    this.el.letterTitle.textContent = sub(SPECIAL_LETTER.title);
    this.el.letterGreeting.textContent = sub(SPECIAL_LETTER.greeting);
    this.el.letterClosing.textContent = sub(SPECIAL_LETTER.closing);
    this.el.letterSender.textContent = sub(SPECIAL_LETTER.sender);

    this.el.letterParagraphs.innerHTML = '';
    SPECIAL_LETTER.paragraphs.forEach((p) => {
      const el = document.createElement('p');
      el.textContent = sub(p);
      this.el.letterParagraphs.appendChild(el);
    });

    if (allStarsFound) {
      this.el.letterSecretPSText.textContent = sub(SPECIAL_LETTER.secretStarPS);
      this.el.letterSecretPS.classList.remove('hidden');
      this.el.letterStarHint.classList.add('hidden');
    } else {
      this.el.letterSecretPS.classList.add('hidden');
      this.el.letterStarHint.classList.remove('hidden');
    }

    this.el.envelopeStage.classList.remove('hidden');
    this.el.letterPaperStage.classList.add('hidden');
    this.el.letterModal.classList.remove('hidden');
  }

  // =========================================================================
  // SOUVENIR POLAROID PHOTO GENERATOR (Downloadable keepsake!)
  // =========================================================================
  _openSouvenirPhoto() {
    if (!this.engine) return;
    this.engine.setModalPaused(true);
    const rawDataUrl = this.engine.captureSouvenirPhoto();
    const timeLabels = { day: 'Siang', sunrise: 'Sunrise', sunset: 'Sunset', night: 'Malam' };
    const tLabel = timeLabels[this.engine.getTimeOfDay()] || 'Siang';
    const cname = this.engine.capybaraNamed ? this.engine.capybaraName : 'Capybara';
    const caption = `${this.getPlayerName()} & ${cname} · Pulau Capybara (${tLabel})`;
    this.el.polaroidCaption.textContent = caption;

    const img = new Image();
    img.onload = () => {
      const pad = 28;
      const bottomBar = 96;
      const w = 960;
      const h = Math.round((img.height / img.width) * w);
      const c = document.createElement('canvas');
      c.width = w + pad * 2;
      c.height = h + pad + bottomBar;
      const ctx = c.getContext('2d');

      // Warm vintage Polaroid ivory card
      ctx.fillStyle = '#faf5ec';
      ctx.fillRect(0, 0, c.width, c.height);

      ctx.drawImage(img, pad, pad, w, h);
      ctx.strokeStyle = '#e5dac9';
      ctx.lineWidth = 3;
      ctx.strokeRect(pad, pad, w, h);

      ctx.fillStyle = '#473930';
      ctx.font = '600 34px "Cormorant Garamond", Georgia, serif';
      ctx.textAlign = 'center';
      ctx.fillText(caption, c.width / 2, h + pad + 58);

      const finalUrl = c.toDataURL('image/png');
      this.el.polaroidImg.src = finalUrl;
      this.el.btnDownloadPhoto.href = finalUrl;
      this.el.photoModal.classList.remove('hidden');
    };
    img.src = rawDataUrl;
  }
}
