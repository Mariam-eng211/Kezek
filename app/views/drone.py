"""The drone: what a Kezek inspection drone carries, as an interactive 3D model.

The model (app/assets/drone_model.js) is the same one rendered behind the Overview page.
three.js is bundled in app/assets, so this page works with Wi-Fi off. Nothing here has been
built or flown: the hackathon hardware is the two ESP32 boards on the Hardware link page.
"""
from __future__ import annotations

import json

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from app import common as K

PARTS = [
    ("Flight controller", "Pixhawk-class autopilot running ArduPilot or PX4. Keeps the drone stable, flies "
                          "GPS waypoints, returns home on low battery or a lost link."),
    ("GPS", "GNSS receiver on a mast, away from motor noise. Tags every photo with its position."),
    ("Companion computer", "Raspberry Pi 5 class, inside the body. Runs the Kezek planner and the AI model and "
                           "sends waypoints to the flight controller over MAVLink."),
    ("Camera", "RGB + near-infrared on a gimbal under the nose, and a five-lens multispectral sensor on the "
               "belly. Near-infrared is what gives NDVI."),
    ("Mesh radio", "Drone-to-drone CLAIM, VERIFIED and HEARTBEAT messages. Our ESP32 boards demonstrate this link."),
    ("Telemetry radio", "The ground link to the operator's laptop. If it drops, Kezek drones keep sharing the work."),
    ("Battery", "Smart LiPo pack that slides in from the rear. Battery limits are not in the simulator yet."),
    ("Motors and propellers", "Four brushless motors on folding carbon arms. Diagonal pairs spin in opposite "
                              "directions."),
]

HARDWARE = [
    ("Airframe", "Quadcopter, 450-650 mm class, folding carbon arms", "Carries everything"),
    ("Flight controller", "Pixhawk-class board, ArduPilot or PX4", "Stable flight, waypoints, failsafes"),
    ("GPS", "GNSS module; RTK later for centimetre accuracy", "Position of every photo"),
    ("Companion computer", "Raspberry Pi 5 class", "Runs the Kezek planner and model"),
    ("Camera", "RGB + near-infrared (multispectral, or NoIR with a filter)", "The photos the model scores"),
    ("Mesh radio", "ESP-NOW, Wi-Fi mesh or LoRa", "Claims and heartbeats between drones"),
    ("Telemetry radio", "Long-range telemetry link", "Ground link to the operator"),
    ("Battery", "LiPo pack", "Power"),
]

VIEWER = """<!doctype html>
<html><head><meta charset="utf-8">
<style>
  @font-face {font-family: 'Golos Text'; src: url('app/static/golos-text-latin-wght-normal.woff2') format('woff2');
              font-weight: 400 900;}
  html, body {margin: 0; background: transparent; font-family: 'Golos Text', system-ui, sans-serif; color: #13261F;}
  .wrap {display: grid; grid-template-columns: minmax(0, 2.1fr) minmax(0, 1fr); gap: 32px; align-items: start;}
  .stage {position: relative; height: 520px; border-radius: 18px; overflow: hidden; cursor: grab; touch-action: none;
          background: radial-gradient(ellipse at 50% 42%, #FAFBF7 0%, #ECF0E7 55%, #DDE4D6 100%);}
  .stage:active {cursor: grabbing;}
  canvas {display: block; width: 100%; height: 100%;}
  .hot {position: absolute; left: 0; top: 0; width: 26px; height: 26px; margin: -13px 0 0 -13px; border-radius: 50%;
        background: #13261F; color: #F1F3EC; border: 0; font: 500 12px 'Golos Text', sans-serif; cursor: pointer;
        display: flex; align-items: center; justify-content: center; padding: 0; transition: opacity .2s, background .2s;}
  .hot.back {opacity: .28;}
  .hot.on {background: #C4472C;}
  .hint {position: absolute; left: 18px; bottom: 14px; font-size: 13px; color: #56655C; pointer-events: none;}
  .spin {position: absolute; right: 14px; bottom: 12px; font: 500 12px 'Golos Text', sans-serif; letter-spacing: .05em;
         text-transform: uppercase; background: transparent; color: #13261F; border: 1.5px solid #13261F;
         border-radius: 999px; padding: 7px 14px; cursor: pointer;}
  .spin:hover {background: #13261F; color: #F1F3EC;}
  ol {list-style: none; margin: 0; padding: 0; border-top: 1px solid #13261F;}
  li button {width: 100%; text-align: left; background: none; border: 0; border-bottom: 1px solid #C3CCBC;
             padding: 13px 2px; display: grid; grid-template-columns: 30px minmax(0, 1fr); gap: 8px; cursor: pointer;
             font: 16px 'Golos Text', sans-serif; color: #13261F;}
  li button .n {color: #56655C; font-size: 13px; padding-top: 2px; font-variant-numeric: tabular-nums;}
  li button .d {display: none; color: #56655C; font-size: 14px; line-height: 1.5; margin-top: 4px;}
  li button.on .n {color: #C4472C;}
  li button.on .d {display: block;}
  .fallback {position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
             color: #56655C; padding: 24px; text-align: center;}
  @media (max-width: 760px) {.wrap {grid-template-columns: minmax(0, 1fr); gap: 16px;} .stage {height: 360px;}}
</style></head>
<body>
<div class="wrap">
  <div class="stage" id="stage"><p class="fallback" id="fb">Loading the 3D model…</p>
    <span class="hint">Drag to turn it around</span><button class="spin" id="spin" type="button">Pause</button></div>
  <ol id="parts"></ol>
</div>
<script>__THREE__</script>
<script>__MODEL__</script>
<script>
var PARTS = __PARTS__;
(function () {
  var stage = document.getElementById('stage'), list = document.getElementById('parts'), active = 0, hots = [];
  function setActive(n) {
    active = active === n ? 0 : n;
    list.querySelectorAll('button').forEach(function (b) { b.classList.toggle('on', +b.dataset.n === active); });
    hots.forEach(function (h) { h.el.classList.toggle('on', h.n === active); });
  }
  PARTS.forEach(function (p, i) {
    var li = document.createElement('li'), b = document.createElement('button');
    b.type = 'button'; b.dataset.n = i + 1;
    b.innerHTML = '<span class="n"></span><span><span class="t"></span><span class="d"></span></span>';
    b.querySelector('.n').textContent = String(i + 1).padStart(2, '0');
    b.querySelector('.t').textContent = p[0]; b.querySelector('.d').textContent = p[1];
    b.addEventListener('click', function () { setActive(i + 1); });
    li.appendChild(b); list.appendChild(li);
  });
  if (!window.THREE) { document.getElementById('fb').textContent = 'The 3D view needs WebGL. The list describes every part.'; return; }
  document.getElementById('fb').remove();
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputEncoding = THREE.sRGBEncoding;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  stage.insertBefore(renderer.domElement, stage.firstChild);
  var scene = new THREE.Scene();

  var env = new THREE.Scene(), geo = new THREE.SphereGeometry(50, 48, 24), pos = geo.attributes.position, cols = [];
  var v = new THREE.Vector3(), c = new THREE.Color(), top = new THREE.Color(0xffffff), mid = new THREE.Color(0xe1e7da),
      low = new THREE.Color(0x5f6a60);
  for (var i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).normalize();
    if (v.y > 0) c.copy(mid).lerp(top, Math.pow(v.y, 0.5)); else c.copy(mid).lerp(low, Math.min(1, -v.y * 2));
    cols.push(c.r, c.g, c.b);
  }
  geo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  env.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
  var pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(env, 0.04).texture;

  var key = new THREE.DirectionalLight(0xfff1e0, 2.2); key.position.set(-4, 9, 5); key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.left = -5; key.shadow.camera.right = 5; key.shadow.camera.top = 5; key.shadow.camera.bottom = -5;
  key.shadow.bias = -0.0008; key.shadow.normalBias = 0.05; key.shadow.radius = 4;
  scene.add(key);
  var rim = new THREE.DirectionalLight(0xffd2a6, 1.2); rim.position.set(5, 3, -6); scene.add(rim);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x7d887e, 0.45));

  var d = kezekDrone(THREE, { spin: !reduce });
  var drone = d.group; drone.position.y = 0.15; scene.add(drone);
  drone.traverse(function (o) { if (o.material && o.material.isMeshStandardMaterial) o.material.envMapIntensity = 0.3; });
  var floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0.16 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -1.6; floor.receiveShadow = true; scene.add(floor);

  var cam = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  Object.keys(d.anchors).forEach(function (k) {
    var el = document.createElement('button'); el.type = 'button'; el.className = 'hot'; el.textContent = k;
    el.setAttribute('aria-label', PARTS[k - 1][0]);
    el.addEventListener('click', function (e) { e.stopPropagation(); setActive(+k); });
    stage.appendChild(el);
    hots.push({ n: +k, el: el, v: new THREE.Vector3().fromArray(d.anchors[k]) });
  });

  var rotY = 0.7, rotX = 0.0, auto = !reduce, drag = null, spinBtn = document.getElementById('spin');
  spinBtn.textContent = auto ? 'Pause' : 'Turn';
  spinBtn.addEventListener('click', function () { auto = !auto; spinBtn.textContent = auto ? 'Pause' : 'Turn'; });
  stage.addEventListener('pointerdown', function (e) {
    if (e.target.closest('button')) return;
    drag = { x: e.clientX, y: e.clientY, ry: rotY, rx: rotX }; stage.setPointerCapture(e.pointerId);
  });
  stage.addEventListener('pointermove', function (e) {
    if (!drag) return;
    rotY = drag.ry + (e.clientX - drag.x) * 0.01;
    rotX = Math.max(-0.35, Math.min(0.6, drag.rx + (e.clientY - drag.y) * 0.005));
  });
  ['pointerup', 'pointercancel'].forEach(function (n) { stage.addEventListener(n, function () { drag = null; }); });

  function size() {
    var w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return;
    renderer.setSize(w, h, false); cam.aspect = w / h;
    var dist = Math.max(10, Math.min(18, 4.4 / (Math.tan(15 * Math.PI / 180) * cam.aspect)));
    cam.position.set(0, 3.1, dist); cam.lookAt(0, -0.25, 0); cam.updateProjectionMatrix();
  }
  if (window.ResizeObserver) new ResizeObserver(size).observe(stage); else window.addEventListener('resize', size);
  size();
  var p = new THREE.Vector3(), q = new THREE.Vector3(), center = new THREE.Vector3();
  function frame() {
    if (auto && !drag) rotY += 0.003;
    drone.rotation.set(rotX, rotY, 0);
    if (!reduce) d.props.forEach(function (pr) { pr.group.rotation.y += 0.55 * pr.dir; });
    renderer.render(scene, cam);
    drone.updateMatrixWorld();
    var w = stage.clientWidth, h = stage.clientHeight;
    center.set(0, 0, 0).applyMatrix4(drone.matrixWorld).applyMatrix4(cam.matrixWorldInverse);
    hots.forEach(function (o) {
      p.copy(o.v).applyMatrix4(drone.matrixWorld);
      q.copy(p).applyMatrix4(cam.matrixWorldInverse);
      p.project(cam);
      o.el.style.transform = 'translate(' + ((p.x + 1) / 2 * w).toFixed(1) + 'px,' + ((1 - p.y) / 2 * h).toFixed(1) + 'px)';
      o.el.classList.toggle('back', q.z < center.z - 0.4);
    });
    requestAnimationFrame(frame);
  }
  frame();
})();
</script>
</body></html>"""


@st.cache_resource
def viewer_html() -> str:
    return (VIEWER.replace("__THREE__", K.asset_text("three.min.js"))
                  .replace("__MODEL__", K.asset_text("drone_model.js"))
                  .replace("__PARTS__", json.dumps(PARTS, ensure_ascii=False)))


def render():
    K.style()
    K.header("The drone", "What a Kezek inspection drone carries. We design our own drones; "
             "at this hackathon it flies as a digital twin.")
    components.html(viewer_html(), height=560)

    st.markdown("### Parts")
    st.dataframe(pd.DataFrame(HARDWARE, columns=["Part", "Example", "Job"]), hide_index=True, width="stretch")
    st.caption("Our own parts estimate: $610-880 per drone (team list, not supplier quotes). Kezek builds and "
               "owns the drones and flies inspections as a service, so a cooperative buys no drone. We build "
               "the first ones after the hackathon.")

    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("### What we bring today")
        st.markdown("Two ESP32 boards stand in for the radios. The **drone board** sends a heartbeat five times "
                    "a second over ESP-NOW; the **ground board** passes it to this app over USB. Unplug the drone "
                    "board and Drone 2 is lost in the simulation; press BOOT and the ground link is cut.")
        if "_pages" in st.session_state:
            st.page_link(st.session_state["_pages"]["Hardware"], label="Open Hardware link")
    with c2:
        st.markdown("### How it would connect")
        st.markdown("""
1. A fast survey flight photographs every plot.
2. The laptop scores the plots and sends the score map to every drone.
3. Each companion computer picks its next plot with the same rule as the simulator, sends the
   waypoint to its flight controller over MAVLink and broadcasts a claim.
4. Silence from a drone releases its claims; the others take over.
5. The pilot can always abort, and flight-controller failsafes stay in charge of safety.
""")
