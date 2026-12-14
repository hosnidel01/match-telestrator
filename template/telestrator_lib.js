// Match Telestrator Shared Library (16:9 & 9:16, Foot-Locked, Pitch-Space Homography)
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, k) => a + (b - a) * k;
const seg = (t, a, b) => clamp((t - a) / (b - a));
const eo = k => 1 - Math.pow(1 - clamp(k), 3);
const eio = k => { k = clamp(k); return k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
const back = (k, s = 1.7) => { k = clamp(k) - 1; return k * k * ((s + 1) * k + s) + 1; };
const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

const COL = {
  ink: '#FFD400',    // Followed team / ball / primary arrows
  def: '#3FD8FF',    // Opponents / defensive line
  space: '#FF3B30',  // Uncovered space / danger zone
  chalk: '#F4F1E8',  // Pitch chalk
  board: '#0C1411',  // Tactical board
  card: 'rgba(8,12,14,0.92)'
};
const F_S = 'Sans', F_C = 'Cond', F_M = 'Mono';

// —— Geometry & Homography ——
function Hap(H, x, y) {
  const w = H[2][0] * x + H[2][1] * y + H[2][2];
  return [(H[0][0] * x + H[0][1] * y + H[0][2]) / w, (H[1][0] * x + H[1][1] * y + H[1][2]) / w];
}
function Hinv(H) {
  // 3x3 inverse for mapping screen->pitch when needed
  const [[a,b,c],[d,e,f],[g,h,i]] = H;
  const A = e*i - f*h, B = -(d*i - f*g), C = d*h - e*g;
  const D = -(b*i - c*h), E = a*i - c*g, F = -(a*h - b*g);
  const G = b*f - c*e, H0 = -(a*f - c*d), I = a*e - b*d;
  const det = a*A + b*B + c*C || 1;
  return [[A/det, D/det, G/det], [B/det, E/det, H0/det], [C/det, F/det, I/det]];
}
function pitchQuad(H, x0, y0, x1, y1, T = (x, y) => [x, y]) {
  return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(p => {
    const q = Hap(H, p[0], p[1]);
    return T(q[0], q[1]);
  });
}
function pitchLineSamples(H, p0, p1, n = 12, T = (x, y) => [x, y]) {
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const u = i / n;
    const q = Hap(H, lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u));
    pts.push(T(q[0], q[1]));
  }
  return pts;
}

// —— Unified Stage Transform (1920x1080 Source -> Any Stage Viewport) ——
function makeStageT(st, panX, punch = 1, srcY0 = 0, srcH = 1080) {
  const scale = st.h / srcH;
  const cx = st.x + st.w / 2, cy = st.y + st.h / 2;
  return (sx, sy) => {
    const bx = cx + (sx - panX) * scale;
    const by = st.y + (sy - srcY0) * scale;
    return [cx + (bx - cx) * punch, cy + (by - cy) * punch];
  };
}

// —— Path Helpers ——
function wob(pts, amp, seed) {
  return pts.map((p, i) => {
    if (i === 0 || i === pts.length - 1) return p;
    const n = (hash(seed + i * 3.1) - .5) * 2 * amp;
    return [p[0] + n, p[1] + n * .6];
  });
}
function bez(a, c, b, n = 28) {
  const o = [];
  for (let i = 0; i <= n; i++) {
    const u = i / n;
    o.push([(1-u)*(1-u)*a[0] + 2*(1-u)*u*c[0] + u*u*b[0], (1-u)*(1-u)*a[1] + 2*(1-u)*u*c[1] + u*u*b[1]]);
  }
  return o;
}
function plen(pts) { let L = 0; for (let i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i-1][0], pts[i][1] - pts[i-1][1]); return L; }
function partial(pts, k) {
  const L = plen(pts) * clamp(k), o = [pts[0]]; let acc = 0;
  for (let i = 1; i < pts.length; i++) {
    const d = Math.hypot(pts[i][0] - pts[i-1][0], pts[i][1] - pts[i-1][1]);
    if (acc + d >= L) { const u = (L - acc) / (d || 1); o.push([lerp(pts[i-1][0], pts[i][0], u), lerp(pts[i-1][1], pts[i][1], u)]); return o; }
    acc += d; o.push(pts[i]);
  }
  return o;
}
function tracePath(X, pts) {
  X.beginPath(); X.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) X.lineTo(pts[i][0], pts[i][1]);
}

// —— Tactical Primitives ——
function marker(X, pts, k, col, w = 9, o = {}) {
  if (k <= 0) return;
  const p = partial(pts, k); if (p.length < 2) return;
  X.save(); X.lineCap = 'round'; X.lineJoin = 'round';
  if (o.dash) X.setLineDash(o.dash);
  tracePath(X, p); X.strokeStyle = 'rgba(0,0,0,0.55)'; X.lineWidth = w + 6; X.stroke();
  X.shadowColor = col; X.shadowBlur = 18; tracePath(X, p); X.strokeStyle = col; X.lineWidth = w; X.stroke();
  X.shadowBlur = 0; tracePath(X, p); X.strokeStyle = 'rgba(255,255,255,0.55)'; X.lineWidth = Math.max(2, w * .28); X.stroke();
  X.setLineDash([]);
  if (o.arrow && k > .9) {
    const a = p[p.length - 1], b = p[Math.max(0, p.length - 4)];
    const ang = Math.atan2(a[1] - b[1], a[0] - b[0]);
    const s = w * 3.1 * eo(seg(k, .9, 1));
    X.translate(a[0], a[1]); X.rotate(ang);
    X.beginPath(); X.moveTo(s * .4, 0); X.lineTo(-s, -s * .62); X.lineTo(-s * .62, 0); X.lineTo(-s, s * .62); X.closePath();
    X.strokeStyle = 'rgba(0,0,0,0.55)'; X.lineWidth = 6; X.stroke();
    X.shadowColor = col; X.shadowBlur = 16; X.fillStyle = col; X.fill();
  }
  X.restore();
}

// Foot-locked ground ring (ry = 0.36 * r)
function ring(X, x, y, r, col, k = 1, t = 0, o = {}) {
  if (k <= 0) return;
  const ry = r * .36;
  X.save();
  if (o.beam) {
    const g = X.createLinearGradient(x, y - r * 3.2, x, y);
    g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(1, col + '55');
    X.globalAlpha = k * .9; X.fillStyle = g;
    X.beginPath(); X.moveTo(x - r * .55, y - r * 3.2); X.lineTo(x + r * .55, y - r * 3.2); X.lineTo(x + r, y); X.lineTo(x - r, y); X.closePath(); X.fill();
    X.globalAlpha = 1;
  }
  X.beginPath(); X.ellipse(x, y, r * eo(k), ry * eo(k), 0, 0, Math.PI * 2); X.fillStyle = col + '30'; X.fill();
  X.lineWidth = 10; X.strokeStyle = 'rgba(0,0,0,0.5)';
  X.beginPath(); X.ellipse(x, y, r, ry, 0, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * eo(k)); X.stroke();
  X.shadowColor = col; X.shadowBlur = 16; X.lineWidth = 5.5; X.strokeStyle = col; X.stroke(); X.shadowBlur = 0;
  X.setLineDash([14, 12]); X.lineDashOffset = -t * 60; X.lineWidth = 3; X.globalAlpha = .85 * k;
  X.beginPath(); X.ellipse(x, y, r * 1.32, ry * 1.32, 0, 0, Math.PI * 2); X.stroke();
  X.restore();
}

function patch(X, pts, k, col = COL.space) {
  if (k <= 0) return;
  X.save(); X.globalAlpha = eo(k);
  tracePath(X, pts); X.closePath();
  X.fillStyle = 'rgba(255,59,48,0.36)'; X.fill();
  X.setLineDash([14, 10]); X.strokeStyle = col; X.lineWidth = 4; X.stroke();
  X.restore();
}

// Vision Cone: shows where a player is looking / scanning
function visionCone(X, x, y, angRad, spreadRad, len, col = COL.ink, k = 1) {
  if (k <= 0) return;
  const L = len * eo(k), a0 = angRad - spreadRad / 2, a1 = angRad + spreadRad / 2;
  X.save();
  const g = X.createRadialGradient(x, y, 8, x, y, L);
  g.addColorStop(0, col + '66'); g.addColorStop(1, col + '00');
  X.fillStyle = g;
  X.beginPath(); X.moveTo(x, y); X.arc(x, y, L, a0, a1); X.closePath(); X.fill();
  X.strokeStyle = col + 'AA'; X.lineWidth = 2.5; X.setLineDash([10, 8]);
  X.beginPath(); X.moveTo(x, y); X.lineTo(x + Math.cos(a0) * L, y + Math.sin(a0) * L);
  X.moveTo(x, y); X.lineTo(x + Math.cos(a1) * L, y + Math.sin(a1) * L); X.stroke();
  X.restore();
}

// Passing Triangle / Channel Highlight
function passTri(X, pts, col = COL.ink, k = 1) {
  if (k <= 0 || pts.length < 3) return;
  X.save(); X.globalAlpha = eo(k);
  tracePath(X, pts); X.closePath();
  X.fillStyle = col + '22'; X.fill();
  X.strokeStyle = col; X.lineWidth = 3; X.setLineDash([10, 10]); X.stroke();
  X.restore();
}

// Distance Line with Meter Badge
function distLine(X, p1, p2, label, col = COL.chalk, k = 1) {
  if (k <= 0) return;
  const kk = eo(k);
  const q2 = [lerp(p1[0], p2[0], kk), lerp(p1[1], p2[1], kk)];
  X.save();
  X.strokeStyle = 'rgba(0,0,0,0.6)'; X.lineWidth = 7; X.setLineDash([10, 8]);
  X.beginPath(); X.moveTo(p1[0], p1[1]); X.lineTo(q2[0], q2[1]); X.stroke();
  X.strokeStyle = col; X.lineWidth = 3.5;
  X.beginPath(); X.moveTo(p1[0], p1[1]); X.lineTo(q2[0], q2[1]); X.stroke();
  X.setLineDash([]);
  // End ticks
  const ang = Math.atan2(p2[1] - p1[1], p2[0] - p1[0]) + Math.PI / 2;
  for (const p of [p1, q2]) {
    X.beginPath(); X.moveTo(p[0] - Math.cos(ang)*10, p[1] - Math.sin(ang)*10);
    X.lineTo(p[0] + Math.cos(ang)*10, p[1] + Math.sin(ang)*10); X.stroke();
  }
  if (kk > 0.6 && label) {
    const mx = (p1[0] + p2[0]) / 2, my = (p1[1] + p2[1]) / 2;
    X.font = `800 italic 22px ${F_C}`;
    const tw = X.measureText(label).width + 24;
    X.globalAlpha = seg(kk, 0.6, 1);
    X.fillStyle = '#080C0E'; X.fillRect(mx - tw / 2, my - 16, tw, 32);
    X.strokeStyle = col; X.lineWidth = 2; X.strokeRect(mx - tw / 2, my - 16, tw, 32);
    X.fillStyle = col; X.textAlign = 'center'; X.textBaseline = 'middle';
    X.fillText(label, mx, my + 1);
  }
  X.restore();
}

// Compact Player Pill above/below foot ring
function playerTag(X, x, y, num, name, col = COL.ink, k = 1) {
  if (k <= 0) return;
  X.save(); X.globalAlpha = eo(k);
  const txt = num ? `#${num} ${name}` : name;
  X.font = `800 italic 22px ${F_C}`; X.letterSpacing = '1px';
  const w = X.measureText(txt).width + 26, h = 34;
  X.fillStyle = 'rgba(8,12,14,0.9)'; X.fillRect(x - w / 2, y, w, h);
  X.fillStyle = col; X.fillRect(x - w / 2, y, 5, h);
  X.fillStyle = '#fff'; X.textAlign = 'center'; X.textBaseline = 'middle';
  X.fillText(txt, x + 2, y + h / 2 + 1);
  X.restore();
}

// Auto-wrapping subtitle helper (1-2 lines max)
function wrapSubLines(X, text, maxW) {
  if (X.measureText(text).width <= maxW) return [text];
  const words = text.split(' '), mid = Math.ceil(words.length / 2);
  let best = [words.slice(0, mid).join(' '), words.slice(mid).join(' ')], bestDiff = 1e9;
  for (let i = 1; i < words.length; i++) {
    const l1 = words.slice(0, i).join(' '), l2 = words.slice(i).join(' ');
    const w1 = X.measureText(l1).width, w2 = X.measureText(l2).width;
    if (w1 <= maxW && w2 <= maxW && Math.abs(w1 - w2) < bestDiff) { bestDiff = Math.abs(w1 - w2); best = [l1, l2]; }
  }
  return best;
}

// —— Motion Tracking & Homography Tactical Extensions ——
// Returns [x, y] if frame f is inside [track.f0, track.f1], else null (prevents lingering rings)
function trackAt(track, f) {
  if (!track || f < track.f0 || f > track.f1) return null;
  const fk = String(Math.round(f));
  if (track.pts && track.pts[fk]) return track.pts[fk];
  const f0 = Math.floor(f), f1 = Math.ceil(f);
  const p0 = track.pts && track.pts[String(f0)], p1 = track.pts && track.pts[String(f1)];
  if (!p0 && !p1) return null;
  if (!p1 || f0 === f1) return p0 || p1;
  if (!p0) return p1;
  const u = f - f0;
  return [lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u)];
}

// Short fading comet trail for moving *go clips (no lingering rings)
function ballTrail(X, pts, col = COL.ink, w = 8) {
  if (!pts || pts.length < 2) return;
  X.save(); X.lineCap = 'round';
  for (let i = 1; i < pts.length; i++) {
    const a = (i / (pts.length - 1)) * 0.85;
    X.globalAlpha = a; X.strokeStyle = col; X.lineWidth = Math.max(2, w * a);
    X.beginPath(); X.moveTo(pts[i - 1][0], pts[i - 1][1]); X.lineTo(pts[i][0], pts[i][1]); X.stroke();
  }
  X.restore();
}

// Real-world pitch distance (metres) between two 1920x1080 screen points via H
function pitchDistMeters(H, p1, p2) {
  const Hi = Hinv(H);
  const m1 = Hap(Hi, p1[0], p1[1]), m2 = Hap(Hi, p2[0], p2[1]);
  return Math.hypot(m1[0] - m2[0], m1[1] - m2[1]);
}

// Perspective-locked defensive / offside line at xMeters from goal line
function offsideLine(X, H, xMeters, y0 = -20, y1 = 20, col = COL.def, k = 1, T = (x, y) => [x, y]) {
  if (k <= 0) return;
  const pts = pitchLineSamples(H, [xMeters, y0], [xMeters, y1], 14, T);
  const p = partial(pts, k); if (p.length < 2) return;
  X.save(); X.globalAlpha = 0.88 * eo(k);
  X.setLineDash([16, 10]); X.strokeStyle = 'rgba(0,0,0,0.55)'; X.lineWidth = 7;
  tracePath(X, p); X.stroke();
  X.shadowColor = col; X.shadowBlur = 12; X.strokeStyle = col; X.lineWidth = 3.5;
  tracePath(X, p); X.stroke();
  X.restore();
}

// Dynamic opaque broadcast-bug mask (tall enough to hide PL/UEFA scorebugs cleanly)
function drawTopLeftMask(X, title, clockText, isLive = false, o = {}) {
  const x = o.x ?? 64, y = o.y ?? 38, w = o.w ?? 435, h = o.h ?? 156;
  X.save();
  X.fillStyle = '#080C0E';
  X.fillRect(x, y, w, h);
  X.fillStyle = isLive ? COL.space : COL.ink;
  X.fillRect(x, y, 7, h);
  X.fillStyle = 'rgba(255,255,255,0.6)'; X.font = `600 17px ${F_C}`; X.letterSpacing = '1.8px';
  X.fillText(title, x + 22, y + 34);
  X.fillStyle = isLive ? '#fff' : COL.ink; X.font = `500 28px ${F_M}`; X.letterSpacing = '1px';
  X.fillText(clockText, x + 22, y + 96);
  X.restore();
}
