/* Kezek inspection drone: one model, used by the 3D view on "The drone" page and by
   tools/hero (the render behind the Overview page). Plain three.js r128, core geometry only.

   Axes: +X is the nose, +Y is up. Units are roughly decimetres (motor-to-motor about 7 dm).
   kezekDrone(THREE, {spin: true}) -> {group, anchors, props}
     anchors: part number -> [x, y, z] point for a numbered label
     props:   [{group, dir}] spin each group about Y in direction dir
*/
function kezekDrone(THREE, opt) {
  opt = opt || {};
  var root = new THREE.Group();

  function std(color, rough, metal, extra) {
    var p = { color: color, roughness: rough, metalness: metal };
    for (var k in (extra || {})) p[k] = extra[k];
    return new THREE.MeshStandardMaterial(p);
  }
  var M = {
    shell: std(0x161c1f, 0.42, 0.3),
    top: std(0x1d2427, 0.34, 0.35),
    band: std(0x3d8a63, 0.45, 0.1),
    carbon: std(0x141619, 0.42, 0.35),
    metal: std(0x6f7377, 0.3, 0.95),
    motor: std(0x1b1d20, 0.32, 0.85),
    plastic: std(0x111315, 0.62, 0.05),
    puck: std(0xd8dad6, 0.55, 0.0),
    glass: std(0x07090c, 0.06, 0.9),
    prop: std(0x0e1011, 0.5, 0.05),
    battery: std(0x2c3236, 0.5, 0.1),
    label: std(0xc9ccc7, 0.6, 0.0)
  };

  function mesh(geo, mat, parent) {
    var m = new THREE.Mesh(geo, mat);
    m.castShadow = true; m.receiveShadow = true;
    (parent || root).add(m);
    return m;
  }
  function roundRect(w, d, r) {
    var s = new THREE.Shape(), x = -w / 2, y = -d / 2;
    s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
    s.lineTo(x + w, y + d - r); s.quadraticCurveTo(x + w, y + d, x + w - r, y + d);
    s.lineTo(x + r, y + d); s.quadraticCurveTo(x, y + d, x, y + d - r);
    s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
    return s;
  }
  /* Average normals of faces that share a corner, so rounded edges shade smoothly. */
  function smooth(geo) {
    var pos = geo.attributes.position, nor = geo.attributes.normal, sums = {}, k, i;
    function key(j) { return Math.round(pos.getX(j) * 1e4) + ',' + Math.round(pos.getY(j) * 1e4) + ',' + Math.round(pos.getZ(j) * 1e4); }
    for (i = 0; i < pos.count; i++) {
      k = key(i); var a = sums[k] || (sums[k] = [0, 0, 0]);
      a[0] += nor.getX(i); a[1] += nor.getY(i); a[2] += nor.getZ(i);
    }
    for (i = 0; i < pos.count; i++) {
      var b = sums[key(i)], l = Math.hypot(b[0], b[1], b[2]) || 1;
      nor.setXYZ(i, b[0] / l, b[1] / l, b[2] / l);
    }
    nor.needsUpdate = true;
    return geo;
  }
  /* A rounded slab lying flat: w along X, d along Z, h tall, centred on the origin. */
  function slab(w, d, r, h, bevel, mat, parent) {
    var geo = new THREE.ExtrudeGeometry(roundRect(w, d, r), {
      depth: h, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel,
      bevelSegments: 8, curveSegments: 16
    });
    geo.rotateX(-Math.PI / 2);
    geo.translate(0, -h / 2, 0);
    if (bevel > 0) smooth(geo);
    return mesh(geo, mat, parent);
  }
  function rod(a, b, r0, r1, mat, parent, seg) {
    var A = new THREE.Vector3().fromArray(a), B = new THREE.Vector3().fromArray(b);
    var len = A.distanceTo(B);
    var m = mesh(new THREE.CylinderGeometry(r1, r0, len, seg || 16), mat, parent);
    m.position.copy(A).add(B).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
    return m;
  }

  /* ---- body ---- */
  slab(2.3, 1.45, 0.46, 0.32, 0.1, M.shell);
  slab(2.36, 1.51, 0.48, 0.035, 0, M.band).position.y = -0.04;
  var top = slab(1.86, 1.12, 0.4, 0.06, 0.1, M.top); top.position.y = 0.3;
  var vent = slab(0.5, 0.7, 0.12, 0.02, 0.02, M.plastic); vent.position.set(-0.45, 0.42, 0);
  // stereo sensors on the nose
  [-0.3, 0.3].forEach(function (z) {
    var s = mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.05, 24), M.glass);
    s.rotation.z = Math.PI / 2; s.position.set(1.255, 0.04, z);
    var ring = mesh(new THREE.TorusGeometry(0.08, 0.012, 8, 24), M.metal);
    ring.rotation.y = Math.PI / 2; ring.position.set(1.27, 0.04, z);
  });
  // battery sliding in from the rear
  var bat = slab(0.9, 0.98, 0.12, 0.24, 0.04, M.battery); bat.position.set(-1.12, 0.05, 0);
  var lab = slab(0.05, 0.6, 0.02, 0.12, 0.01, M.label); lab.position.set(-1.6, 0.05, 0);

  /* ---- GPS mast and puck ---- */
  rod([-0.55, 0.36, 0], [-0.55, 0.78, 0], 0.03, 0.025, M.carbon);
  var puck = mesh(new THREE.CylinderGeometry(0.22, 0.24, 0.08, 40), M.puck); puck.position.set(-0.55, 0.82, 0);
  var dome = mesh(new THREE.SphereGeometry(0.22, 32, 12, 0, Math.PI * 2, 0, Math.PI / 2), M.puck);
  dome.scale.set(1, 0.28, 1); dome.position.set(-0.55, 0.86, 0);

  /* ---- antennas: mesh radio (+Z side) and telemetry (-Z side) ---- */
  [[0.62, M.plastic], [-0.62, M.plastic]].forEach(function (a) {
    var z = a[0];
    var base = mesh(new THREE.CylinderGeometry(0.05, 0.06, 0.08, 16), M.carbon); base.position.set(-0.85, 0.36, z);
    rod([-0.85, 0.38, z], [-1.05, 0.9, z * 1.08], 0.028, 0.02, a[1]);
    var tip = mesh(new THREE.SphereGeometry(0.03, 12, 8), a[1]); tip.position.set(-1.05, 0.9, z * 1.08);
  });

  /* ---- arms, motors, propellers ---- */
  var R = 2.55, props = [], leds = [];
  [[45, 1], [-45, -1], [135, -1], [-135, 1]].forEach(function (spec, i) {
    var a = spec[0] * Math.PI / 180, cx = Math.cos(a), cz = Math.sin(a);
    var x = cx * R, z = cz * R;
    rod([cx * 0.7, 0.05, cz * 0.7], [x, 0.08, z], 0.085, 0.07, M.carbon);
    var hinge = slab(0.34, 0.24, 0.07, 0.18, 0.03, M.shell);
    hinge.position.set(cx * 1.02, 0.06, cz * 1.02); hinge.rotation.y = -a;
    var mount = mesh(new THREE.CylinderGeometry(0.2, 0.22, 0.1, 32), M.carbon); mount.position.set(x, 0.12, z);
    var stator = mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.18, 32), M.motor); stator.position.set(x, 0.25, z);
    var bell = mesh(new THREE.CylinderGeometry(0.205, 0.215, 0.14, 32), M.metal); bell.position.set(x, 0.38, z);
    var cap = mesh(new THREE.CylinderGeometry(0.1, 0.13, 0.05, 32), M.motor); cap.position.set(x, 0.47, z);
    // navigation light under the arm tip: red left, green right, white rear
    var col = cx > 0 ? (cz > 0 ? 0x3cff7a : 0xff3b30) : 0xfff3d6;
    var led = mesh(new THREE.SphereGeometry(0.05, 16, 10), new THREE.MeshBasicMaterial({ color: col }));
    led.position.set(x, 0.02, z); led.castShadow = false; leds.push({ mesh: led, color: col });

    var p = new THREE.Group(); p.position.set(x, 0.52, z); root.add(p);
    mesh(new THREE.CylinderGeometry(0.075, 0.09, 0.08, 24), M.prop, p);
    var blade = new THREE.Shape(), L = 1.22;
    var pts = [];
    for (var k = 0; k <= 16; k++) {
      var t = k / 16, r = 0.06 + t * (L - 0.06);
      var w = (t < 0.3 ? 0.06 + t / 0.3 * 0.085 : 0.145 - (t - 0.3) / 0.7 * 0.09);
      pts.push([r, w]);
    }
    blade.moveTo(pts[0][0], pts[0][1] * 0.65);
    pts.forEach(function (q) { blade.lineTo(q[0], q[1] * 0.65); });
    blade.quadraticCurveTo(L + 0.03, 0, pts[16][0], -pts[16][1] * 0.35);
    for (var j = 16; j >= 0; j--) blade.lineTo(pts[j][0], -pts[j][1] * 0.35);
    var bg = new THREE.ExtrudeGeometry(blade, { depth: 0.018, bevelEnabled: false, curveSegments: 6 });
    bg.rotateX(-Math.PI / 2);
    [0, Math.PI].forEach(function (rot) {
      var holder = new THREE.Group(); holder.rotation.y = rot; p.add(holder);
      var b = mesh(bg, opt.spin ? new THREE.MeshStandardMaterial({ color: 0x0e1011, roughness: 0.5, transparent: true, opacity: 0.55 }) : M.prop, holder);
      b.rotation.x = 0.16 * spec[1];
    });
    if (opt.spin) {
      var c = document.createElement('canvas'); c.width = c.height = 256;
      var g = c.getContext('2d'), grd = g.createRadialGradient(128, 128, 8, 128, 128, 128);
      grd.addColorStop(0, 'rgba(10,12,14,0)'); grd.addColorStop(0.12, 'rgba(10,12,14,0.10)');
      grd.addColorStop(0.75, 'rgba(10,12,14,0.16)'); grd.addColorStop(0.93, 'rgba(30,32,34,0.22)');
      grd.addColorStop(0.97, 'rgba(200,200,200,0.05)'); grd.addColorStop(1, 'rgba(10,12,14,0)');
      g.fillStyle = grd; g.fillRect(0, 0, 256, 256);
      var disc = new THREE.Mesh(new THREE.CircleGeometry(L + 0.02, 72), new THREE.MeshBasicMaterial({
        map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, side: THREE.DoubleSide
      }));
      disc.rotation.x = -Math.PI / 2; disc.position.y = 0.01; p.add(disc);
    }
    props.push({ group: p, dir: spec[1] });
  });

  /* ---- landing gear ---- */
  [-1, 1].forEach(function (s) {
    rod([0.45, -0.22, s * 0.5], [0.55, -1.0, s * 0.86], 0.04, 0.035, M.plastic);
    rod([-0.45, -0.22, s * 0.5], [-0.55, -1.0, s * 0.86], 0.04, 0.035, M.plastic);
    rod([-1.0, -1.0, s * 0.86], [1.0, -1.0, s * 0.86], 0.045, 0.045, M.plastic);
    [-1.0, 1.0].forEach(function (x) {
      var e = mesh(new THREE.SphereGeometry(0.045, 12, 8), M.plastic); e.position.set(x, -1.0, s * 0.86);
    });
  });

  /* ---- gimbal camera (RGB + NIR) under the nose ---- */
  var plate = slab(0.42, 0.52, 0.06, 0.05, 0.015, M.carbon); plate.position.set(0.82, -0.32, 0);
  [-0.25, 0.25].forEach(function (z) {
    var arm = slab(0.1, 0.04, 0.02, 0.32, 0.01, M.carbon); arm.position.set(0.82, -0.5, z);
  });
  var cam = new THREE.Group(); cam.position.set(0.84, -0.62, 0); cam.rotation.z = -0.42; root.add(cam);
  slab(0.44, 0.4, 0.1, 0.3, 0.04, M.shell, cam);
  var lens = mesh(new THREE.CylinderGeometry(0.12, 0.13, 0.1, 40), M.glass, cam);
  lens.rotation.z = Math.PI / 2; lens.position.set(0.27, 0, 0);
  var lring = mesh(new THREE.TorusGeometry(0.125, 0.018, 10, 40), M.metal, cam);
  lring.rotation.y = Math.PI / 2; lring.position.set(0.32, 0, 0);
  var nir = mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.06, 20), M.glass, cam);
  nir.rotation.z = Math.PI / 2; nir.position.set(0.24, 0.1, 0.12);

  /* ---- multispectral sensor on the belly ---- */
  var ms = slab(0.62, 0.42, 0.06, 0.07, 0.02, M.plastic); ms.position.set(-0.15, -0.33, 0);
  [[-0.32, -0.11], [-0.32, 0.11], [-0.15, 0], [0.02, -0.11], [0.02, 0.11]].forEach(function (q) {
    var l = mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.04, 20), M.glass); l.position.set(q[0], -0.39, q[1]);
  });

  return {
    group: root,
    props: props,
    leds: leds,
    anchors: {
      1: [0.25, 0.44, 0],          // flight controller, under the top shell
      2: [-0.55, 0.95, 0],         // GPS puck
      3: [-0.2, 0.05, -0.8],       // companion computer, inside the body
      4: [1.18, -0.68, 0],         // gimbal camera
      5: [-1.05, 0.95, 0.68],      // mesh radio antenna
      6: [-1.05, 0.95, -0.68],     // telemetry antenna
      7: [-1.62, 0.1, 0],          // battery
      8: [1.8, 0.6, 1.8]           // motor and propeller
    }
  };
}
if (typeof module !== 'undefined') module.exports = kezekDrone;
