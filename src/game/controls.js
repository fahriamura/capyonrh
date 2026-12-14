/**
 * Hybrid Mobile Touch (Roblox Style) + Desktop Keyboard/Mouse Controls
 * - Left thumb: Smooth virtual joystick
 * - Right canvas drag / Mouse drag: Orbit third-person camera
 * - Jump button / Spacebar: Jump
 * - E / Enter: Trigger primary nearby context interaction
 */
export class InputController {
  constructor(canvas, joystickZone, joystickKnob, jumpBtn, callbacks = {}) {
    this.canvas = canvas;
    this.joystickZone = joystickZone;
    this.joystickKnob = joystickKnob;
    this.jumpBtn = jumpBtn;
    this.callbacks = callbacks;

    this.enabled = false;
    this.moveX = 0; // -1..1 (right positive)
    this.moveY = 0; // -1..1 (forward positive)
    this.jumpQueued = false;

    // Camera orbit angles
    this.yaw = 0; // radians (0 = camera behind +Z looking toward -Z)
    this.pitch = 0.42; // comfortable cozy elevated third-person angle

    // Keyboard state
    this.keys = new Set();

    // Multi-touch tracking (independent joystick & camera drag fingers!)
    this.joyTouchId = null;
    this.joyCenter = { x: 0, y: 0 };
    this.joyMaxRadius = 46;

    this.camTouchId = null;
    this.camLast = { x: 0, y: 0 };
    this.mouseDragging = false;

    this._bindEvents();
  }

  setEnabled(val) {
    this.enabled = val;
    if (!val) {
      this.moveX = 0;
      this.moveY = 0;
      this.keys.clear();
      this.joyTouchId = null;
      this.camTouchId = null;
      this._resetKnob();
    }
  }

  consumeJump() {
    const q = this.jumpQueued;
    this.jumpQueued = false;
    return q;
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

  _resetKnob() {
    if (this.joystickKnob) {
      this.joystickKnob.style.transform = 'translate(0px, 0px)';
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
      this.moveX = (kx / this.joyMaxRadius);
      this.moveY = -(ky / this.joyMaxRadius); // up on screen = forward (+1)
    }
  }

  _bindEvents() {
    // --- Virtual Joystick Touch & Pointer ---
    const onJoyStart = (e) => {
      if (!this.enabled) return;
      e.preventDefault();
      const rect = this.joystickZone.getBoundingClientRect();
      this.joyCenter = {
        x: rect.left + rect.width / 2,
        y: rect.top + rect.height / 2,
      };
      this.joyMaxRadius = Math.max(36, rect.width * 0.36);

      if (e.changedTouches && e.changedTouches.length > 0) {
        const t = e.changedTouches[0];
        this.joyTouchId = t.identifier;
        this._updateJoystickFromClient(t.clientX, t.clientY);
      } else {
        this.joyTouchId = 'mouse';
        this._updateJoystickFromClient(e.clientX, e.clientY);
      }
    };

    const onGlobalTouchMove = (e) => {
      if (!this.enabled) return;
      for (const t of Array.from(e.changedTouches)) {
        if (t.identifier === this.joyTouchId) {
          e.preventDefault();
          this._updateJoystickFromClient(t.clientX, t.clientY);
        } else if (t.identifier === this.camTouchId) {
          e.preventDefault();
          const dx = t.clientX - this.camLast.x;
          const dy = t.clientY - this.camLast.y;
          this.camLast = { x: t.clientX, y: t.clientY };
          this.yaw -= dx * 0.0065;
          this.pitch = Math.max(0.22, Math.min(0.88, this.pitch + dy * 0.0045));
        }
      }
    };

    const onGlobalTouchEnd = (e) => {
      for (const t of Array.from(e.changedTouches)) {
        if (t.identifier === this.joyTouchId) {
          this.joyTouchId = null;
          this.moveX = 0;
          this.moveY = 0;
          this._resetKnob();
        }
        if (t.identifier === this.camTouchId) {
          this.camTouchId = null;
        }
      }
    };

    this.joystickZone.addEventListener('touchstart', onJoyStart, { passive: false });
    this.joystickZone.addEventListener('mousedown', onJoyStart);

    window.addEventListener('touchmove', onGlobalTouchMove, { passive: false });
    window.addEventListener('touchend', onGlobalTouchEnd);
    window.addEventListener('touchcancel', onGlobalTouchEnd);

    // Mouse joystick drag fallback
    window.addEventListener('mousemove', (e) => {
      if (this.joyTouchId === 'mouse') {
        this._updateJoystickFromClient(e.clientX, e.clientY);
      } else if (this.mouseDragging && this.enabled) {
        const dx = e.clientX - this.camLast.x;
        const dy = e.clientY - this.camLast.y;
        this.camLast = { x: e.clientX, y: e.clientY };
        this.yaw -= dx * 0.0055;
        this.pitch = Math.max(0.22, Math.min(0.88, this.pitch + dy * 0.004));
      }
    });
    window.addEventListener('mouseup', () => {
      if (this.joyTouchId === 'mouse') {
        this.joyTouchId = null;
        this.moveX = 0;
        this.moveY = 0;
        this._resetKnob();
      }
      this.mouseDragging = false;
    });

    // --- Canvas Camera Orbit Drag (Touch & Mouse) ---
    this.canvas.addEventListener(
      'touchstart',
      (e) => {
        if (!this.enabled) return;
        for (const t of Array.from(e.changedTouches)) {
          if (this.camTouchId === null && t.identifier !== this.joyTouchId) {
            this.camTouchId = t.identifier;
            this.camLast = { x: t.clientX, y: t.clientY };
          }
        }
      },
      { passive: true }
    );

    this.canvas.addEventListener('mousedown', (e) => {
      if (!this.enabled) return;
      this.mouseDragging = true;
      this.camLast = { x: e.clientX, y: e.clientY };
    });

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
      // Ignore keyboard shortcuts if typing capybara name in input
      if (document.activeElement && document.activeElement.tagName === 'INPUT') return;

      this.keys.add(e.code);
      if (!this.enabled) return;

      if (e.code === 'Space') {
        e.preventDefault();
        this.jumpQueued = true;
      } else if (e.code === 'KeyE' || e.code === 'Enter') {
        if (this.callbacks.onPrimaryAction) this.callbacks.onPrimaryAction();
      }
    });

    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.code);
    });
  }
}
