"""How it works: a 78-second 3D film of one Kezek mission, then a look inside one drone.

Everything in the film is computed in the browser: an 8 x 8 field with made-up scores (no dataset
photos, so the page can be shown anywhere), and the same dispatch rule as the simulator
(score / (1 + distance), claims, heartbeats, a lost drone's plot released after a timeout).
three.js and the drone model are bundled in app/assets, so it works with Wi-Fi off.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from app import common as K

FILM = r"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
  @font-face {font-family: 'Golos Text'; src: url('app/static/golos-text-latin-wght-normal.woff2') format('woff2');
              font-weight: 400 900;}
  @font-face {font-family: 'Golos Text'; src: url('app/static/golos-text-cyrillic-wght-normal.woff2') format('woff2');
              font-weight: 400 900; unicode-range: U+0400-045F;}
  html, body {margin: 0; background: transparent; font-family: 'Golos Text', system-ui, sans-serif; color: #13261F;}
  .stage {position: relative; height: 600px; border-radius: 18px; overflow: hidden; background: #E9EEE4;}
  canvas {display: block; width: 100%; height: 100%;}
  .cap {position: absolute; z-index: 5; left: 22px; top: 20px; max-width: min(440px, calc(100% - 44px)); pointer-events: none;
        background: rgba(241,243,236,.92); border-radius: 14px; padding: 14px 18px 15px;}
  .cap .k {font-size: 12px; letter-spacing: .06em; text-transform: uppercase; color: #EE6A2E; font-weight: 500;}
  .cap .t {font-size: 22px; font-weight: 500; letter-spacing: -0.02em; margin: 2px 0 6px;}
  .cap .x {font-size: 15px; line-height: 1.45; color: #13261F;}
  .hud {position: absolute; z-index: 5; right: 22px; top: 20px; background: rgba(241,243,236,.92); border-radius: 12px;
        padding: 10px 14px; font-size: 14px; line-height: 1.55; font-variant-numeric: tabular-nums; pointer-events: none;}
  .hud b {font-weight: 500;}
  .lab {position: absolute; left: 0; top: 0; transform: translate(-50%, -100%); white-space: nowrap; pointer-events: none;
        font-size: 12px; font-weight: 500; padding: 2px 8px; border-radius: 999px; background: #2E63B0; color: #fff;}
  .lab.dead {background: #8A918C;}
  .lab.ev {background: #13261F; font-weight: 400;}
  .lab.ev.ok {background: #4F9A5E;} .lab.ev.bad {background: #C4472C;}
  .lab.st {background: #F1F3EC; color: #13261F; border: 1px solid #C3CCBC;}
  .lab.st.cut {background: #B3261E; color: #fff; border-color: #B3261E;}
  .part {position: absolute; left: 0; top: 0; width: 24px; height: 24px; margin: -12px 0 0 -12px; border-radius: 50%;
         background: #13261F; color: #F1F3EC; font-size: 12px; font-weight: 500; display: flex; align-items: center;
         justify-content: center; pointer-events: none; transition: background .25s, transform .25s, opacity .25s;}
  .part.on {background: #EE6A2E;}
  .part.back {opacity: .35;}
  svg.flow {position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none;}
  svg.flow line {stroke: #13261F; stroke-width: 1.5; opacity: .18;}
  svg.flow line.on {stroke: #EE6A2E; opacity: 1; stroke-width: 2.5; stroke-dasharray: 7 6; animation: dash .6s linear infinite;}
  @keyframes dash {to {stroke-dashoffset: -13;}}
  .steps {position: absolute; z-index: 5; right: 22px; top: 20px; width: 290px; background: rgba(241,243,236,.94); border-radius: 14px;
          padding: 8px 16px; margin: 0; list-style: none; font-size: 14px; pointer-events: none;}
  .steps li {padding: 7px 0; border-bottom: 1px solid #C3CCBC; color: #56655C; display: grid;
             grid-template-columns: 26px 1fr; gap: 6px;}
  .steps li:last-child {border-bottom: 0;}
  .steps li i {font-style: normal; font-variant-numeric: tabular-nums;}
  .steps li.on {color: #13261F; font-weight: 500;} .steps li.on i {color: #EE6A2E;}
  .report {position: absolute; z-index: 5; right: 22px; bottom: 22px; width: 330px; background: #fff; border-radius: 14px;
           padding: 16px 18px; box-shadow: 0 1px 0 #C3CCBC; font-size: 14px; transition: opacity .4s, transform .4s;}
  .report h4 {margin: 0 0 2px; font-size: 17px; font-weight: 500;}
  .report .s {color: #56655C; font-size: 12px; margin-bottom: 8px;}
  .report ol {margin: 0; padding-left: 20px; line-height: 1.6;}
  .report .f {color: #56655C; font-size: 12px; margin-top: 8px; line-height: 1.4;}
  .hide {opacity: 0 !important; transform: translateY(8px);}
  .bar {display: flex; flex-wrap: wrap; gap: 8px 10px; align-items: center; margin-top: 14px;}
  .bar button {font: 500 12px 'Golos Text', sans-serif; letter-spacing: .04em; text-transform: uppercase;
               background: transparent; color: #13261F; border: 1.5px solid #13261F; border-radius: 999px;
               padding: 7px 13px; cursor: pointer;}
  .bar button.main {background: #13261F; color: #F1F3EC; min-width: 84px;}
  .bar button.ch {border-color: #C3CCBC; text-transform: none; letter-spacing: 0; font-weight: 400; font-size: 13px;}
  .bar button.ch.on {border-color: #EE6A2E; color: #13261F; box-shadow: inset 0 0 0 1px #EE6A2E;}
  .bar .time {font-size: 13px; color: #56655C; font-variant-numeric: tabular-nums; margin-left: auto;}
  input[type=range] {width: 100%; accent-color: #EE6A2E; margin: 12px 0 0;}
  .fallback {position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding: 24px;
             text-align: center; color: #56655C;}
  @media (max-width: 760px) {
    .stage {height: 440px;} .steps, .hud {display: none;} .cap .t {font-size: 18px;} .cap .x {font-size: 13px;}
    .report {left: 12px; right: 12px; width: auto; bottom: 12px;}
  }
</style></head>
<body>
<div class="stage" id="stage">
  <p class="fallback" id="fb">Loading the 3D film…</p>
  <svg class="flow" id="flow"></svg>
  <div class="cap" id="cap"><div class="k" id="capk"></div><div class="t" id="capt"></div><div class="x" id="capx"></div></div>
  <div class="hud hide" id="hud"></div>
  <ol class="steps hide" id="steps"></ol>
  <div class="report hide" id="report"></div>
</div>
<input type="range" id="scrub" min="0" max="78" step="0.05" value="0" aria-label="Film time">
<div class="bar" id="bar"><button class="main" id="play" type="button">Pause</button></div>
<script>__THREE__</script>
<script>__MODEL__</script>
<script>
(function () {
  var T_END = 78;
  var stage = document.getElementById('stage');
  if (!window.THREE) { document.getElementById('fb').textContent = 'The 3D film needs WebGL. The steps below describe it.'; return; }
  document.getElementById('fb').remove();
  var C = {ink: 0x13261F, paper: 0xF1F3EC, drone: 0x2E63B0, stress: 0xC4472C, healthy: 0x5FA86B, likely: 0xE3A33B,
           hot: 0xD9622E, brand: 0x2B6A4C, alert: 0xB3261E, accent: 0xEE6A2E, lost: 0x8A918C};

  /* ------------------------------------------------------------ the field and its scores */
  var N = 8, S = 1.0;
  function rng(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  var R = rng(7), score = [], stressed = [], crop = [];
  var blobs = [[1.4, 5.3, 1.25], [5.6, 1.7, 1.05], [6.3, 6.2, 0.85]];
  var greens = [0x7F9B57, 0x6E8B4B, 0x8FA563, 0xA3A86A, 0x879E5A, 0x76924F];
  for (var r = 0; r < N; r++) { score.push([]); stressed.push([]); crop.push([]);
    for (var c = 0; c < N; c++) {
      var s = 0.08 + 0.22 * R();
      blobs.forEach(function (b) { var d2 = (r - b[0]) * (r - b[0]) + (c - b[1]) * (c - b[1]); s += 0.78 * Math.exp(-d2 / (2 * b[2] * b[2])); });
      s = Math.min(0.98, s); score[r].push(s);
      stressed[r].push(s + 0.22 * (R() - 0.5) > 0.56);       // the AI is good, not perfect
      crop[r].push(L(greens[Math.floor(R() * greens.length)]));
    } }
  function L(hex) { return new THREE.Color(hex).convertSRGBToLinear(); }
  function name(r, c) { return String.fromCharCode(65 + r) + (c + 1); }
  function wx(c) { return (c - (N - 1) / 2) * S; }
  function wz(r) { return (r - (N - 1) / 2) * S; }
  var PADS = [[-1.75, 2.5], [-1.75, 3.5], [-1.75, 4.5]], STATION = [-3.1, 3.5];

  /* ------------------------------------------------------------ the survey pass (drone 1) */
  var SV0 = 5, SV1 = 6, ROW = 0.775, PASS = 0.7, SV2 = SV1 + N * ROW, SV3 = SV2 + 1.2, CL = 3.0;
  function rowEnds(rr) { return rr % 2 ? [7.6, -0.6] : [-0.6, 7.6]; }
  function surveyPose(t) {          // -> [c, r, alt, yaw, moving]
    if (t <= SV0) return [PADS[0][0], PADS[0][1], 0.12, 0, 0];
    if (t < SV1) { var f = ease((t - SV0) / (SV1 - SV0)); return [lerp(PADS[0][0], -0.6, f), lerp(PADS[0][1], 0, f), lerp(0.12, CL, f), Math.atan2(PADS[0][1], 1.15), 1]; }
    if (t < SV2) {
      var u = t - SV1, k = Math.min(N - 1, Math.floor(u / ROW)), g = (u - k * ROW) / PASS, e = rowEnds(k);
      if (g <= 1) return [lerp(e[0], e[1], g), k, CL, e[1] > e[0] ? 0 : Math.PI, 1];
      return [e[1], k + (g - 1) / ((ROW - PASS) / PASS), CL, -Math.PI / 2, 1];
    }
    var last = rowEnds(N - 1);
    if (t < SV3) { var h = ease((t - SV2) / (SV3 - SV2)); return [lerp(last[1], PADS[0][0], h), lerp(N - 1, PADS[0][1], h), lerp(CL, 0.12, h), Math.PI, 1]; }
    return [PADS[0][0], PADS[0][1], 0.12, Math.PI, 0];
  }
  var photoT = [], order = [];
  for (r = 0; r < N; r++) { photoT.push([]); for (c = 0; c < N; c++) {
    var e0 = rowEnds(r), frac = (c - e0[0]) / (e0[1] - e0[0]);
    photoT[r].push(SV1 + r * ROW + PASS * frac); order.push([photoT[r][c], r, c]); } }
  order.sort(function (a, b) { return a[0] - b[0]; });
  var scoreT = [];
  for (r = 0; r < N; r++) scoreT.push([]);
  order.forEach(function (o, i) { scoreT[o[1]][o[2]] = 13.3 + 2.2 * i / order.length; });

  /* ------------------------------------------------------------ the mission: the Kezek rule */
  var DT = 1 / 30, VT = 0.75, SPD = 3.2, CRUISE = 1.6, LOW = 0.72, TIMEOUT = 1.0, S_LINK = 8, S_LOST = 13;
  var drones = PADS.map(function (p) { return {c: p[0], r: p[1], alt: 0.12, yaw: 0, mode: 0, tgt: null, vt: 0}; });
  var status = [], frames = [], events = [], release = null, lost = false, simEnd = 0;
  for (r = 0; r < N; r++) { status.push([]); for (c = 0; c < N; c++) status[r].push(0); }  // 0 open, 1 claimed, 2 done
  for (var st = 0; st < 80; st += DT) {
    if (!lost && st >= S_LOST) {
      lost = true; var dl = drones[1]; dl.mode = 3; events.push({s: st, k: 'lost', d: 1});
      if (dl.tgt && status[dl.tgt[0]][dl.tgt[1]] === 1) release = {cell: dl.tgt, at: st + TIMEOUT};
    }
    if (release && st >= release.at) { status[release.cell[0]][release.cell[1]] = 0; events.push({s: st, k: 'release', d: 1, cell: release.cell}); release = null; }
    drones.forEach(function (d, i) {
      if (d.mode === 3) { d.alt = Math.max(0.06, d.alt - DT * 0.9); return; }
      if (d.mode === 0) {
        var best = null, bv = -1;
        for (var rr = 0; rr < N; rr++) for (var cc = 0; cc < N; cc++) {
          if (status[rr][cc] !== 0) continue;
          var v = score[rr][cc] / (1 + Math.abs(cc - d.c) + Math.abs(rr - d.r));
          if (v > bv + 1e-9) { bv = v; best = [rr, cc]; }
        }
        if (best) { status[best[0]][best[1]] = 1; d.tgt = best; d.mode = 1; events.push({s: st, k: 'claim', d: i, cell: best}); }
      }
      if (d.mode === 1) {
        var dx = d.tgt[1] - d.c, dz = d.tgt[0] - d.r, dist = Math.hypot(dx, dz);
        var want = Math.atan2(-dz, dx), diff = Math.atan2(Math.sin(want - d.yaw), Math.cos(want - d.yaw));
        if (dist > 0.05) d.yaw += diff * Math.min(1, DT * 6);
        if (dist <= SPD * DT) { d.c = d.tgt[1]; d.r = d.tgt[0]; d.mode = 2; d.vt = VT; }
        else { d.c += dx / dist * SPD * DT; d.r += dz / dist * SPD * DT; }
      } else if (d.mode === 2) {
        d.vt -= DT;
        if (d.vt <= 0) { status[d.tgt[0]][d.tgt[1]] = 2; events.push({s: st, k: 'verified', d: i, cell: d.tgt, bad: stressed[d.tgt[0]][d.tgt[1]]}); d.tgt = null; d.mode = 0; }
      }
      var aim = d.mode === 2 ? LOW : CRUISE;
      d.alt += (aim - d.alt) * Math.min(1, DT * 4);
    });
    frames.push(drones.map(function (d) { return [d.c, d.r, d.alt, d.yaw, d.mode]; }));
    var open = 0; for (rr = 0; rr < N; rr++) for (cc = 0; cc < N; cc++) if (status[rr][cc] !== 2) open++;
    if (open === 0) { simEnd = st; break; }
  }
  if (!simEnd) simEnd = st;
  /* film time -> mission time: real speed until 38 s, then a time-lapse that ends by 46 s */
  var M0 = 23, WARP = 38, WARP_END = 46, KW = Math.max(1, (simEnd - (WARP - M0)) / (WARP_END - WARP));
  function simAt(t) { if (t < M0) return -1; var u = t - M0; return Math.min(simEnd, u <= WARP - M0 ? u : (WARP - M0) + (u - (WARP - M0)) * KW); }
  function frameAt(s) { return frames[Math.max(0, Math.min(frames.length - 1, Math.round(s / DT)))]; }

  /* ------------------------------------------------------------ helpers */
  function lerp(a, b, f) { return a + (b - a) * f; }
  function clamp01(x) { return Math.max(0, Math.min(1, x)); }
  function ease(x) { x = clamp01(x); return x * x * (3 - 2 * x); }
  function win(t, a, b, fade) { return clamp01((t - a) / fade) * clamp01((b - t) / fade); }

  /* ------------------------------------------------------------ scene */
  var renderer = new THREE.WebGLRenderer({antialias: true});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputEncoding = THREE.sRGBEncoding;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.setClearColor(0xE9EEE4);
  stage.insertBefore(renderer.domElement, stage.firstChild);
  var scene = new THREE.Scene();
  scene.fog = new THREE.Fog(L(0xE9EEE4), 20, 40);
  var env = new THREE.Scene(), eg = new THREE.SphereGeometry(50, 32, 16), ep = eg.attributes.position, ec = [], v3 = new THREE.Vector3(), col = new THREE.Color();
  for (var i = 0; i < ep.count; i++) { v3.fromBufferAttribute(ep, i).normalize();
    col.set(v3.y > 0 ? 0xF4F6F0 : 0x6E7A64).lerp(new THREE.Color(0xDCE3D5), 1 - Math.abs(v3.y)); ec.push(col.r, col.g, col.b); }
  eg.setAttribute('color', new THREE.Float32BufferAttribute(ec, 3));
  env.add(new THREE.Mesh(eg, new THREE.MeshBasicMaterial({vertexColors: true, side: THREE.BackSide})));
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(env, 0.04).texture;
  var sun = new THREE.DirectionalLight(0xfff3e2, 2.1); sun.position.set(-6, 12, 7); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); ['left', 'bottom'].forEach(function (k) { sun.shadow.camera[k] = -8; });
  ['right', 'top'].forEach(function (k) { sun.shadow.camera[k] = 8; }); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03;
  scene.add(sun); scene.add(new THREE.HemisphereLight(0xffffff, 0x7d887e, 0.55));

  var ground = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshStandardMaterial({color: L(0xB9B591), roughness: 1}));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  var bed = new THREE.Mesh(new THREE.BoxGeometry(N * S + 0.3, 0.04, N * S + 0.3), new THREE.MeshStandardMaterial({color: L(0x8C7F5C), roughness: 1}));
  bed.position.y = 0.02; bed.receiveShadow = true; scene.add(bed);
  var plots = [], outlines = [], plotGeo = new THREE.BoxGeometry(S * 0.92, 0.06, S * 0.92);
  var sq = new THREE.BufferGeometry().setFromPoints([[-.43, -.43], [.43, -.43], [.43, .43], [-.43, .43], [-.43, -.43]].map(function (p) { return new THREE.Vector3(p[0], 0, p[1]); }));
  for (r = 0; r < N; r++) { plots.push([]); outlines.push([]); for (c = 0; c < N; c++) {
    var m = new THREE.Mesh(plotGeo, new THREE.MeshStandardMaterial({color: crop[r][c].clone(), roughness: 0.95}));
    m.position.set(wx(c), 0.07, wz(r)); m.receiveShadow = true; m.castShadow = true; scene.add(m); plots[r].push(m);
    var ol = new THREE.Line(sq, new THREE.LineBasicMaterial({color: C.drone})); ol.position.set(wx(c), 0.115, wz(r)); ol.visible = false;
    scene.add(ol); outlines[r].push(ol); } }

  function box(w, h, d, color, x, y, z, parent) {
    var b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({color: L(color), roughness: 0.6}));
    b.position.set(x, y, z); b.castShadow = true; b.receiveShadow = true; (parent || scene).add(b); return b; }
  var sx = wx(STATION[0]), sz = wz(STATION[1]);
  box(0.9, 0.05, 0.55, 0xE1E7DA, sx, 0.5, sz); [-1, 1].forEach(function (a) { [-1, 1].forEach(function (b2) { box(0.04, 0.5, 0.04, 0x56655C, sx + a * 0.4, 0.25, sz + b2 * 0.23); }); });
  box(0.42, 0.02, 0.3, 0x2b3236, sx, 0.535, sz + 0.05);
  var screen = box(0.42, 0.28, 0.015, 0x2b3236, sx, 0.68, sz - 0.1); screen.rotation.x = -0.2;
  box(0.38, 0.24, 0.005, 0xBFD3E6, sx, 0.68, sz - 0.09).rotation.x = -0.2;
  box(0.025, 1.1, 0.025, 0x56655C, sx - 0.38, 1.05, sz - 0.18); box(0.07, 0.12, 0.07, 0x13261F, sx - 0.38, 1.62, sz - 0.18);
  var ANT = new THREE.Vector3(sx - 0.38, 1.66, sz - 0.18);
  PADS.forEach(function (p) { var pd = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.03, 32), new THREE.MeshStandardMaterial({color: L(0xC3CCBC), roughness: 0.9}));
    pd.position.set(wx(p[0]), 0.04, wz(p[1])); pd.receiveShadow = true; scene.add(pd); });

  /* drones: a parent for position and heading, a child for tilt */
  var SC = 0.1, fleet = [];
  for (i = 0; i < 3; i++) {
    var d = kezekDrone(THREE, {spin: true}), holder = new THREE.Group(), tilt = new THREE.Group();
    d.group.scale.setScalar(SC); tilt.add(d.group); holder.add(tilt); scene.add(holder);
    var mats = [];
    d.group.traverse(function (o) { if (o.material && o.material.isMeshStandardMaterial) { o.material = o.material.clone(); o.material.envMapIntensity = 0.45; mats.push([o.material, o.material.color.clone()]); } });
    var cone = new THREE.Mesh(new THREE.ConeGeometry(0.42, 1, 32, 1, true), new THREE.MeshBasicMaterial({color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide}));
    cone.position.y = -0.5; holder.add(cone);
    fleet.push({d: d, holder: holder, tilt: tilt, mats: mats, cone: cone, grey: false});
  }
  function setGrey(f, on) { if (f.grey === on) return; f.grey = on;
    f.mats.forEach(function (m) { m[0].color.copy(on ? m[1].clone().lerp(new THREE.Color(0x9aa09c), 0.6) : m[1]); }); }

  /* radio links and the packets travelling on them */
  function lineObj(color, dashed) {
    var g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]);
    var mat = dashed ? new THREE.LineDashedMaterial({color: color, dashSize: 0.12, gapSize: 0.1, transparent: true})
                     : new THREE.LineBasicMaterial({color: color, transparent: true});
    var l = new THREE.Line(g, mat); l.visible = false; scene.add(l); return l; }
  var tele = [0, 1, 2].map(function () { return lineObj(C.drone, false); });
  var mesh = [[0, 1], [0, 2], [1, 2]].map(function (p) { return {p: p, l: lineObj(C.brand, true)}; });
  var pkts = [], pg = new THREE.SphereGeometry(0.045, 10, 8);
  for (i = 0; i < 40; i++) { var pk = new THREE.Mesh(pg, new THREE.MeshBasicMaterial({color: 0xffffff})); pk.visible = false; scene.add(pk); pkts.push(pk); }
  function setLine(l, a, b, opacity) { var pa = l.geometry.attributes.position; pa.setXYZ(0, a.x, a.y, a.z); pa.setXYZ(1, b.x, b.y, b.z);
    pa.needsUpdate = true; if (l.computeLineDistances) l.computeLineDistances(); l.material.opacity = opacity; l.visible = opacity > 0.01; }

  /* ------------------------------------------------------------ captions, labels, controls */
  var CAPS = [
    [0, 'The field', 'Which plot to check first?', 'One farm flagged by the satellite screen, split into 64 plots. Walking all of them takes days.'],
    [5, 'Step 1 · Look', 'Start, then one quick pass', 'The pilot presses Start on the laptop. One drone flies high along the rows and photographs every plot.'],
    [13, 'Step 2 · Score', 'The AI rates every plot', 'Kezek\'s AI turns each photo into a score from 0 to 1: how likely the plot is stressed. Taller and more orange means check first.'],
    [19, 'Step 3 · Share', 'One score map for everyone', 'The score map goes to every drone and to the laptop by radio. No internet is needed in the field.'],
    [23, 'Step 4 · Claim and check', 'Each drone decides for itself', 'Every drone picks the open plot with the best score ÷ (1 + distance), broadcasts CLAIM so nobody else takes it, flies there and checks it up close.'],
    [31, 'Radio to the laptop drops', 'The work goes on', 'The drones keep sending CLAIM, VERIFIED and I\'M ALIVE to each other over their own mesh radio. No boss is needed.'],
    [36, 'Drone 2 goes silent', 'Its plot is released', 'Its I\'M ALIVE messages stop. After a short timeout its claimed plot is released, and another drone takes it.'],
    [WARP, 'Time-lapse', 'Until every plot is checked', 'Red: a problem the drone confirmed. Green: checked and healthy.'],
    [47, 'Step 5 · Report', 'A short list, not a thousand photos', 'The farmer gets a to-do list in Russian with close-up photos of the problem plots only. Printed, as a PDF, or by messenger once there is signal.'],
    [54, 'Inside one drone', 'How software and hardware connect', 'Every Kezek drone carries the same parts and the same code.'],
    [73.4, 'One system', 'Same code in the twin and on the drone', 'The flight controller flies the drone safely. Kezek\'s computer decides where it goes next. The pilot can stop everything at any time.']
  ];
  var STEPS = [
    [4, 'Camera', 'The camera photographs the plot: colour and near-infrared.'],
    [2, 'GPS', 'GPS tags the photo with the plot\'s exact position.'],
    [3, 'Kezek computer', 'The companion computer runs the AI (photo to 15 numbers to a score) and the planner: score ÷ (1 + distance).'],
    [5, 'Mesh radio', 'It tells the other drones CLAIM, VERIFIED and I\'M ALIVE. Drone to drone, offline.'],
    [1, 'Flight controller', 'It sends the next waypoint over MAVLink. The flight controller keeps the drone stable and safe.'],
    [8, 'Motors', 'The motors fly the drone to the plot.'],
    [6, 'Telemetry radio', 'Live status goes to the pilot\'s laptop. Also offline.'],
    [7, 'Battery', 'One battery powers everything. Low battery means return home.']
  ];
  var FLOW = [[4, 3], [2, 3], [3, 5], [3, 1], [1, 8], [3, 6]];      // which wire lights up at each step
  var STEP_WIRE = [0, 1, -1, 2, 3, 4, 5, -1];
  var S0 = 56, SD = 2.15;
  var CHAPTERS = [['The field', 0], ['Look', 5], ['Score', 13], ['Share', 19], ['Claim and check', 23],
                  ['Link lost', 31], ['Drone lost', 36], ['Report', 47], ['Inside the drone', 54]];
  var capk = document.getElementById('capk'), capt = document.getElementById('capt'), capx = document.getElementById('capx');
  var hud = document.getElementById('hud'), stepsEl = document.getElementById('steps'), report = document.getElementById('report');
  var flow = document.getElementById('flow');
  STEPS.forEach(function (s, k) { var li = document.createElement('li'); li.innerHTML = '<i></i><span></span>';
    li.querySelector('i').textContent = String(k + 1).padStart(2, '0'); li.querySelector('span').textContent = s[1]; stepsEl.appendChild(li); });
  var wires = FLOW.map(function () { var l = document.createElementNS('http://www.w3.org/2000/svg', 'line'); flow.appendChild(l); return l; });
  function label(cls) { var e = document.createElement('div'); e.className = 'lab ' + cls; stage.appendChild(e); return e; }
  var dLabs = [0, 1, 2].map(function () { return label(''); }), eLabs = [0, 1, 2].map(function () { return label('ev'); });
  var sLab = label('st');
  var parts = {};
  Object.keys(fleet[0].d.anchors).forEach(function (k) { var e = document.createElement('div'); e.className = 'part'; e.textContent = k; stage.appendChild(e);
    parts[k] = {el: e, v: new THREE.Vector3().fromArray(fleet[0].d.anchors[k])}; });

  var verifiedBad = events.filter(function (e) { return e.k === 'verified' && e.bad; })
    .sort(function (a, b) { return score[b.cell[0]][b.cell[1]] - score[a.cell[0]][a.cell[1]]; });
  var RU_ACT = ['проверить полив', 'проверить сорняки', 'проверить питание', 'осмотреть на месте', 'проверить полив'];
  report.innerHTML = '<h4>Отчёт по полю · список на сегодня</h4><div class="s">Field report · today\'s list</div><ol>' +
    verifiedBad.slice(0, 5).map(function (e, k) { return '<li>Участок ' + name(e.cell[0], e.cell[1]) + ': стресс подтверждён, ' + RU_ACT[k] + '</li>'; }).join('') +
    '</ol><div class="f">' + verifiedBad.length + ' problem plots found, all 64 checked. Close-up photo attached for each.</div>';

  var bar = document.getElementById('bar'), playBtn = document.getElementById('play'), scrub = document.getElementById('scrub');
  var chBtns = CHAPTERS.map(function (ch) { var b = document.createElement('button'); b.type = 'button'; b.className = 'ch'; b.textContent = ch[0];
    b.addEventListener('click', function () { tNow = ch[1]; playing = true; }); bar.appendChild(b); return b; });
  var timeEl = document.createElement('span'); timeEl.className = 'time'; bar.appendChild(timeEl);
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var tNow = 0, playing = !reduce, last = null;
  playBtn.addEventListener('click', function () { if (tNow >= T_END) tNow = 0; playing = !playing; });
  scrub.addEventListener('input', function () { tNow = +scrub.value; });
  window.kzSeek = function (t) { tNow = t; playing = false; };

  /* ------------------------------------------------------------ camera path */
  var KEYS = [[0, [2, 10.5, 12.5], [-1.4, 0, -0.8]], [5, [2, 12.5, 12.5], [-1.4, 1.0, -0.8]], [13, [2.5, 12, 9.5], [-0.8, 0, -0.4]],
              [18.6, [2.5, 12, 9.5], [-0.8, 0, -0.4]], [20.5, [-7.6, 4.4, 6.6], [-5.4, 0.5, -0.4]], [23.5, [-7.6, 4.4, 6.6], [-5.4, 0.5, -0.4]],
              [27, [2, 10, 11.5], [-1.2, 0, -0.7]], [36, [4, 9, 10], [-0.8, 0, -0.6]], [46.5, [2, 11, 10], [-0.8, 0, -0.6]],
              [48.5, [1.6, 19.5, 0.2], [1.6, 0, -1.6]], [52.5, [1.6, 19.5, 0.2], [1.6, 0, -1.6]]];
  var cam = new THREE.PerspectiveCamera(34, 1, 0.02, 80), HOVER = new THREE.Vector3(0, 1.6, 0);
  function vec(a) { return new THREE.Vector3(a[0], a[1], a[2]); }
  function camAt(t) {
    var p, q;
    if (t >= 52.5) {
      var RAD = 1.2, close = new THREE.Vector3(Math.cos(0.9) * RAD, 2.0, Math.sin(0.9) * RAD), f = ease((t - 52.5) / 3.2);
      var a = 0.9 + Math.max(0, t - 55.7) * 0.1, orbit = new THREE.Vector3(Math.cos(a) * RAD, 2.0, Math.sin(a) * RAD);
      var target = t < 55.7 ? close : orbit;
      p = vec(KEYS[KEYS.length - 1][1]).lerp(target, f); q = vec(KEYS[KEYS.length - 1][2]).lerp(HOVER, f);
      return [p, q];
    }
    for (var k = 0; k < KEYS.length - 1; k++) if (t < KEYS[k + 1][0]) break;
    k = Math.min(k, KEYS.length - 2);
    var g = ease((t - KEYS[k][0]) / (KEYS[k + 1][0] - KEYS[k][0]));
    return [vec(KEYS[k][1]).lerp(vec(KEYS[k + 1][1]), g), vec(KEYS[k][2]).lerp(vec(KEYS[k + 1][2]), g)];
  }

  /* ------------------------------------------------------------ one frame of the film at time t */
  var ramp = [L(0xEBD3A0), L(C.likely), L(C.hot)];
  function rampColor(s2) { return s2 < 0.55 ? ramp[0].clone().lerp(ramp[1], s2 / 0.55) : ramp[1].clone().lerp(ramp[2], (s2 - 0.55) / 0.45); }
  var tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3(), COL_BAD = L(C.stress), COL_OK = L(C.healthy), COL_FOG = L(0xE9EEE4);
  function dronePos(i, t) {
    var s2 = simAt(t);
    if (i === 0 && t < M0) return surveyPose(t);
    if (t < M0) return [PADS[i][0], PADS[i][1], 0.12, 0, 0];
    var fr = frameAt(s2), pose = fr[i].slice();
    if (i === 0 && t > 50.5) { var f = ease((t - 50.5) / 3); pose[0] = lerp(pose[0], 3.5, f); pose[1] = lerp(pose[1], 3.5, f); pose[2] = lerp(pose[2], 1.6, f);
      pose[3] = lerp(pose[3], -0.55, f); pose[4] = f < 1 ? 1 : 0; }
    return pose;
  }
  function project(v, w, h) { tmp2.copy(v).project(cam); return [(tmp2.x + 1) / 2 * w, (1 - tmp2.y) / 2 * h, tmp2.z]; }

  function draw(t) {
    var w = stage.clientWidth, h = stage.clientHeight, s2 = simAt(t);
    var cp = camAt(t); cam.position.copy(cp[0]); cam.lookAt(cp[1]);
    /* cell state from the mission events up to now */
    var claim = {}, done = {}, nChecked = 0, nBad = 0;
    events.forEach(function (e) { if (e.s > s2) return; var key = e.cell ? e.cell[0] * N + e.cell[1] : -1;
      if (e.k === 'claim') claim[key] = e.d; if (e.k === 'release') delete claim[key];
      if (e.k === 'verified') { delete claim[key]; done[key] = e; nChecked++; if (e.bad) nBad++; } });
    var dim = clamp01((t - 53) / 2) * 0.55;
    for (var r2 = 0; r2 < N; r2++) for (var c2 = 0; c2 < N; c2++) {
      var m2 = plots[r2][c2], key2 = r2 * N + c2, color = crop[r2][c2].clone();
      var tint = ease((t - scoreT[r2][c2]) / 0.4); if (tint > 0) color.lerp(rampColor(score[r2][c2]), 0.78 * tint);
      if (done[key2]) { var age = clamp01((s2 - done[key2].s) / 0.3); color.lerp(done[key2].bad ? COL_BAD : COL_OK, age); }
      color.lerp(COL_FOG, dim);
      m2.material.color.copy(color);
      var flash = Math.max(0, 1 - Math.abs(t - photoT[r2][c2]) / 0.35) * (t < SV2 + 0.4 ? 1 : 0);
      m2.material.emissive.setRGB(flash * 0.5, flash * 0.5, flash * 0.45);
      var rise = ease((t - scoreT[r2][c2]) / 0.6) * (1 - ease((t - 18) / 1.0));
      var hgt = 1 + rise * score[r2][c2] * 22; m2.scale.y = hgt; m2.position.y = 0.04 + 0.03 * hgt;
      var ol2 = outlines[r2][c2]; ol2.visible = claim[key2] !== undefined && t < 47;
    }
    /* drones */
    var alive = [true, s2 < S_LOST || s2 < 0, true], pos = [];
    for (var i2 = 0; i2 < 3; i2++) {
      var f2 = fleet[i2], pose = dronePos(i2, t);
      f2.holder.position.set(wx(pose[0]), pose[2] + (pose[4] === 0 && pose[2] > 0.5 ? 0.03 * Math.sin(t * 2 + i2) : 0), wz(pose[1]));
      f2.holder.rotation.y = pose[3]; f2.tilt.rotation.z = pose[4] === 1 ? -0.14 : 0;
      setGrey(f2, !alive[i2]);
      var flying = pose[2] > 0.2 && alive[i2];
      f2.d.props.forEach(function (p) { p.group.rotation.y = flying ? t * 31 * p.dir : 0.6; p.group.children.forEach(function (o) { if (o.geometry && o.geometry.type === 'CircleGeometry') o.visible = flying; }); });
      var scanning = (i2 === 0 && t > SV1 && t < SV2) ? 1 : (pose[4] === 2 ? 0.8 : 0);
      f2.cone.material.opacity = scanning * 0.16 * (t < 52 ? 1 : 0);
      var hh = pose[2] - 0.06; f2.cone.scale.set(scanning && i2 === 0 && t < M0 ? 1.4 : 0.9, hh, scanning && i2 === 0 && t < M0 ? 1.4 : 0.9); f2.cone.position.y = -hh / 2;
      pos.push(f2.holder.position.clone());
      /* labels */
      var lp = project(tmp.copy(f2.holder.position).add(new THREE.Vector3(0, 0.45, 0)), w, h);
      var showD = t > 4 && t < 52.5 && lp[2] < 1;
      dLabs[i2].style.display = showD ? 'block' : 'none';
      dLabs[i2].textContent = alive[i2] ? 'D' + (i2 + 1) : 'D' + (i2 + 1) + ' lost'; dLabs[i2].className = 'lab' + (alive[i2] ? '' : ' dead');
      dLabs[i2].style.transform = 'translate(' + lp[0].toFixed(1) + 'px,' + lp[1].toFixed(1) + 'px) translate(-50%,-100%)';
      var ev = null; events.forEach(function (e) { if (e.d === i2 && e.s <= s2 && s2 - e.s < (e.k === 'lost' ? 2.5 : 0.9) && e.k !== 'release') ev = e; });
      var showE = ev && t < 47 && showD;
      eLabs[i2].style.display = showE ? 'block' : 'none';
      if (showE) {
        eLabs[i2].textContent = ev.k === 'claim' ? 'CLAIM ' + name(ev.cell[0], ev.cell[1]) : ev.k === 'verified' ? 'VERIFIED ' + name(ev.cell[0], ev.cell[1]) : 'silent: no I\'M ALIVE';
        eLabs[i2].className = 'lab ev' + (ev.k === 'verified' ? (ev.bad ? ' bad' : ' ok') : '');
        eLabs[i2].style.transform = 'translate(' + lp[0].toFixed(1) + 'px,' + (lp[1] - 24).toFixed(1) + 'px) translate(-50%,-100%)';
      }
    }
    /* radio links */
    var linkUp = t < 31, linkFade = t < 31 ? 1 : 1 - clamp01((t - 31) / 1.5);
    for (i2 = 0; i2 < 3; i2++) {
      var on = (i2 === 0 && t > SV0 && t < SV3) || (t > 19 && t < 47 && alive[i2]);
      tele[i2].material.color.set(linkUp ? C.drone : C.alert);
      setLine(tele[i2], ANT, pos[i2], on ? 0.55 * linkFade * (t < 52 ? 1 : 0) : 0);
    }
    mesh.forEach(function (mm) { var a2 = mm.p[0], b2 = mm.p[1];
      setLine(mm.l, pos[a2], pos[b2], t > 19 && t < 47 && alive[a2] && alive[b2] ? 0.8 : 0); });
    var used = 0;
    function packet(a3, b3, phase, color) { if (used >= pkts.length || phase < 0 || phase > 1) return; var pk2 = pkts[used++];
      pk2.position.copy(a3).lerp(b3, phase); pk2.material.color.set(color); pk2.visible = true; }
    if (t > SV1 && t < SV2) for (var k3 = 0; k3 < 3; k3++) packet(pos[0], ANT, ((t - SV1) / 0.9 + k3 / 3) % 1, C.drone);
    if (t > 19 && t < 23) { var ph = ((t - 19) / 0.8) % 1; packet(pos[0], pos[1], ph, C.accent); packet(pos[0], pos[2], ph, C.accent); packet(pos[0], ANT, ph, C.accent); }
    if (t > 23 && t < 47) {
      for (var a4 = 0; a4 < 3; a4++) { if (!alive[a4]) continue;
        for (var b4 = 0; b4 < 3; b4++) if (b4 !== a4 && alive[b4]) packet(pos[a4], pos[b4], ((t - 23 + a4 * 0.2) / 0.7) % 1, C.brand);
        if (linkUp) packet(pos[a4], ANT, ((t - 23 + a4 * 0.25) / 0.9) % 1, C.drone); }
    }
    for (var u2 = used; u2 < pkts.length; u2++) pkts[u2].visible = false;
    var sp = project(tmp.copy(ANT).add(new THREE.Vector3(0, 0.25, 0)), w, h);
    sLab.style.display = t < 47 && sp[2] < 1 ? 'block' : 'none';
    sLab.textContent = t < 31 || t < 5 ? 'Laptop · ground station' : 'Laptop · link lost';
    sLab.className = 'lab st' + (t >= 31 && t < 52.5 ? ' cut' : '');
    sLab.style.transform = 'translate(' + sp[0].toFixed(1) + 'px,' + sp[1].toFixed(1) + 'px) translate(-50%,-100%)';
    /* captions and panels */
    var ci = 0; CAPS.forEach(function (cc2, k4) { if (t >= cc2[0]) ci = k4; });
    var step = t >= S0 && t < S0 + SD * STEPS.length ? Math.floor((t - S0) / SD) : -1;
    if (step >= 0) { capk.textContent = 'Inside one drone · ' + (step + 1) + ' of 8'; capt.textContent = STEPS[step][1]; capx.textContent = STEPS[step][2]; }
    else { capk.textContent = CAPS[ci][1]; capt.textContent = CAPS[ci][2]; capx.textContent = CAPS[ci][3]; }
    hud.classList.toggle('hide', !(t > 23 && t < 52));
    hud.innerHTML = 'Checked <b>' + nChecked + '</b> / 64<br>Problems found <b>' + nBad + '</b><br>Drones flying <b>' + (alive[1] ? 3 : 2) + '</b>';
    report.classList.toggle('hide', !(t > 47.6 && t < 53.6));
    var inside = t > 55.5;
    stepsEl.classList.toggle('hide', !inside);
    [].forEach.call(stepsEl.children, function (li, k5) { li.classList.toggle('on', k5 === step || (step < 0 && t > S0 + SD * 8)); });
    /* parts and wires */
    var f0 = fleet[0]; f0.d.group.updateMatrixWorld(true);
    var center = project(tmp.setFromMatrixPosition(f0.d.group.matrixWorld), w, h);
    var camC = tmp.setFromMatrixPosition(f0.d.group.matrixWorld).applyMatrix4(cam.matrixWorldInverse).z;
    var scr = {};
    Object.keys(parts).forEach(function (k6) { var pp = parts[k6], wp = pp.v.clone().applyMatrix4(f0.d.group.matrixWorld);
      var sp2 = project(wp, w, h), depth = wp.clone().applyMatrix4(cam.matrixWorldInverse).z; scr[k6] = sp2;
      pp.el.style.display = inside ? 'flex' : 'none';
      pp.el.style.transform = 'translate(' + sp2[0].toFixed(1) + 'px,' + sp2[1].toFixed(1) + 'px)' + (step >= 0 && +k6 === STEPS[step][0] ? ' scale(1.25)' : '');
      pp.el.classList.toggle('on', step >= 0 && +k6 === STEPS[step][0]);
      pp.el.classList.toggle('back', depth < camC - 0.02); });
    FLOW.forEach(function (fl, k7) { var ln = wires[k7], a5 = scr[fl[0]], b5 = scr[fl[1]];
      ln.style.display = inside ? 'block' : 'none';
      ln.setAttribute('x1', a5[0]); ln.setAttribute('y1', a5[1]); ln.setAttribute('x2', b5[0]); ln.setAttribute('y2', b5[1]);
      ln.setAttribute('class', step >= 0 && STEP_WIRE[step] === k7 ? 'on' : (t > S0 + SD * 8 ? 'on' : '')); });
    /* controls */
    scrub.value = t.toFixed(2);
    var chi = 0; CHAPTERS.forEach(function (ch, k8) { if (t >= ch[1]) chi = k8; });
    chBtns.forEach(function (b6, k9) { b6.classList.toggle('on', k9 === chi); });
    timeEl.textContent = Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0') + ' / 1:18';
    playBtn.textContent = playing ? 'Pause' : (t >= T_END ? 'Replay' : 'Play');
    renderer.render(scene, cam);
  }

  function size() { var w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return;
    renderer.setSize(w, h, false); cam.aspect = w / h; cam.fov = w < 760 ? 46 : 34; cam.updateProjectionMatrix(); }
  if (window.ResizeObserver) new ResizeObserver(size).observe(stage); else window.addEventListener('resize', size);
  size();
  function tick(now) {
    if (last !== null && playing) { tNow = Math.min(T_END, tNow + Math.min(0.1, (now - last) / 1000)); if (tNow >= T_END) playing = false; }
    last = now; draw(tNow); requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();
</script>
</body></html>"""

STEPS = [
    ("1 · Start", "The pilot", "Presses Start on the laptop at the field. The first time, the field's border is drawn "
                               "on a map and split into plots."),
    ("2 · Look", "One drone", "Flies one quick high pass and photographs every plot."),
    ("3 · Score", "Kezek's AI", "Turns each photo into 15 numbers (colour, greenness, texture) and one score from 0 "
                                "to 1: how likely the plot is stressed."),
    ("4 · Share", "Radio", "The score map goes to every drone and to the laptop. No internet."),
    ("5 · Claim and check", "Each drone", "Picks the open plot with the best score ÷ (1 + distance), broadcasts CLAIM, "
                                          "flies there, checks it up close and broadcasts VERIFIED."),
    ("6 · Keep going", "The swarm", "If the laptop's radio drops, the drones keep sharing claims with each other. If a "
                                    "drone goes silent, its plot is released and another drone takes it."),
    ("7 · Report", "The farmer", "Gets a short to-do list in Russian with close-up photos of the problem plots only."),
]

LINKS = [
    ("Camera → Kezek computer", "Cable inside the drone", "Photos", "No"),
    ("Kezek computer → flight controller", "Cable (MAVLink)", "The next waypoint", "No"),
    ("Drone ↔ drone", "Mesh radio (ESP-NOW, as in our ESP32 demo, or LoRa)",
     "CLAIM, VERIFIED, I'M ALIVE, the score map", "No"),
    ("Drone ↔ laptop", "Telemetry radio", "Live positions, results, Start and Stop", "No"),
    ("Laptop → farmer", "Printed sheet, PDF, or Telegram/WhatsApp", "To-do list and close-up photos",
     "Only to send it"),
]


@st.cache_resource
def film_html() -> str:
    return FILM.replace("__THREE__", K.asset_text("three.min.js")).replace("__MODEL__", K.asset_text("drone_model.js"))


def render():
    K.style()
    K.header("How it works", "One mission, from Start to the farmer's list, and what happens inside each drone.",
             "A 3D film of the Kezek system: our own drones and the software on them. The field and its scores "
             "are made up for the film; the rule the "
             "drones follow is the same one the simulator and the experiments use.")
    components.html(film_html(), height=720)

    st.markdown("### Step by step")
    st.dataframe(pd.DataFrame(STEPS, columns=["Step", "Who", "What happens"]), hide_index=True, width="stretch")
    st.markdown("### Where the information travels")
    st.dataframe(pd.DataFrame(LINKS, columns=["From → to", "Through", "What", "Needs internet?"]),
                 hide_index=True, width="stretch")
    st.caption("Everything in the field works offline. The internet is only used to send the report afterwards.")
