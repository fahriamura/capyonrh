/**
 * Procedural Web Audio API Cozy Sound & Music Manager
 * Zero external audio files needed — instant playback on mobile & desktop!
 */
export class SoundManager {
  constructor() {
    this.ctx = null;
    this.muted = false;
    this.bgmTimer = null;
    this.bgmStep = 0;
    this.started = false;
  }

  unlock() {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      this.ctx = new AudioCtx();
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    if (!this.started) {
      this.started = true;
      this.startBGM();
    }
  }

  toggleMute() {
    this.muted = !this.muted;
    return this.muted;
  }

  playTone(freq, duration = 0.16, type = 'sine', volume = 0.12, delay = 0, slideTo = null) {
    if (this.muted || !this.ctx) return;
    const now = this.ctx.currentTime + delay;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    if (slideTo) {
      osc.frequency.exponentialRampToValueAtTime(slideTo, now + duration);
    }

    gain.gain.setValueAtTime(0.001, now);
    gain.gain.linearRampToValueAtTime(volume, now + 0.015);
    gain.gain.exponentialRampToValueAtTime(0.001, now + duration);

    osc.connect(gain);
    gain.connect(this.ctx.destination);
    osc.start(now);
    osc.stop(now + duration + 0.03);
  }

  // Dreamy cozy Animal Crossing / music-box inspired melody loop
  startBGM() {
    if (this.bgmTimer) return;
    // Gentle C-major / Fmaj7 / G6 / Am7 cozy pastel music box notes (Hz)
    const melody = [
      523.25, 659.25, 783.99, 659.25, // C5 E5 G5 E5
      698.46, 880.0, 783.99, 659.25, // F5 A5 G5 E5
      587.33, 659.25, 783.99, 987.77, // D5 E5 G5 B5
      880.0, 783.99, 659.25, 0, // A5 G5 E5 rest
      523.25, 659.25, 880.0, 783.99, // C5 E5 A5 G5
      698.46, 659.25, 587.33, 659.25, // F5 E5 D5 E5
      587.33, 493.88, 523.25, 659.25, // D5 B4 C5 E5
      523.25, 0, 392.0, 0, // C5 rest G4 rest
    ];
    const bass = [261.63, 174.61, 196.0, 220.0, 261.63, 174.61, 196.0, 261.63];

    this.bgmTimer = window.setInterval(() => {
      if (this.muted || !this.ctx || this.ctx.state !== 'running') return;
      const note = melody[this.bgmStep % melody.length];
      if (note > 0) {
        this.playTone(note, 0.42, 'sine', 0.032);
        this.playTone(note * 2, 0.18, 'triangle', 0.008);
      }
      if (this.bgmStep % 4 === 0) {
        const b = bass[Math.floor(this.bgmStep / 4) % bass.length];
        this.playTone(b, 0.9, 'triangle', 0.025);
      }
      this.bgmStep++;
    }, 460);
  }

  playJump() {
    this.playTone(290, 0.18, 'sine', 0.11, 0, 560);
  }

  playClick() {
    this.playTone(620, 0.07, 'triangle', 0.09, 0, 760);
  }

  playDialogueBlip(isOwner = true) {
    const base = isOwner ? 310 + Math.random() * 50 : 520 + Math.random() * 70;
    this.playTone(base, 0.06, 'triangle', 0.06);
  }

  playCoin() {
    this.playTone(987.77, 0.09, 'sine', 0.12, 0);
    this.playTone(1318.51, 0.22, 'sine', 0.13, 0.08);
  }

  playStar() {
    const notes = [523.25, 659.25, 783.99, 1046.5, 1318.51];
    notes.forEach((n, i) => this.playTone(n, 0.28, 'sine', 0.12, i * 0.065));
  }

  playFeed() {
    this.playTone(340, 0.07, 'triangle', 0.1, 0, 420);
    this.playTone(390, 0.07, 'triangle', 0.1, 0.09, 480);
    this.playTone(660, 0.18, 'sine', 0.11, 0.2, 840);
  }

  playWater() {
    this.playTone(440, 0.12, 'sine', 0.09, 0, 720);
    this.playTone(580, 0.14, 'sine', 0.09, 0.09, 920);
    this.playTone(760, 0.18, 'sine', 0.08, 0.18, 1050);
  }

  playPet() {
    this.playTone(659.25, 0.14, 'sine', 0.1, 0);
    this.playTone(880.0, 0.22, 'sine', 0.11, 0.09);
    this.playTone(1174.66, 0.26, 'sine', 0.08, 0.18);
  }

  playGrowthFanfare() {
    const chord = [523.25, 659.25, 783.99, 1046.5, 1174.66, 1318.51, 1567.98];
    chord.forEach((n, i) => {
      this.playTone(n, 0.4, 'triangle', 0.11, i * 0.075);
      this.playTone(n, 0.5, 'sine', 0.08, i * 0.075);
    });
  }

  playLetterOpen() {
    const notes = [523.25, 659.25, 783.99, 987.77, 1046.5, 1318.51];
    notes.forEach((n, i) => this.playTone(n, 0.65, 'sine', 0.1, i * 0.11));
  }
}
