// Original sunrise paddy-field artwork, generated as an SVG. No image file needed.
let seed = 7;
const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const between = (a, b) => a + rand() * (b - a);
const pick = (list) => list[Math.floor(rand() * list.length)];
const n = (v) => v.toFixed(1);

const gradient = (id, stops) =>
  `<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">${stops
    .map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`)
    .join("")}</linearGradient>`;

const art = [];
const add = (s) => art.push(s);

add(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">`);
add(`<defs>${gradient("sky", [[0, "#12213f"], [0.35, "#4a3b6b"], [0.62, "#c4616a"], [0.82, "#f59e4b"], [1, "#fde3a0"]])}${gradient("land", [[0, "#7d8a3a"], [0.4, "#3f6231"], [1, "#0c2418"]])}${gradient("water", [[0, "#ffd98a"], [0.5, "#d97f55"], [1, "#34405c"]])}<radialGradient id="glow"><stop offset="0" stop-color="#fff7d6"/><stop offset=".18" stop-color="#ffd978" stop-opacity=".8"/><stop offset="1" stop-color="#ff9d42" stop-opacity="0"/></radialGradient></defs>`);

// Sky, stars, sun and clouds
add(`<rect width="1600" height="580" fill="url(#sky)"/>`);
for (let i = 0; i < 70; i++) {
  add(`<circle cx="${n(between(0, 1600))}" cy="${n(between(0, 190))}" r="${n(between(0.5, 1.4))}" fill="#fff" opacity="${n(between(0.2, 0.7))}"/>`);
}
add(`<circle cx="820" cy="500" r="430" fill="url(#glow)"/><circle cx="820" cy="500" r="78" fill="#fff4cc"/>`);
for (let i = 0; i < 34; i++) {
  add(`<ellipse cx="${n(between(-100, 1600))}" cy="${n(between(110, 420))}" rx="${n(between(70, 260))}" ry="${n(between(2, 9))}" fill="${pick(["#f9a77c", "#e87d7a", "#ffd09a", "#8a5a82"])}" opacity="${n(between(0.2, 0.55))}"/>`);
}

// Birds
for (const [x, y, k] of [[560, 300, 1], [605, 325, 0.7], [640, 292, 0.55], [1010, 255, 0.8], [1050, 278, 0.6]]) {
  add(`<path d="M${x - 16 * k} ${y}q${8 * k} ${-9 * k} ${16 * k} 0q${8 * k} ${-9 * k} ${16 * k} 0" fill="none" stroke="#2b2140" stroke-width="${2.4 * k}" stroke-linecap="round"/>`);
}

// Hills
for (const [base, amp, color] of [[515, 55, "#8a5272"], [545, 38, "#593d58"], [572, 18, "#2f3b3a"]]) {
  let d = "M0 1000";
  for (let x = 0; x <= 1620; x += 20) {
    const y = base - amp * (0.55 * Math.sin(x / 190 + base) + 0.3 * Math.sin(x / 71 + amp) + 0.15 * Math.sin(x / 29));
    d += `L${x} ${n(y)}`;
  }
  add(`<path d="${d}L1600 1000Z" fill="${color}"/>`);
}

// Tree line, fields and canal
for (let x = 0; x < 1600; x += 14) {
  if (x > 700 && x < 940) continue;
  add(`<circle cx="${x}" cy="${n(between(574, 583))}" r="${n(between(7, 17))}" fill="#223127"/>`);
}
add(`<rect y="585" width="1600" height="415" fill="url(#land)"/>`);
add(`<path d="M800 585L842 585C870 660 760 730 900 820C1000 890 1040 950 1060 1000L640 1000C700 920 790 870 730 810C660 740 810 660 800 585Z" fill="url(#water)"/>`);
for (let i = 0; i < 46; i++) {
  const y = 592 + i * i * 0.19;
  if (y > 990) break;
  const w = between(10, 30) + i * 2;
  const cx = y < 640 ? 822 : y < 760 ? 800 : y < 880 ? 840 : 860;
  add(`<rect x="${n(cx - w / 2 + between(-14, 14))}" y="${n(y)}" width="${n(w)}" height="2" fill="#fff0bd" opacity="${(0.7 - i * 0.012).toFixed(2)}"/>`);
}
for (const side of [-1, 1]) {
  for (let i = 1; i < 13; i++) {
    const x0 = 821 + side * (24 + i * 5);
    const x1 = 850 + side * (150 + i * i * 22);
    add(`<path d="M${x0} 592Q${(x0 + x1) / 2 + side * 40} 720 ${x1} 1000" fill="none" stroke="#d4b64a" stroke-width="${2 + i * 0.25}" opacity=".32"/>`);
  }
}

// Palm trees
for (const [x, y, h, lean] of [[150, 640, 270, 28], [215, 632, 205, -22], [1330, 636, 235, -30], [1400, 648, 300, 20], [1100, 600, 95, 10], [470, 598, 80, -8]]) {
  const tx = x + lean;
  const ty = y - h;
  add(`<path d="M${x} ${y}Q${x + lean * 0.2} ${y - h * 0.55} ${tx} ${ty}" fill="none" stroke="#14211b" stroke-width="${h * 0.035}" stroke-linecap="round"/>`);
  for (const angle of [-175, -140, -105, -70, -35, 0, 28, 152]) {
    const r = (angle * Math.PI) / 180;
    const len = h * 0.38;
    const ex = tx + Math.cos(r) * len;
    const ey = ty + Math.sin(r) * len * 0.7 + len * 0.28;
    const mx = tx + Math.cos(r) * len * 0.55;
    const my = ty + Math.sin(r) * len * 0.8 - len * 0.12;
    add(`<path d="M${tx} ${ty}Q${n(mx)} ${n(my)} ${n(ex)} ${n(ey)}Q${n(mx)} ${n(my + len * 0.22)} ${tx} ${ty}Z" fill="#14211b"/>`);
  }
}

// Thatched hut with a lit doorway
add(`<g fill="#17241c"><path d="M1170 606L1222 560L1280 606Z"/><rect x="1184" y="602" width="82" height="38"/></g><rect x="1214" y="614" width="14" height="22" fill="#ffc45e"/>`);

// Foreground paddy
const layers = [
  { count: 520, y: [850, 920], h: [35, 80], gap: 0.97, colors: ["#8f8a2f", "#6f7a2c"] },
  { count: 620, y: [930, 1015], h: [70, 170], gap: 0.85, colors: ["#d9a62e", "#b98a22", "#6d7d2a", "#f0c552"] },
];
layers.forEach((layer, depth) => {
  for (let i = 0; i < layer.count; i++) {
    const x = Math.round(between(-20, 1620));
    const y = Math.round(between(...layer.y));
    if (x > 660 && x < 1050 && rand() < layer.gap) continue;
    const h = Math.round(between(...layer.h));
    const bend = Math.round(between(-38, 38));
    add(`<path d="M${x} ${y}q${n(bend * 0.2)} ${n(-h * 0.7)} ${bend} ${-h}" fill="none" stroke="${pick(layer.colors)}" stroke-width="${1.6 + depth}" stroke-linecap="round"/>`);
    if (rand() < 0.4) {
      add(`<ellipse cx="${x + bend}" cy="${y - h + 7}" rx="${2.5 + depth}" ry="${8 + 4 * depth}" fill="#f5cd5f" transform="rotate(${bend} ${x + bend} ${y - h + 7})"/>`);
    }
  }
});

add("</svg>");

export default `data:image/svg+xml,${encodeURIComponent(art.join(""))}`;