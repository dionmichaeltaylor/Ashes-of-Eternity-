// Every sound is made on the spot, so there is nothing to download.
export class Sound {
  constructor() { this.on = true; }
  start() {
    if (this.c) { this.c.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return; const c = this.c = new A(); this.out = c.createDynamicsCompressor(); this.vol = c.createGain(); this.vol.gain.value = this.on ? .8 : 0; this.out.connect(this.vol).connect(c.destination);
    const n = c.sampleRate * 2, b = this.nb = c.createBuffer(1, n, c.sampleRate), d = b.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    const w = c.createBufferSource(); w.buffer = b; w.loop = true; const f = c.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 320; f.Q.value = .5; const g = c.createGain(); g.gain.value = .05; const l = c.createOscillator(), lg = c.createGain(); l.frequency.value = .11; lg.gain.value = 190; l.connect(lg).connect(f.frequency); l.start(); w.connect(f).connect(g).connect(this.out); w.start();
    const dr = c.createOscillator(), dg = c.createGain(); dr.type = 'sawtooth'; dr.frequency.value = 41; const df = c.createBiquadFilter(); df.type = 'lowpass'; df.frequency.value = 95; dg.gain.value = .055; dr.connect(df).connect(dg).connect(this.out); dr.start();
  }
  mute(m) { this.on = !m; if (this.vol) this.vol.gain.value = m ? 0 : .8; }
  noise(t, f0, f1, g, type = 'lowpass', q = .8, at = 0) { const c = this.c; if (!c) return; const s = c.createBufferSource(), f = c.createBiquadFilter(), a = c.createGain(), T = c.currentTime + at; s.buffer = this.nb; s.loop = true; f.type = type; f.Q.value = q; f.frequency.setValueAtTime(f0, T); f.frequency.exponentialRampToValueAtTime(Math.max(20, f1), T + t); a.gain.setValueAtTime(.0001, T); a.gain.linearRampToValueAtTime(g, T + .008); a.gain.exponentialRampToValueAtTime(.0001, T + t); s.connect(f).connect(a).connect(this.out); s.start(T, Math.random()); s.stop(T + t + .05); }
  tone(t, f0, f1, g, type = 'sine', at = 0) { const c = this.c; if (!c) return; const o = c.createOscillator(), a = c.createGain(), T = c.currentTime + at; o.type = type; o.frequency.setValueAtTime(f0, T); o.frequency.exponentialRampToValueAtTime(Math.max(10, f1), T + t); a.gain.setValueAtTime(.0001, T); a.gain.linearRampToValueAtTime(g, T + .01); a.gain.exponentialRampToValueAtTime(.0001, T + t); o.connect(a).connect(this.out); o.start(T); o.stop(T + t + .05); }
  play(n, k = 1) {
    const r = .9 + Math.random() * .2; switch (n) {
      case 'fire': this.noise(.35, 900 * r, 260, .35 * k, 'bandpass'); break;
      case 'boom': this.noise(1.1, 1500, 60, .9 * k); this.tone(.7, 95 * r, 30, .8 * k); break;
      case 'lance': this.noise(.22, 3200 * r, 700, .28 * k, 'bandpass', 1.6); this.tone(.16, 420, 130, .16 * k, 'triangle'); break;
      case 'bolt': for (let i = 0; i < 5; i++) this.noise(.05, 6500 * r, 2400, .45 * k, 'highpass', .7, i * .035 * r); this.noise(.8, 700, 70, .5 * k, 'lowpass', .7, .05); break;
      case 'earth': this.noise(.9, 420, 60, 1 * k); this.tone(.6, 62, 28, .7 * k); break;
      case 'wet': this.noise(.16, 1300 * r, 260, .42 * k, 'lowpass', 5); this.tone(.10, 190 * r, 60, .22 * k); break;
      case 'burst': this.noise(.34, 2100 * r, 170, .8 * k, 'lowpass', 3); this.tone(.2, 150 * r, 42, .6 * k); this.noise(.06, 4200, 1800, .3 * k, 'highpass'); break;
      case 'thud': this.tone(.14, 105 * r, 45, .3 * k); this.noise(.09, 600, 140, .18 * k); break;
      case 'step': this.noise(.24, 1700, 300, .22 * k, 'bandpass'); this.tone(.3, 70, 180, .2 * k); break;
      case 'hurt': this.tone(.28, 190 * r, 82, .35, 'sawtooth'); this.noise(.2, 500, 110, .4); break;
      case 'growl': this.tone(.75, 78 * r, 52, .16 * k, 'sawtooth'); this.noise(.7, 330 * r, 170, .16 * k, 'bandpass', 5); break;
      case 'level': [196, 294, 392, 587].forEach((f, i) => this.tone(1.3, f, f, .10, 'triangle', i * .1)); break;
      case 'rise': this.tone(2.4, 27, 88, .9, 'sawtooth'); this.noise(2.4, 70, 900, .5); break;
      case 'hum': this.tone(1.25, 38 * r, 33, .55); this.noise(1.25, 200 * r, 120, .30); break;
      case 'collapse': this.noise(3.2, 2600, 32, 1.3); this.tone(2.6, 120, 18, 1.3); this.tone(1.6, 55, 22, .8, 'sawtooth'); break;
      case 'wave': this.tone(1.8, 73, 71, .3, 'sawtooth'); this.tone(1.8, 110, 109, .2, 'sawtooth', .04); this.noise(1.6, 170, 80, .3); break;
      case 'no': this.tone(.12, 130, 95, .16, 'square');
    }
  }
}
