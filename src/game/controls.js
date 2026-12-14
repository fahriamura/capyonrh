/**
 * Hybrid Mobile Touch (Roblox Style) + Desktop Keyboard/Mouse Controls
 * - LEFT half of the screen: floating virtual joystick — it appears wherever the thumb
 *   touches down, so walking is comfortable from any spot on the left side
 * - RIGHT half of the screen (and mouse drag anywhere): orbit the third-person camera
 * - Zoom: pinch with two fingers, mouse wheel, the ＋/－ buttons, or the +/- keys
 * - Jump button / Spacebar: Jump
 * - E / Enter: Trigger primary nearby context interaction
 */
const ZOOM_STEP = 0.88; // one tap on ＋ moves the camera 12% closer

export class InputController {
  constructor(canvas, joystickZone, joystickKnob, jumpBtn, callbacks = {}, zoomButtons = {}) {
    this.canvas = canvas;
    this.joystickZone = joystickZone;
    this.joystickKnob = joystickKnob;
    this.jumpBtn = jumpBtn;
    this.callbacks = callbacks;
    this.zoomInBtn = zoomButtons.zoomIn || null;
    this.zoomOutBtn = zoomButtons.zoomOut || null;

    this.enabled = false;
    this.joystickActive = true; // false in Photo Mode: the whole screen controls the camera
    this.moveX = 0; // -1..1 (right positive)
    this.moveY = 0; // -1..1 (forward positive)
    this.jumpQueued = false;

    // Camera orbit angles
    this.yaw = 0; // radians (0 = camera behind +Z looking toward -Z)
    this.pitch = 0.42; // comfortable cozy elevated third-person angle

    // Keyboard state
    this.keys = new Set();

    // Multi-touch tracking (independent joystick, camera drag & pinch fingers!)
    this.joyTouchId = null;
    this.joyCenter = { x: 0, y: 0 };
    this.joyMaxRadius = 46;

    this.camTouchId = null;
    this.pinchTouchId = null;
    this.pinchDist = 0;
    this.touchPos = new Map();
    this.camLast = { x: 0, y: 0 };
    this.mouseDragging = false;

    // Held ＋/－ button: -1 = zooming in, +1 = zooming out
    this.zoomHold = 0;
    this.zoomHoldTime = 0;

    this._bindEvents();
  }

  setEnabled(val) {
    this.enabled = val;
    if (!val) {
      this.keys.clear();
      this._releaseJoystick();
      this.camTouchId = null;
      this.pinchTouchId = null;
      this.touchPos.clear();
      this.mouseDragging = false;
      this.zoomHold = 0;
    }
  }

  /** Photo Mode turns the joystick off so both halves of the screen orbit / pinch the camera. */
  setJoystickActive(val) {
    this.joystickActive = val;
    if (!val) this._releaseJoystick();
  }

  consumeJump() {
    const q = this.jumpQueued;
    this.jumpQueued = false;
    return q;
  }

  /** Called every frame by the engine: keeps zooming while a ＋/－ button is held down. */
  tickZoom(dt) {
    if (!this.zoomHold || !this.enabled) return;
    this.zoomHoldTime += dt;
    if (this.zoomHoldTime > 0.28) {
      this._zoom(Math.exp(this.zoomHold * dt * 1.25));
    }
  }

  getMovementVector() {
    if (!this.enabled) return { x: 0, y: 0 };

    // Keyboard input combined with virtual joystick
    let kx = 0;
    let ky = 0;
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) kx -= 1;
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) kx += 1;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) ky += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) ky -= 1;

    if (kx !== 0 || ky !== 0) {
      const len = Math.hypot(kx, ky);
      return { x: kx / len, y: ky / len };
    }

    return { x: this.moveX, y: this.moveY };
  }

  _zoom(factor) {
    if (this.callbacks.onZoom && Number.isFinite(factor) && factor > 0) {
      this.callbacks.onZoom(factor);
    }
  }

  _resetKnob() {
    if (this.joystickKnob) {
      this.joystickKnob.style.transform = 'translate(0px, 0px)';
    }
  }

  /**
   * Begin a joystick gesture. `floating` = move the joystick under the finger
   * (clamped so it always stays fully on screen).
   */
  _startJoystick(id, clientX, clientY, floating) {
    const rect = this.joystickZone.getBoundingClientRect();
    const half = rect.width / 2;
    this.joyMaxRadius = Math.max(36, rect.width * 0.36);

    let cx = rect.left + half;
    let cy = rect.top + rect.height / 2;
    if (floating) {
      const margin = 6;
      cx = Math.max(clientX, half + margin);
      cy = Math.min(Math.max(clientY, half + margin), window.innerHeight - half - margin);
      this.joystickZone.style.left = `${(cx - half).toFixed(1)}px`;
      this.joystickZone.style.top = `${(cy - rect.height / 2).toFixed(1)}px`;
      this.joystickZone.style.bottom = 'auto';
    }
    this.joystickZone.classList.add('active');
    this.joyCenter = { x: cx, y: cy };
    this.joyTouchId = id;
    this._updateJoystickFromClient(clientX, clientY);
  }

  _releaseJoystick() {
    this.joyTouchId = null;
    this.moveX = 0;
    this.moveY = 0;
    this._resetKnob();
    if (this.joystickZone) {
      this.joystickZone.classList.remove('active');
      this.joystickZone.style.left = '';
      this.joystickZone.style.top = '';
      this.joystickZone.style.bottom = '';
    }
  }

  _updateJoystickFromClient(clientX, clientY) {
    const dx = clientX - this.joyCenter.x;
    const dy = clientY - this.joyCenter.y;
    const dist = Math.hypot(dx, dy);
    const clamped = Math.min(dist, this.joyMaxRadius);
    const ang = Math.atan2(dy, dx);
    const kx = Math.cos(ang) * clamped;
    const ky = Math.sin(ang) * clamped;

    this.joystickKnob.style.transform = `translate(${kx.toFixed(1)}px, ${ky.toFixed(1)}px)`;

    const norm = clamped / this.joyMaxRadius;
    if (norm < 0.12) {
      this.moveX = 0;
      this.moveY = 0;
    } else {
      this.moveX = kx / this.joyMaxRadius;
      this.moveY = -(ky / this.joyMaxRadius); // up on screen = forward (+1)
    }
  }

  _orbit(dx, dy, yawSpeed, pitchSpeed) {
    this.yaw -= dx * yawSpeed;
    this.pitch = Math.max(0.22, Math.min(0.88, this.pitch + dy * pitchSpeed));
  }

  _bindEvents() {
    // --- Joystick element itself (mouse on desktop, or a touch that lands right on it) ---
    this.joystickZone.addEventListener(
      'touchstart',
      (e) => {
        if (!this.enabled || !this.joystickActive || this.joyTouchId !== null) return;
        e.preventDefault();
        const t = e.changedTouches[0];
        if (t) this._startJoystick(t.identifier, t.clientX, t.clientY, true);
      },
      { passive: false }
    );
    this.joystickZone.addEventListener('mousedown', (e) => {
      if (!this.enabled || !this.joystickActive) return;
      e.preventDefault();
      this._startJoystick('mouse', e.clientX, e.clientY, false);
    });

    // --- Touch on the game canvas: left half = floating joystick, right half = camera / pinch ---
    this.canvas.addEventListener(
      'touchstart',
      (e) => {
        if (!this.enabled) return;
        for (const t of Array.from(e.changedTouches)) {
          const leftHalf = t.clientX < window.innerWidth * 0.5;
          if (this.joystickActive && leftHalf && this.joyTouchId === null) {
            this._startJoystick(t.identifier, t.clientX, t.clientY, true);
            continue;
          }
          if (this.camTouchId === null) {
            this.camTouchId = t.identifier;
            this.camLast = { x: t.clientX, y: t.clientY };
          } else if (this.pinchTouchId === null) {
            this.pinchTouchId = t.identifier;
          } else {
            continue;
          }
          this.touchPos.set(t.identifier, { x: t.clientX, y: t.clientY });
          if (this.camTouchId !== null && this.pinchTouchId !== null) {
            const a = this.touchPos.get(this.camTouchId);
            const b = this.touchPos.get(this.pinchTouchId);
            this.pinchDist = a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
          }
        }
      },
      { passive: true }
    );

    const onGlobalTouchMove = (e) => {
      if (!this.enabled) return;
      let pinchMoved = false;
      for (const t of Array.from(e.changedTouches)) {
        if (t.identifier === this.joyTouchId) {
          e.preventDefault();
          this._updateJoystickFromClient(t.clientX, t.clientY);
        } else if (t.identifier === this.camTouchId || t.identifier === this.pinchTouchId) {
          e.preventDefault();
          this.touchPos.set(t.identifier, { x: t.clientX, y: t.clientY });
          if (this.pinchTouchId !== null) {
            pinchMoved = true;
          } else {
            const dx = t.clientX - this.camLast.x;
            const dy = t.clientY - this.camLast.y;
            this.camLast = { x: t.clientX, y: t.clientY };
            this._orbit(dx, dy, 0.0065, 0.0045);
          }
        }
      }
      if (pinchMoved) {
        const a = this.touchPos.get(this.camTouchId);
        const b = this.touchPos.get(this.pinchTouchId);
        if (a && b) {
          const d = Math.hypot(a.x - b.x, a.y - b.y);
          if (this.pinchDist > 8 && d > 8) this._zoom(this.pinchDist / d);
          this.pinchDist = d;
          this.camLast = { x: a.x, y: a.y };
        }
      }
    };

    const onGlobalTouchEnd = (e) => {
      for (const t of Array.from(e.changedTouches)) {
        const id = t.identifier;
        if (id === this.joyTouchId) {
          this._releaseJoystick();
        }
        if (id === this.pinchTouchId) {
          this.pinchTouchId = null;
          this.touchPos.delete(id);
          const a = this.touchPos.get(this.camTouchId);
          if (a) this.camLast = { x: a.x, y: a.y };
        }
        if (id === this.camTouchId) {
          this.touchPos.delete(id);
          if (this.pinchTouchId !== null) {
            // the remaining finger keeps orbiting the camera
            this.camTouchId = this.pinchTouchId;
            this.pinchTouchId = null;
            const a = this.touchPos.get(this.camTouchId);
            if (a) this.camLast = { x: a.x, y: a.y };
          } else {
            this.camTouchId = null;
          }
        }
      }
    };

    window.addEventListener('touchmove', onGlobalTouchMove, { passive: false });
    window.addEventListener('touchend', onGlobalTouchEnd);
    window.addEventListener('touchcancel', onGlobalTouchEnd);

    // --- Mouse: joystick drag fallback + camera orbit drag anywhere on the canvas ---
    window.addEventListener('mousemove', (e) => {
      if (this.joyTouchId === 'mouse') {
        this._updateJoystickFromClient(e.clientX, e.clientY);
      } else if (this.mouseDragging && this.enabled) {
        const dx = e.clientX - this.camLast.x;
        const dy = e.clientY - this.camLast.y;
        this.camLast = { x: e.clientX, y: e.clientY };
        this._orbit(dx, dy, 0.0055, 0.004);
      }
    });
    window.addEventListener('mouseup', () => {
      if (this.joyTouchId === 'mouse') {
        this._releaseJoystick();
      }
      this.mouseDragging = false;
    });

    this.canvas.addEventListener('mousedown', (e) => {
      if (!this.enabled) return;
      this.mouseDragging = true;
      this.camLast = { x: e.clientX, y: e.clientY };
    });

    // --- Mouse wheel / trackpad zoom ---
    this.canvas.addEventListener(
      'wheel',
      (e) => {
        if (!this.enabled) return;
        e.preventDefault();
        const dy = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY;
        this._zoom(Math.exp(Math.max(-240, Math.min(240, dy)) * 0.0011));
      },
      { passive: false }
    );

    // --- ＋ / － zoom buttons (tap = one step, hold = keep zooming) ---
    const bindZoomBtn = (btn, dir) => {
      if (!btn) return;
      btn.addEventListener('pointerdown', (e) => {
        if (!this.enabled) return;
        e.preventDefault();
        this._zoom(dir < 0 ? ZOOM_STEP : 1 / ZOOM_STEP);
        this.zoomHold = dir;
        this.zoomHoldTime = 0;
      });
      const stop = () => {
        if (this.zoomHold === dir) this.zoomHold = 0;
      };
      ['pointerup', 'pointerleave', 'pointercancel'].forEach((ev) => btn.addEventListener(ev, stop));
      btn.addEventListener('contextmenu', (e) => e.preventDefault());
    };
    bindZoomBtn(this.zoomInBtn, -1);
    bindZoomBtn(this.zoomOutBtn, 1);

    // --- Jump Button ---
    const onJump = (e) => {
      if (!this.enabled) return;
      e.preventDefault();
      this.jumpQueued = true;
    };
    this.jumpBtn.addEventListener('touchstart', onJump, { passive: false });
    this.jumpBtn.addEventListener('mousedown', onJump);

    // --- Keyboard ---
    window.addEventListener('keydown', (e) => {
      // Ignore keyboard shortcuts while typing a name in an input
      if (document.activeElement && document.activeElement.tagName === 'INPUT') return;

      this.keys.add(e.code);
      if (!this.enabled) return;

      if (e.code === 'Space') {
        e.preventDefault();
        this.jumpQueued = true;
      } else if (e.code === 'KeyE' || e.code === 'Enter') {
        if (this.callbacks.onPrimaryAction) this.callbacks.onPrimaryAction();
      } else if (e.code === 'Equal' || e.code === 'NumpadAdd') {
        this._zoom(ZOOM_STEP);
      } else if (e.code === 'Minus' || e.code === 'NumpadSubtract') {
        this._zoom(1 / ZOOM_STEP);
      }
    });

    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.code);
    });
  }
}
