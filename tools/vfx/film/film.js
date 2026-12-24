// Skill effect film, step 2 (README.md), runs in headless Chromium: draws a recording of dump.luau with WebGL2.
// Particles are simulated here like Roblox (emission shapes, spread, drag, acceleration, curves, flipbooks); beams,
// trails, ground images, parts and lights come ready from the recording. One HDR linear frame, additive share by
// LightEmission, a light bloom, clipping to white at the end like the game.
"use strict";

const DEG = Math.PI / 180;
const LAYER = 512; // every texture is drawn into one layer of this size
let gl, W, H, screen, screen2d;
let layers = {}; // file -> layer
let P = {}; // programs
let mesh = {};
let target, bloomA, bloomB;

// Small maths ---------------------------------------------------------------------------------------------------
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const mix = (a, b, t) => a + (b - a) * t;
const lin = (c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
const lin3 = (c) => [lin(c[0]), lin(c[1]), lin(c[2])];
const hex = (h) => [1, 3, 5].map((i) => lin(parseInt(h.slice(i, i + 2), 16) / 255));
// CFrame components: x y z, r00 r01 r02, r10 r11 r12, r20 r21 r22
const vecToWorld = (c, v) => [c[3] * v[0] + c[4] * v[1] + c[5] * v[2], c[6] * v[0] + c[7] * v[1] + c[8] * v[2], c[9] * v[0] + c[10] * v[1] + c[11] * v[2]];
const pointToWorld = (c, v) => add([c[0], c[1], c[2]], vecToWorld(c, v));
const cfMul = (a, b) => {
  const p = pointToWorld(a, b);
  const x = vecToWorld(a, [b[3], b[6], b[9]]), y = vecToWorld(a, [b[4], b[7], b[10]]), z = vecToWorld(a, [b[5], b[8], b[11]]);
  return [p[0], p[1], p[2], x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]];
};
const cfLerp = (a, b, t) => a.map((v, i) => mix(v, b[i], t)); // close enough between two frames
function rng(seed) {
  let s = seed >>> 0 || 1;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}
// A number curve [[t, v, envelope]...] at u, `e` (-1..1) the particle's own place in the envelope
function curve(k, u, e = 0) {
  if (u <= k[0][0]) return k[0][1] + e * k[0][2];
  for (let i = 1; i < k.length; i++) {
    if (u <= k[i][0]) {
      const a = k[i - 1], b = k[i], t = (u - a[0]) / Math.max(1e-6, b[0] - a[0]);
      return mix(a[1], b[1], t) + e * mix(a[2], b[2], t);
    }
  }
  const z = k[k.length - 1];
  return z[1] + e * z[2];
}
// A colour curve [[t, r, g, b]...] at u, linear light
function colorAt(k, u) {
  let c = k[k.length - 1].slice(1);
  if (u <= k[0][0]) c = k[0].slice(1);
  else for (let i = 1; i < k.length; i++) if (u <= k[i][0]) {
    const a = k[i - 1], b = k[i], t = (u - a[0]) / Math.max(1e-6, b[0] - a[0]);
    c = [mix(a[1], b[1], t), mix(a[2], b[2], t), mix(a[3], b[3], t)];
    break;
  }
  return lin3(c);
}
function perspective(fov, aspect, near, far) {
  const f = 1 / Math.tan((fov * DEG) / 2), nf = 1 / (near - far);
  return [f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0];
}
function camera(eye, at, fov, aspect) {
  const f = norm(sub(at, eye)), r = norm(cross(f, [0, 1, 0])), u = cross(r, f);
  const v = [r[0], u[0], -f[0], 0, r[1], u[1], -f[1], 0, r[2], u[2], -f[2], 0, -dot(r, eye), -dot(u, eye), dot(f, eye), 1];
  const p = perspective(fov, aspect, 0.5, 600), m = new Array(16).fill(0);
  for (let c = 0; c < 4; c++) for (let i = 0; i < 4; i++) for (let k = 0; k < 4; k++) m[c * 4 + i] += p[k * 4 + i] * v[c * 4 + k];
  return { vp: new Float32Array(m), eye, right: r, up: u, look: f };
}

// GL set-up -------------------------------------------------------------------------------------------------------
function program(vs, fs) {
  const p = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(type);
    gl.shaderSource(s, "#version 300 es\nprecision highp float;\nprecision highp sampler2DArray;\n" + src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) + src.slice(0, 200));
    gl.attachShader(p, s);
  }
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i).name; u[a.replace("[0]", "")] = gl.getUniformLocation(p, a); }
  return { p, u };
}

const LIGHTING = `
uniform vec3 sunDir, sunColor, ambient, skyColor; uniform vec4 lightPos[8]; uniform vec4 lightCol[8]; uniform int lights;
vec3 lit(vec3 albedo, vec3 n, vec3 p) {
  vec3 l = ambient * (0.75 + 0.25 * n.y) + sunColor * max(0.0, dot(n, sunDir));
  for (int i = 0; i < lights; i++) {
    vec3 d = lightPos[i].xyz - p; float r = length(d); float k = max(0.0, 1.0 - r / lightPos[i].w);
    l += lightCol[i].rgb * k * k * (0.35 + 0.65 * max(0.0, dot(n, d / max(r, 0.01))));
  }
  return albedo * l;
}`;

function setupGl(w, h) {
  W = w; H = h;
  const canvas = document.createElement("canvas");
  canvas.width = W; canvas.height = H;
  gl = canvas.getContext("webgl2", { antialias: false, alpha: false, preserveDrawingBuffer: true });
  if (!gl) throw new Error("no WebGL2");
  if (!gl.getExtension("EXT_color_buffer_float")) throw new Error("no float targets");
  gl.getExtension("OES_texture_float_linear");
  screen = canvas;
  P.solid = program(`
layout(location=0) in vec3 n; layout(location=1) in vec3 s; layout(location=2) in vec3 q;
uniform mat4 vp; uniform vec3 pos; uniform mat3 rot; uniform vec3 half_; uniform float r; uniform int shape; uniform vec3 flat_;
out vec3 vn; out vec3 vp_;
void main() {
  vec3 p; vec3 nn = n;
  if (shape == 0) p = s * (half_ - vec3(r)) + n * r;        // a block with rounded edges
  else if (shape == 1) { p = n * half_; nn = n / half_; }     // a ball / ellipsoid
  else p = q * half_;                                           // cylinder, wedge
  vp_ = pos + rot * p; vn = normalize(rot * nn);
  if (flat_.y > 0.0) { vp_ -= flat_ * (vp_.y / flat_.y); vp_.y = 0.02; } // the shadow on the floor
  gl_Position = vp * vec4(vp_, 1.0);
}`, LIGHTING + `
in vec3 vn; in vec3 vp_; out vec4 o; uniform vec4 color; uniform int mode; uniform vec3 eye;
void main() {
  vec3 n = normalize(vn);
  if (mode == 0) o = vec4(lit(color.rgb, n, vp_), 1.0) * color.a;
  else if (mode == 1) o = vec4(color.rgb * 1.15, 1.0) * color.a;       // Neon
  else if (mode == 2) { float f = pow(1.0 - abs(dot(n, normalize(eye - vp_))), 2.5); o = vec4(color.rgb * 1.2, 0.35) * f * color.a; } // ForceField
  else o = vec4(0.0, 0.0, 0.0, color.a);                               // shadow
}`);
  P.ground = program(`
layout(location=0) in vec2 a; uniform mat4 vp; out vec3 p; void main(){ p = vec3(a.x, 0.0, a.y) * 300.0; gl_Position = vp * vec4(p, 1.0); }`, LIGHTING + `
in vec3 p; out vec4 o; uniform vec3 eye; uniform vec3 gA, gB;
float h(vec2 v){ return fract(sin(dot(v, vec2(127.1, 311.7))) * 43758.5453); }
float n2(vec2 v){ vec2 i = floor(v), f = fract(v); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
void main(){
  float far = length(p - eye);
  float k = 0.55 * n2(p.xz * 0.22) + 0.3 * n2(p.xz * 0.9) + 0.15 * n2(p.xz * 4.0) * exp(-far * 0.02);
  vec3 c = mix(gA, gB, smoothstep(0.3, 0.75, k));
  vec2 g = abs(fract(p.xz / 8.0 + 0.5) - 0.5) * 8.0; // a faint line every 8 studs: a scale to read sizes by
  float line = (1.0 - smoothstep(0.03, 0.09 + far * 0.0015, min(g.x, g.y))) * 0.10;
  c *= 1.0 - line;
  o = vec4(mix(lit(c, vec3(0,1,0), p), skyColor, smoothstep(60.0, 220.0, far)), 1.0);
}`);
  P.fx = program(`
layout(location=0) in vec3 p; layout(location=1) in vec3 uvl; layout(location=2) in vec4 c; layout(location=3) in float cut;
uniform mat4 vp; out vec3 t; out vec4 col; out float cu; void main(){ t = uvl; col = c; cu = cut; gl_Position = vp * vec4(p, 1.0); }`, `
in vec3 t; in vec4 col; in float cu; out vec4 o; uniform sampler2DArray tex;
// col.rgb: tint * brightness * light, col.a: opacity, cu: how much of the background it covers (1 - LightEmission)
void main(){ vec4 s = t.z < 0.0 ? vec4(1.0) : texture(tex, t); float a = s.a * col.a; vec3 rgb = s.a > 0.001 ? pow(s.rgb / s.a, vec3(2.2)) : vec3(0.0);
  o = vec4(rgb * col.rgb * a, a * cu); }`);
  const quad = `layout(location=0) in vec2 a; out vec2 uv; void main(){ uv = a * 0.5 + 0.5; gl_Position = vec4(a, 0.0, 1.0); }`;
  P.bright = program(quad, `in vec2 uv; out vec4 o; uniform sampler2D src; uniform float cut; uniform vec2 px;
void main(){ vec3 c = vec3(0.0); for (int x=-1;x<=1;x+=2) for (int y=-1;y<=1;y+=2) c += min(texture(src, uv + px*vec2(x,y)).rgb, vec3(6.0)); c *= 0.25;
  o = vec4(max(c - cut, 0.0), 1.0); }`);
  P.blur = program(quad, `in vec2 uv; out vec4 o; uniform sampler2D src; uniform vec2 px;
void main(){ vec3 c = vec3(0.0); float w = 0.0; for (int i=-6;i<=6;i++){ float k = exp(-float(i*i)/12.0); c += texture(src, uv + px*float(i)).rgb*k; w += k; } o = vec4(c/w, 1.0); }`);
  P.final = program(quad, `in vec2 uv; out vec4 o; uniform sampler2D src, glow; uniform float k;
void main(){ vec3 c = texture(src, uv).rgb + texture(glow, uv).rgb * k; c = clamp(c, 0.0, 1.0);
  o = vec4(mix(c * 12.92, 1.055 * pow(c, vec3(1.0/2.4)) - 0.055, step(0.0031308, c)), 1.0); }`);

  mesh.block = solidMesh(roundCube());
  mesh.cylinder = solidMesh(cylinder());
  mesh.wedge = solidMesh(wedge());
  mesh.quad = bufferOf(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), [[0, 2, 0]], 8);
  mesh.fx = { vao: gl.createVertexArray(), buf: gl.createBuffer() };
  gl.bindVertexArray(mesh.fx.vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, mesh.fx.buf);
  [[0, 3, 0], [1, 3, 12], [2, 4, 24], [3, 1, 40]].forEach(([i, n, o]) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 44, o); });

  const samples = Math.min(4, gl.getParameter(gl.MAX_SAMPLES));
  target = { ms: gl.createFramebuffer(), one: colorTarget(W, H) };
  gl.bindFramebuffer(gl.FRAMEBUFFER, target.ms);
  const color = gl.createRenderbuffer();
  gl.bindRenderbuffer(gl.RENDERBUFFER, color);
  gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.RGBA16F, W, H);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, color);
  const depth = gl.createRenderbuffer();
  gl.bindRenderbuffer(gl.RENDERBUFFER, depth);
  gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.DEPTH24_STENCIL8, W, H);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_STENCIL_ATTACHMENT, gl.RENDERBUFFER, depth);
  bloomA = colorTarget(W >> 2, H >> 2);
  bloomB = colorTarget(W >> 2, H >> 2);
}

function colorTarget(w, h) {
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA16F, w, h);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const fb = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  return { fb, tex, w, h };
}
function bufferOf(data, attributes, stride) {
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const b = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, b);
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
  for (const [i, n, o] of attributes) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, stride, o); }
  return { vao, n: data.length / (stride / 4) };
}
const solidMesh = (list) => bufferOf(new Float32Array(list), [[0, 3, 0], [1, 3, 12], [2, 3, 24]], 36);

function roundCube() {
  const out = [], steps = [[-1, -1], [-0.55, -1], [-0.001, -1], [0.001, 1], [0.55, 1], [1, 1]];
  for (let axis = 0; axis < 3; axis++) for (const side of [-1, 1]) {
    const at = (i, j) => {
      const c = [0, 0, 0], s = [0, 0, 0], a = (axis + 1) % 3, b = (axis + 2) % 3;
      c[axis] = side; s[axis] = side; c[a] = steps[i][0]; s[a] = steps[i][1]; c[b] = steps[j][0]; s[b] = steps[j][1];
      return [...norm(c), ...s, 0, 0, 0];
    };
    for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) {
      const q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)];
      for (const k of side > 0 ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2]) out.push(...q[k]);
    }
  }
  return out;
}
function cylinder() { // along X, like Roblox
  const out = [], N = 28;
  for (let i = 0; i < N; i++) {
    const a = (i / N) * 2 * Math.PI, b = ((i + 1) / N) * 2 * Math.PI, A = [Math.cos(a), Math.sin(a)], B = [Math.cos(b), Math.sin(b)];
    const v = (x, p, n) => out.push(...n, 0, 0, 0, x, p[0], p[1]);
    const nA = [0, ...A], nB = [0, ...B];
    v(-1, A, nA); v(1, A, nA); v(1, B, nB); v(-1, A, nA); v(1, B, nB); v(-1, B, nB);
    v(1, [0, 0], [1, 0, 0]); v(1, A, [1, 0, 0]); v(1, B, [1, 0, 0]);
    v(-1, [0, 0], [-1, 0, 0]); v(-1, B, [-1, 0, 0]); v(-1, A, [-1, 0, 0]);
  }
  return out;
}
function wedge() {
  const out = [], v = [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1], [-1, 1, 1], [1, 1, 1]];
  for (const f of [[0, 1, 2, 3], [3, 2, 5, 4], [0, 4, 5, 1], [0, 3, 4], [1, 5, 2]]) {
    const n = norm(cross(sub(v[f[1]], v[f[0]]), sub(v[f[2]], v[f[0]])));
    for (let i = 1; i + 1 < f.length; i++) for (const k of [0, i, i + 1]) out.push(...n, 0, 0, 0, ...v[f[k]]);
  }
  return out;
}

// All textures as layers of one array: particles of every texture sort and draw together
const images = {}; // the plain pictures, for the window's 2D sprites
async function loadTextures(list) {
  const names = Object.keys(list);
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D_ARRAY, tex);
  gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 10, gl.RGBA8, LAYER, LAYER, names.length + 1);
  const c = document.createElement("canvas");
  c.width = c.height = LAYER;
  const g = c.getContext("2d", { willReadFrequently: true });
  g.imageSmoothingQuality = "high";
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  const put = (i) => gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, LAYER, LAYER, 1, gl.RGBA, gl.UNSIGNED_BYTE, c);
  for (let i = 0; i < names.length; i++) {
    const img = new Image();
    img.src = list[names[i]];
    await img.decode();
    g.clearRect(0, 0, LAYER, LAYER);
    g.drawImage(img, 0, 0, LAYER, LAYER);
    put(i);
    layers[names[i]] = i;
    images[names[i]] = img;
  }
  // Roblox's default particle: a small soft sparkle
  g.clearRect(0, 0, LAYER, LAYER);
  const r = g.createRadialGradient(256, 256, 0, 256, 256, 250);
  r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.18, "rgba(255,255,255,.75)"); r.addColorStop(0.5, "rgba(255,255,255,.12)"); r.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = r; g.fillRect(0, 0, LAYER, LAYER);
  put(names.length);
  layers["@sparkle"] = names.length;
  gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  layers.tex = tex;
}

// Particles ----------------------------------------------------------------------------------------------------------
const NORMALS = { Top: [0, 1, 0], Bottom: [0, -1, 0], Front: [0, 0, -1], Back: [0, 0, 1], Right: [1, 0, 0], Left: [-1, 0, 0] };

function spreadDir(d, sx, sy, rand) {
  const up = Math.abs(d[1]) > 0.9 ? [0, 0, 1] : [0, 1, 0], a = norm(cross(up, d)), b = cross(d, a);
  const turn = (v, k, w) => { const c = Math.cos(w), s = Math.sin(w), q = cross(k, v), m = dot(k, v) * (1 - c); return [v[0] * c + q[0] * s + k[0] * m, v[1] * c + q[1] * s + k[1] * m, v[2] * c + q[2] * s + k[2] * m]; };
  return turn(turn(d, a, (rand() * 2 - 1) * sx * DEG), b, (rand() * 2 - 1) * sy * DEG);
}

function spawn(e, style, cf, size, t, rand) {
  const h = mul(size, 0.5), r3 = () => rand() * 2 - 1, axis = NORMALS[style.dir];
  let p, d = axis;
  if (style.shape === "Sphere") {
    const z = r3(), a = rand() * 2 * Math.PI, q = Math.sqrt(1 - z * z), u = [q * Math.cos(a), z, q * Math.sin(a)];
    const k = style.surface ? 1 : Math.cbrt(rand());
    p = [u[0] * h[0] * k, u[1] * h[1] * k, u[2] * h[2] * k];
    d = u;
  } else if (style.shape === "Cylinder" || style.shape === "Disc") {
    const a = rand() * 2 * Math.PI, k = style.surface ? 1 : Math.sqrt(rand());
    const along = Math.abs(axis[1]) > 0.5 ? 1 : Math.abs(axis[0]) > 0.5 ? 0 : 2, A = (along + 1) % 3, B = (along + 2) % 3;
    p = [0, 0, 0];
    p[A] = Math.cos(a) * k * h[A]; p[B] = Math.sin(a) * k * h[B];
    if (style.shape === "Cylinder") { p[along] = r3() * h[along]; d = [0, 0, 0]; d[A] = Math.cos(a); d[B] = Math.sin(a); }
  } else {
    p = [r3() * h[0], r3() * h[1], r3() * h[2]];
    if (style.surface) { const k = Math.floor(rand() * 3); p[k] = Math.sign(p[k] || 1) * h[k]; }
  }
  if (style.inout === "Inward" || (style.inout === "InAndOut" && rand() < 0.5)) d = mul(d, -1);
  d = spreadDir(d, style.spread[0], style.spread[1], rand);
  const speed = mix(style.speed[0], style.speed[1], rand());
  const o = { e, s: style, t, life: Math.max(0.001, mix(style.life[0], style.life[1], rand())), env: r3(), env2: r3(), rot: mix(style.rot[0], style.rot[1], rand()), spin: mix(style.spin[0], style.spin[1], rand()), fr: rand(), fps: mix(style.fps[0], style.fps[1], rand()) };
  o.v = mul(d, speed);
  o.p = p;
  if (!style.locked) { o.p = pointToWorld(cf, p); o.v = vecToWorld(cf, o.v); o.d = norm(vecToWorld(cf, d)); }
  else o.cf = cf;
  return o;
}

function advance(q, dt) {
  const s = q.s, n = Math.max(1, Math.ceil(dt / 0.0171)), h = dt / n, k = Math.pow(2, -s.drag * h);
  for (let i = 0; i < n; i++) {
    q.v[0] = q.v[0] * k + s.accel[0] * h; q.v[1] = q.v[1] * k + s.accel[1] * h; q.v[2] = q.v[2] * k + s.accel[2] * h;
    q.p[0] += q.v[0] * h; q.p[1] += q.v[1] * h; q.p[2] += q.v[2] * h;
  }
}

// The state of every particle at every film frame
function simulate(rec) {
  const rand = rng(1234567), live = [], frames = [], dt = 1 / rec.fps;
  const styles = rec.styles, carry = {}, lastCf = {};
  let ie = 0, ic = 0, peak = 0, peakAt = 0, cut = 0, emitted = 0;
  for (const f of rec.frames) {
    const t = f.t, before = t - dt;
    for (const q of live) advance(q, dt);
    const born = (q, at) => { emitted++; advance(q, Math.max(0, t - at)); live.push(q); };
    // bursts and clears in the order they happened
    while ((rec.emits[ie] && rec.emits[ie].t <= t + 1e-4) || (rec.clears[ic] && rec.clears[ic].t <= t + 1e-4)) {
      const a = rec.emits[ie], b = rec.clears[ic];
      if (a && a.t <= t + 1e-4 && (!b || ie < b.n)) { // b.n: the bursts before the clear
        ie++;
        for (let i = 0; i < a.n; i++) born(spawn(a.e, styles[a.s], a.cf, a.size, a.t, rand), a.t);
      } else {
        ic++;
        for (let i = live.length - 1; i >= 0; i--) if (live[i].e === b.e) {
          const q = live[i], u = (b.t - q.t) / q.life;
          if (u < 0.85 && curve(q.s.alpha, u) < 0.8) cut++;
          live.splice(i, 1);
        }
      }
    }
    const seen = {};
    for (const s of f.streams) {
      const from = lastCf[s.e] || s.cf, style = styles[s.s];
      seen[s.e] = s.cf;
      let n = (carry[s.e] || 0) + s.r * dt;
      carry[s.e] = n - Math.floor(n);
      for (n = Math.floor(n); n > 0; n--) { const k = rand(), at = before + dt * k; born(spawn(s.e, style, cfLerp(from, s.cf, k), s.size, at, rand), at); }
    }
    for (const e in lastCf) if (!seen[e]) { delete lastCf[e]; delete carry[e]; }
    Object.assign(lastCf, seen);
    for (let i = live.length - 1; i >= 0; i--) if (t - live[i].t >= live[i].life) live.splice(i, 1);
    const locks = {};
    for (const l of f.locks) locks[l.e] = l.cf;
    if (live.length > peak) { peak = live.length; peakAt = t; }
    frames.push(live.map((q) => {
      const cf = q.s.locked ? locks[q.e] || q.cf : null;
      if (cf) q.cf = cf;
      return { q, u: (t - q.t) / q.life, age: t - q.t, p: cf ? pointToWorld(cf, q.p) : q.p.slice(), v: cf ? vecToWorld(cf, q.v) : q.v.slice() };
    }));
  }
  return { frames, peak, peakAt, cut, emitted };
}

// One view ------------------------------------------------------------------------------------------------------------
const TIMES = {
  day: { sun: [0.45, 0.78, 0.35], sunColor: [0.95, 0.88, 0.74], ambient: [0.36, 0.4, 0.46], sky: [0.42, 0.6, 0.82], gA: "#5E7A3E", gB: "#86A05A", bloom: 0.45, cut: 1.15 },
  night: { sun: [-0.4, 0.7, -0.5], sunColor: [0.1, 0.13, 0.22], ambient: [0.09, 0.115, 0.19], sky: [0.05, 0.07, 0.13], gA: "#5A7050", gB: "#7C8E68", bloom: 0.55, cut: 0.9 },
};
let look = TIMES.day;
const ROCKS = [[-9, -13, 1.6], [10.5, -8, 1.1], [-13, 3, 1.3], [13, 6, 0.8], [-6, -24, 2.2], [16, -20, 2.6], [-20, -14, 3], [24, -6, 2.2], [-27, 6, 2.6]];

function lightUniforms(u, lights) {
  gl.uniform3fv(u.sunDir, norm(look.sun)); gl.uniform3fv(u.sunColor, look.sunColor); gl.uniform3fv(u.ambient, look.ambient);
  if (u.skyColor) gl.uniform3fv(u.skyColor, look.sky);
  gl.uniform1i(u.lights, lights.length);
  if (lights.length) {
    gl.uniform4fv(u.lightPos, lights.flatMap((l) => [...l.p, Math.max(0.5, l.r)]));
    gl.uniform4fv(u.lightCol, lights.flatMap((l) => [...mul(lin3(l.c), l.b * 0.6), 1]));
  }
}

function drawSolid(shape, cf, size, color, alpha, mode, flat) {
  const u = P.solid.u;
  gl.uniform3f(u.pos, cf[0], cf[1], cf[2]);
  gl.uniformMatrix3fv(u.rot, false, [cf[3], cf[6], cf[9], cf[4], cf[7], cf[10], cf[5], cf[8], cf[11]]);
  gl.uniform3f(u.half_, size[0] / 2, size[1] / 2, size[2] / 2);
  gl.uniform4f(u.color, color[0], color[1], color[2], alpha);
  gl.uniform1i(u.mode, mode);
  gl.uniform3fv(u.flat_, flat || [0, 0, 0]);
  const m = shape === "Cylinder" ? mesh.cylinder : shape === "Wedge" ? mesh.wedge : mesh.block;
  gl.uniform1i(u.shape, shape === "Cylinder" || shape === "Wedge" ? 2 : shape === "Ball" ? 1 : 0);
  gl.uniform1f(u.r, shape === "Figure" ? Math.min(0.2, Math.min(...size) * 0.3) : Math.min(...size) * 0.12);
  gl.bindVertexArray(m.vao);
  gl.drawArrays(gl.TRIANGLES, 0, m.n);
}

let verts = new Float32Array(44 * 6000);
let vn = 0;
function vertex(p, u, v, layer, c, a, cut) {
  if ((vn + 1) * 11 > verts.length) { const b = new Float32Array(verts.length * 2); b.set(verts); verts = b; }
  verts.set([p[0], p[1], p[2], u, v, layer, c[0], c[1], c[2], a, cut], vn * 11);
  vn++;
}
function quadOf(q) { // corners: 0 top-left, 1 top-right, 2 bottom-right, 3 bottom-left with uv, colour and alpha per corner
  for (const i of [0, 1, 2, 0, 2, 3]) vertex(q.p[i], q.uv[i][0], q.uv[i][1], q.l, q.c[i] || q.c[0], q.a[i], q.cut);
}

const lightOn = (li) => { // what the scene's light leaves of a colour (LightInfluence)
  const m = add(look.ambient, mul(look.sunColor, 0.55));
  return [mix(1, m[0], li), mix(1, m[1], li), mix(1, m[2], li)];
};

function particleQuads(list, cam, out) {
  for (const o of list) {
    const q = o.q, s = q.s, size = Math.max(0, curve(s.size, o.u, q.env)), alpha = 1 - Math.min(1, Math.max(0, curve(s.alpha, o.u, q.env2)));
    if (size < 0.004 || alpha < 0.004) continue;
    const toCam = norm(sub(cam.eye, o.p));
    let right = cam.right, up = cam.up;
    const vel = len(o.v) > 0.01 ? norm(o.v) : q.d || [0, 1, 0];
    if (s.orient === "VelocityParallel") {
      up = vel;
      const side = cross(up, toCam);
      right = len(side) > 0.05 ? norm(side) : cam.right;
    } else if (s.orient === "VelocityPerpendicular") {
      right = norm(cross(Math.abs(vel[1]) > 0.95 ? [1, 0, 0] : [0, 1, 0], vel));
      up = cross(vel, right);
    } else if (s.orient === "FacingCameraWorldUp") {
      up = [0, 1, 0]; right = norm(cross(up, toCam));
    }
    const a = (q.rot + q.spin * o.age) * DEG;
    if (a) { const c = Math.cos(a), n = Math.sin(a), r = add(mul(right, c), mul(up, n)); up = add(mul(right, -n), mul(up, c)); right = r; }
    // Squash: above 0 flattens (wide and low), below 0 stretches along the particle's up axis
    const sq = curve(s.squash, o.u), k = sq >= 0 ? 1 + sq : 1 / (1 - sq);
    const R = mul(right, (size / 2) * k), U = mul(up, size / 2 / k);
    const c = s.z ? add(o.p, mul(toCam, s.z)) : o.p;
    let u0 = 0.004, v0 = 0.004, u1 = 0.996, v1 = 0.996;
    if (s.grid) {
      const n = s.grid * s.grid;
      let f = s.mode === "OneShot" ? o.u * n : s.mode === "Random" ? q.fr * n : o.age * q.fps + (s.startRandom ? q.fr * n : 0);
      if (s.mode === "PingPong") { f = f % (2 * n); if (f >= n) f = 2 * n - 1 - f; }
      f = Math.floor(f) % n;
      const w = 1 / s.grid;
      u0 = (f % s.grid) * w + 0.003; v0 = Math.floor(f / s.grid) * w + 0.003; u1 = u0 + w - 0.006; v1 = v0 + w - 0.006;
    }
    const li = lightOn(s.li), col = colorAt(s.color, o.u);
    out.push({
      z: dot(sub(c, cam.eye), cam.look), l: layers[s.tex] ?? layers["@sparkle"], cut: 1 - s.le, a: [alpha, alpha, alpha, alpha],
      c: [[col[0] * li[0] * s.bright, col[1] * li[1] * s.bright, col[2] * li[2] * s.bright]],
      p: [add(sub(c, R), U), add(add(c, R), U), sub(add(c, R), U), sub(sub(c, R), U)], uv: [[u0, v0], [u1, v0], [u1, v1], [u0, v1]],
    });
  }
}

// A band through points [{p, w (half width vector), x (0..1 along), s (length so far)}]
function bandQuads(points, b, cam, out, uOf) {
  const li = lightOn(b.li), layer = b.tex === "" ? -1 : layers[b.tex] ?? -1;
  let last = null;
  for (const o of points) {
    const col = colorAt(b.color, o.x), a = 1 - Math.min(1, Math.max(0, curve(b.alpha, o.x)));
    const now = { ...o, a, c: [col[0] * li[0] * b.bright, col[1] * li[1] * b.bright, col[2] * li[2] * b.bright], u: uOf(o) };
    if (last && !o.gap && (a > 0.003 || last.a > 0.003)) {
      const m = mul(add(last.p, now.p), 0.5);
      out.push({
        z: dot(sub(m, cam.eye), cam.look) - (b.z || 0), l: layer, cut: 1 - b.le, a: [last.a, now.a, now.a, last.a], c: [last.c, now.c, now.c, last.c],
        p: [add(last.p, last.w), add(now.p, now.w), sub(now.p, now.w), sub(last.p, last.w)], uv: [[last.u, 0.01], [now.u, 0.01], [now.u, 0.99], [last.u, 0.99]],
      });
    }
    last = now;
  }
}

function beamQuads(b, t, cam, out) {
  const p1 = add(b.p0, mul(b.x0, b.c0)), p2 = sub(b.p1, mul(b.x1, b.c1)), n = Math.max(1, Math.min(60, b.seg || 1)), pts = [];
  let s = 0, prev = null;
  for (let i = 0; i <= n; i++) {
    const u = i / n, v = 1 - u, p = [0, 1, 2].map((k) => v * v * v * b.p0[k] + 3 * v * v * u * p1[k] + 3 * v * u * u * p2[k] + u * u * u * b.p1[k]);
    if (prev) s += len(sub(p, prev));
    prev = p;
    pts.push({ p, x: u, s });
  }
  const total = s || 1;
  for (let i = 0; i <= n; i++) {
    const a = pts[Math.max(0, i - 1)].p, c = pts[Math.min(n, i + 1)].p, d = norm(sub(c, a)), x = pts[i].x;
    let side = b.face ? cross(d, norm(sub(cam.eye, pts[i].p))) : cross(d, norm([0, 1, 2].map((k) => mix(b.y0[k], b.y1[k], x))));
    side = len(side) > 1e-3 ? norm(side) : cam.up;
    pts[i].w = mul(side, mix(b.w0, b.w1, x) / 2);
  }
  // Studio probe (SgKit, 2026-12-09): the texture runs from Attachment1 back to Attachment0
  const roll = b.speed * t;
  const uOf = b.mode === "Stretch"
    ? (o) => { const u = (1 - o.s / total) * b.len + roll; return b.len === 1 && !roll ? Math.min(0.996, Math.max(0.004, u)) : u; }
    : (o) => 1 - o.s / Math.max(0.01, b.len) + roll;
  bandQuads(pts, b, cam, out, uOf);
}

function trailQuads(tr, t, cam, out) {
  const pts = [];
  for (let i = tr.points.length - 1; i >= 0; i--) {
    const q = tr.points[i], age = t - q[0];
    if (age < -1e-3) continue;
    if (age > tr.life) break;
    const a = [q[1], q[2], q[3]], b = [q[4], q[5], q[6]], next = pts[pts.length - 1];
    pts.push({ p: mul(add(a, b), 0.5), a, b, x: Math.min(1, Math.max(0, age / tr.life)), t: q[0], gap: next ? next.t - q[0] > 0.04 : false });
  }
  for (let i = 0; i < pts.length; i++) {
    const o = pts[i], k = curve(tr.width, o.x);
    let w = mul(sub(o.a, o.b), k / 2);
    if (tr.face) {
      const d = sub(pts[Math.min(pts.length - 1, i + 1)].p, pts[Math.max(0, i - 1)].p), side = cross(d, sub(cam.eye, o.p));
      w = len(side) > 1e-4 ? mul(norm(side), len(w)) : w;
    }
    o.w = w;
  }
  bandQuads(pts, tr, cam, out, (o) => Math.min(0.996, Math.max(0.004, o.x)));
}

function drawView(rec, sim, index, view, x) {
  const f = rec.frames[index], cam0 = rec.cameras[view], shake = view === 0 ? f.shake : [0, 0, 0];
  const cam = camera(add(cam0.eye, shake), add(cam0.at, shake), cam0.fov, W / H);
  const lights = rec.window ? [] : f.lights.slice().sort((a, b) => b.b * b.r - a.b * a.r).slice(0, 8);
  gl.bindFramebuffer(gl.FRAMEBUFFER, target.ms);
  gl.viewport(0, 0, W, H);
  gl.clearColor(...(rec.window ? hex("#2A2C31") : look.sky), 1);
  gl.depthMask(true);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT | gl.STENCIL_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST);
  gl.disable(gl.BLEND);
  gl.disable(gl.CULL_FACE);
  gl.useProgram(P.ground.p);
  gl.uniformMatrix4fv(P.ground.u.vp, false, cam.vp);
  gl.uniform3fv(P.ground.u.eye, cam.eye);
  gl.uniform3fv(P.ground.u.gA, hex(look.gA)); gl.uniform3fv(P.ground.u.gB, hex(look.gB));
  lightUniforms(P.ground.u, lights);
  gl.bindVertexArray(mesh.quad.vao);
  if (!rec.window) gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);

  // shadows on the floor (each floor pixel darkened once), then the figures and stones
  gl.useProgram(P.solid.p);
  gl.uniformMatrix4fv(P.solid.u.vp, false, cam.vp);
  gl.uniform3fv(P.solid.u.eye, cam.eye);
  lightUniforms(P.solid.u, lights);
  const solids = [];
  rec.stage.figures.forEach((fig, i) => {
    const now = f.figures[i];
    if (!now) return;
    now.parts.forEach((cf, k) => solids.push(["Figure", cf, rec.stage.partSizes[k], hex(fig.colors[k]), 0]));
    now.weapons.forEach((cf, k) => fig.weapons[k].forEach((p) => solids.push([p.shape === "Ball" ? "Ball" : p.shape === "Cylinder" ? "Cylinder" : "Block", cfMul(cf, p.offset), p.size, hex(p.color), p.glow ? 1 : 0])));
  });
  if (rec.window) solids.push(["Cylinder", [0, -0.22, 2, 0, -1, 0, 1, 0, 0, 0, 0, 1], [0.4, 34, 34], hex("#373A40"), 0]);
  ROCKS.forEach(([rx, rz, r], i) => {
    if (rec.window) return;
    if (view === 1 && rx > 0) return; // between the side camera and the scene
    const a = i * 1.7, c = Math.cos(a), s = Math.sin(a);
    solids.push(["Figure", [rx, r * 0.35, rz, c, 0, s, 0, 1, 0, -s, 0, c], [r * 2, r * 1.3, r * 1.5], hex("#7E7B74"), 0]);
  });
  gl.enable(gl.STENCIL_TEST);
  gl.stencilFunc(gl.EQUAL, 0, 255);
  gl.stencilOp(gl.KEEP, gl.KEEP, gl.INCR);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.depthMask(false);
  const flat = norm(look.sun);
  if (!rec.window) for (const s of solids) drawSolid(s[0], s[1], s[2], s[3], 0.42, 3, flat);
  gl.disable(gl.STENCIL_TEST);
  gl.disable(gl.BLEND);
  gl.depthMask(true);
  for (const s of solids) drawSolid(s[0], s[1], s[2], s[3], 1, s[4]);
  const MODE = { neon: 1, force: 2, glass: 0, lit: 0 };
  const thin = [];
  for (const p of f.parts) {
    if (p.a > 0.97 && p.m !== "force") drawSolid(p.shape, p.cf, p.size, lin3(p.c), 1, MODE[p.m]);
    else thin.push(p);
  }
  gl.enable(gl.BLEND);
  gl.depthMask(false);

  // ground images first (they lie on the floor), then everything transparent, far to near
  vn = 0;
  for (const im of f.images.slice().sort((a, b) => a.cf[1] - b.cf[1])) {
    const li = lightOn(im.glow ? 0 : 1), c = lin3(im.c).map((v, k) => v * li[k] * im.bright), X = im.size[0] / 2, Y = im.size[1] / 2, Z = im.size[2] / 2;
    quadOf({ l: layers[im.tex] ?? -1, cut: 1, a: [im.a, im.a, im.a, im.a], c: [c], uv: im.flip ? [[0.998, 0.002], [0.002, 0.002], [0.002, 0.998], [0.998, 0.998]] : [[0.002, 0.002], [0.998, 0.002], [0.998, 0.998], [0.002, 0.998]], p: [[-X, Y, -Z], [X, Y, -Z], [X, Y, Z], [-X, Y, Z]].map((v) => pointToWorld(im.cf, v)) });
  }
  flush(cam);
  if (thin.length) {
    gl.useProgram(P.solid.p);
    gl.enable(gl.CULL_FACE);
    const z = (p) => dot(sub(p.cf, cam.eye), cam.look);
    for (const p of thin.sort((a, b) => z(b) - z(a))) {
      if (p.m === "force") gl.disable(gl.CULL_FACE); else gl.enable(gl.CULL_FACE);
      drawSolid(p.shape, p.cf, p.size, lin3(p.c), p.a, MODE[p.m]);
    }
    gl.disable(gl.CULL_FACE);
  }
  const quads = [];
  particleQuads(sim.frames[index], cam, quads);
  for (const b of f.beams) beamQuads(b, f.t, cam, quads);
  for (const id in rec.trails) trailQuads(rec.trails[id], f.t, cam, quads);
  quads.sort((a, b) => b.z - a.z);
  for (const q of quads) quadOf(q);
  flush(cam);

  // resolve, bloom, clip
  gl.bindFramebuffer(gl.READ_FRAMEBUFFER, target.ms);
  gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, target.one.fb);
  gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST);
  gl.disable(gl.DEPTH_TEST);
  gl.disable(gl.BLEND);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindVertexArray(mesh.quad.vao);
  const pass = (prog, src, to, set) => {
    gl.useProgram(prog.p);
    gl.bindFramebuffer(gl.FRAMEBUFFER, to ? to.fb : null);
    gl.viewport(0, 0, to ? to.w : W, to ? to.h : H);
    gl.bindTexture(gl.TEXTURE_2D, src.tex);
    gl.uniform1i(prog.u.src, 0);
    set(prog.u);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  };
  pass(P.bright, target.one, bloomA, (u) => { gl.uniform1f(u.cut, look.cut); gl.uniform2f(u.px, 1 / W, 1 / H); });
  for (const k of rec.low ? [] : [1, 2]) {
    pass(P.blur, bloomA, bloomB, (u) => gl.uniform2f(u.px, k / bloomA.w, 0));
    pass(P.blur, bloomB, bloomA, (u) => gl.uniform2f(u.px, 0, k / bloomA.h));
  }
  pass(P.final, target.one, null, (u) => {
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, bloomA.tex); gl.uniform1i(u.glow, 1); gl.activeTexture(gl.TEXTURE0);
    gl.uniform1f(u.k, rec.low || rec.window ? 0 : look.bloom * 1.6);
  });
  screen2d.drawImage(screen, x, 0);
  if (rec.window) drawSprites(f.sprites);
}

// The skill window's sprites (Vfx/ViewportFx): ImageLabels over the viewport, a plain cover and no added light.
const tinted = new Map();
function tint(name, c, r) {
  const q = c.map((v) => Math.round(v * 15) * 17), key = `${name}|${q}|${r}`;
  let out = tinted.get(key);
  if (out) return out;
  const img = images[name];
  if (!img) return null;
  const w = r[2] || img.width, h = r[3] || img.height;
  out = document.createElement("canvas");
  out.width = Math.min(256, Math.max(1, Math.round(w))); out.height = Math.min(256, Math.max(1, Math.round(h)));
  const g = out.getContext("2d");
  const put = () => g.drawImage(img, r[0], r[1], w, h, 0, 0, out.width, out.height);
  put();
  g.globalCompositeOperation = "multiply";
  g.fillStyle = `rgb(${q})`; g.fillRect(0, 0, out.width, out.height);
  g.globalCompositeOperation = "destination-in";
  put();
  tinted.set(key, out);
  return out;
}
function drawSprites(list) {
  const g = screen2d;
  for (const [px, py, w, h, rot, name, c, a, r] of list || []) {
    const img = tint(name, c, r);
    if (!img) continue;
    g.save();
    g.beginPath(); g.rect(0, 0, W, H); g.clip();
    g.translate(px, py); g.rotate(rot * DEG);
    g.globalAlpha = a;
    g.drawImage(img, -w / 2, -h / 2, w, h);
    g.restore();
  }
}

function flush(cam) {
  if (!vn) return;
  gl.useProgram(P.fx.p);
  gl.uniformMatrix4fv(P.fx.u.vp, false, cam.vp);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D_ARRAY, layers.tex);
  gl.uniform1i(P.fx.u.tex, 0);
  gl.bindVertexArray(mesh.fx.vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, mesh.fx.buf);
  gl.bufferData(gl.ARRAY_BUFFER, verts.subarray(0, vn * 11), gl.STREAM_DRAW);
  gl.drawArrays(gl.TRIANGLES, 0, vn);
  vn = 0;
}

// The film --------------------------------------------------------------------------------------------------------------
let film; // { rec, sim, sheet, picks }

window.setup = async (w, h, textures, night) => {
  setupGl(w, h);
  look = night ? TIMES.night : TIMES.day;
  await loadTextures(textures);
  const c = document.createElement("canvas");
  c.width = w * 2; c.height = h;
  screen2d = c.getContext("2d", { willReadFrequently: true });
};

const HEAD = 26, COLS = 5;
window.open_ = (rec) => {
  const sim = simulate(rec), last = rec.frames.length - 1;
  const ev = (n) => (rec.events.find((e) => e.name === n) || {}).t;
  const at = (t) => Math.max(0, Math.min(last, Math.round((t + rec.pre) * rec.fps) - 1));
  const hit = ev("hit") ?? ev("impact") ?? ev("release") ?? 0.3, impact = ev("impact") ?? hit;
  // the sheet: the wind-up, the blow frame by frame, the trail, the end
  const rest = Math.max(0.3, rec.seconds - hit - 0.55), late = at(hit + 0.55 + rest * 0.35);
  const want = hit - impact > 0.45
    ? [at(impact * 0.5), at(impact) + 1, at(mix(impact, hit, 0.5)), at(hit - 0.1), at(hit), at(hit) + 2, at(hit + 0.15), at(hit + 0.3), at(hit + 0.55), late]
    : [at(impact * 0.45), at(impact * 0.88), at(impact) + 1, at(hit), at(hit) + 2, at(hit + 0.13), at(hit + 0.22), at(hit + 0.35), at(hit + 0.55), late];
  // --extras: every extra event as it starts and a moment on
  for (const e of rec.events) if (e.name === "extra") want.push(at(e.t) + 2, at(e.t + 0.25));
  const picks = [];
  for (let i of want) { while (picks.includes(i) && i < last) i++; picks.push(i); }
  if (rec.window) { // the window has no blow on anybody: even steps after the hit, two rows of cells one over another
    picks.length = 0;
    for (const t of [-0.12, 0.04, 0.1, 0.18, 0.28, 0.4, 0.6, 0.85, 1.2, 1.7]) picks.push(at(impact + t));
  }
  picks.sort((a, b) => a - b);
  const rows = rec.window ? 1 : 2;
  const sheet = document.createElement("canvas"), cw = Math.round(W * 0.66), ch = Math.round(H * 0.66);
  sheet.width = COLS * (cw + 4); sheet.height = Math.ceil(picks.length / COLS) * (rows * ch + HEAD + 4);
  const g = sheet.getContext("2d");
  g.fillStyle = "#14161e"; g.fillRect(0, 0, sheet.width, sheet.height);
  film = { rows, rec, sim, picks, sheet, g, cw, ch, hitFrame: at(hit), last };
  return { frames: rec.frames.length, peak: sim.peak, peakAt: sim.peakAt, cut: sim.cut, emitted: sim.emitted };
};

window.shoot = (from, to, all) => {
  const { rows, rec, sim, picks, sheet, g, cw, ch } = film, out = [];
  void sheet;
  for (let i = from; i < to; i++) {
    if (!all && !picks.includes(i)) continue;
    const f = rec.frames[i];
    drawView(rec, sim, i, 0, 0);
    if (!rec.window) drawView(rec, sim, i, 1, W);
    const now = rec.events.filter((e) => f.t >= e.t - 1e-3 && f.t < e.t + 1 / rec.fps - 1e-3);
    const shown = rec.events.filter((e) => f.t >= e.t - 1e-3 && f.t < e.t + 0.22 && e.name !== "cast");
    const label = shown.length ? shown[shown.length - 1].label : "";
    const n = picks.indexOf(i);
    if (n >= 0) {
      const x = (n % COLS) * (cw + 4), y = Math.floor(n / COLS) * (rows * ch + HEAD + 4);
      g.imageSmoothingQuality = "high";
      g.drawImage(screen2d.canvas, 0, 0, W, H, x, y + HEAD, cw, ch);
      if (rows > 1) g.drawImage(screen2d.canvas, W, 0, W, H, x, y + HEAD + ch, cw, ch);
      const strong = i === film.hitFrame || now.some((e) => e.name !== "cast");
      g.font = "bold 16px DejaVu Sans, sans-serif";
      g.fillStyle = strong ? "#f0c85a" : "#d7dce6";
      g.fillText(`${f.t.toFixed(2)} s  ${i === film.hitFrame && !now.length ? "TRAFIENIE" : now.map((e) => e.label).join(" + ")}`, x + 6, y + 19);
      if (strong) { g.strokeStyle = "#e6b43c"; g.lineWidth = 3; g.strokeRect(x + 1.5, y + HEAD + 1.5, cw - 3, rows * ch - 3); }
    }
    if (all) {
      const s = screen2d;
      s.font = "bold 15px DejaVu Sans, sans-serif"; s.shadowColor = "#000"; s.shadowBlur = 4;
      s.fillStyle = "#fff"; s.fillText(`${rec.id}  ${f.t.toFixed(2)} s`, 10, 22);
      if (label) { s.fillStyle = "#ffd66b"; s.fillText(label, 10, 44); }
      s.shadowBlur = 0;
      if (now.some((e) => e.name !== "cast")) { s.strokeStyle = "#e6b43c"; s.lineWidth = 6; s.strokeRect(3, 3, 2 * W - 6, H - 6); }
      out.push(s.canvas.toDataURL("image/jpeg", 0.9).slice(23));
    }
  }
  return out;
};

window.sheet = () => film.sheet.toDataURL("image/png").slice(22);
