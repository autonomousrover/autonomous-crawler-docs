import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { bracketFrames, advanceTime } from './timeline.js';
import { nativeGeometry, navigationWheelGeometry } from './geometry.js';

const $ = id => document.getElementById(id);
const ui = Object.fromEntries(['viewer','viewer-message','fallback-poster','model-kind','scenario','play','time','time-label','speed','reset-view','top-view','follow','wireframe','playback-controls','scene-title','scene-description','model-boundary','report-link','source-link','source-stamp','metric-1-name','metric-1','metric-2-name','metric-2','metric-3-name','metric-3'].map(id => [id,$(id)]));
const scene = new THREE.Scene();
scene.background = new THREE.Color('#edf2eb');
const camera = new THREE.PerspectiveCamera(42, 1, .001, 300);
camera.up.set(0,0,1);
let renderer, controls, content = new THREE.Group(), manifest, recording, activeEntry;
let kind = 'mechanics', meshes = [], navRover, navWheels = [], playedDistance = [];
let time = 0, duration = 4, playing = false, loadId = 0, needsRender = true, lastTick = performance.now();
let center = new THREE.Vector3(), previousCenter = null, viewDistance = .7, stageReady = false;
const tempPosition = new THREE.Vector3(), tempQuaternion = new THREE.Quaternion();
scene.add(content);

function status(text, isError = false) {
  ui['viewer-message'].textContent = text;
  ui['viewer-message'].hidden = !text;
  ui.viewer.setAttribute('aria-busy', String(Boolean(text) && !isError));
}

function metric(index, name, value) {
  ui[`metric-${index}-name`].textContent = name;
  ui[`metric-${index}`].textContent = value;
}

function pause() { playing = false; ui.play.textContent = 'Play'; }
function togglePlay() {
  if (!stageReady || kind === 'pcb') return;
  if (!playing && time >= duration) setTime(0);
  playing = !playing;
  ui.play.textContent = playing ? 'Pause' : 'Play';
  lastTick = performance.now();
}

function disposeGroup(group) {
  const materials = new Set(), geometries = new Set();
  group.traverse(node => {
    if (node.geometry) geometries.add(node.geometry);
    if (node.material) for (const material of [].concat(node.material)) materials.add(material);
  });
  geometries.forEach(geometry => geometry.dispose());
  materials.forEach(material => material.dispose());
}

function clearContent() {
  scene.remove(content); disposeGroup(content);
  content = new THREE.Group(); scene.add(content);
  meshes = []; navWheels = []; navRover = null; previousCenter = null;
}

function material(color) { return new THREE.MeshStandardMaterial({color, roughness:.72, metalness:.06}); }

function orientationMark(radius, halfWidth) {
  // A display-only spoke makes the recorded rotation of a symmetric cylinder visible.
  const vertices = [];
  for (const z of [-halfWidth-.00015, halfWidth+.00015]) vertices.push(-radius*.7,0,z,radius*.7,0,z);
  return new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(vertices,3)),new THREE.LineBasicMaterial({color:'#d3ee42'}));
}

function createMechanics(data) {
  for (const description of data.geometries) {
    const s = description.size;
    const geometry = nativeGeometry(description);
    const color = new THREE.Color().setRGB(...description.rgba.slice(0,3));
    const mesh = new THREE.Mesh(geometry,material(color));
    mesh.name = description.name; mesh.castShadow = description.dynamic; mesh.receiveShadow = true;
    if (description.type === 'plane') {
      mesh.material.polygonOffset = true; mesh.material.polygonOffsetFactor = 1; mesh.material.polygonOffsetUnits = 1;
      const grid = new THREE.GridHelper(12,120,'#91a18e','#bac7b5');
      grid.rotateX(Math.PI/2); grid.position.z = .0002; mesh.add(grid);
    }
    if (description.type === 'cylinder') mesh.add(orientationMark(s[0],s[1]));
    content.add(mesh); meshes.push(mesh);
  }
  viewDistance = .68;
}

function line(points, color, width = 1) {
  return new THREE.Line(new THREE.BufferGeometry().setFromPoints(points.map(p => new THREE.Vector3(...p))),new THREE.LineBasicMaterial({color,linewidth:width}));
}

function createNavigation(data) {
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(100,100),material('#e5ece0'));
  ground.receiveShadow = true; ground.position.z = -.001; content.add(ground);
  const grid = new THREE.GridHelper(16,64,'#adbaaa','#cdd7c8'); grid.rotateX(Math.PI/2); content.add(grid);
  content.add(line(data.path.map(p => [p[0],p[1],.002]),'#145e37'));
  content.add(line(data.frames.map(f => [f.x,f.y,.004]),'#c46b18'));
  navRover = new THREE.Group(); content.add(navRover);
  const chassis = new THREE.Mesh(new THREE.BoxGeometry(.17,.086,.036),material('#216d43'));
  chassis.position.z = .055; chassis.castShadow = true; navRover.add(chassis);
  const payload = new THREE.Mesh(new THREE.BoxGeometry(.09,.06,.03),material('#b2cd48'));
  payload.position.z = .11; navRover.add(payload);
  for (const [x,y] of [[1,1],[1,-1],[-1,1],[-1,-1]]) {
    const steering = new THREE.Group(); steering.position.set(x*data.wheelbase_m/2,y*data.track_m/2,data.tire_radius_m);
    const wheel = new THREE.Mesh(navigationWheelGeometry(data.tire_radius_m),material('#263529'));
    // This kinematic display uses local Y as the axle; native MuJoCo uses Z.
    const spokes = new THREE.Group(); spokes.rotateX(Math.PI/2); spokes.add(orientationMark(data.tire_radius_m,.01)); wheel.add(spokes);
    steering.add(wheel); navRover.add(steering); navWheels.push({steering,wheel,front:x>0});
  }
  let travel = 0;
  playedDistance = data.frames.map((f,i) => { if (i) travel += Math.hypot(f.x-data.frames[i-1].x,f.y-data.frames[i-1].y); return travel; });
  viewDistance = 1.35;
}

function compactCAD(group) {
  // KiCad emits thousands of independent CAD faces. Combine only compatible
  // static geometry/material groups, preserving their original world transforms.
  group.updateMatrixWorld(true);
  const batches = new Map();
  group.traverse(node => {
    if (!node.isMesh || Array.isArray(node.material)) return;
    const geometry = node.geometry.clone().applyMatrix4(node.matrixWorld);
    const nonIndexed = geometry.index ? geometry.toNonIndexed() : geometry;
    if (nonIndexed !== geometry) geometry.dispose();
    const key = node.material.uuid + ':' + Object.keys(nonIndexed.attributes).sort().join(',');
    if (!batches.has(key)) batches.set(key,{material:node.material.clone(),geometries:[]});
    batches.get(key).geometries.push(nonIndexed);
  });
  const compact = new THREE.Group();
  for (const batch of batches.values()) {
    const merged = mergeGeometries(batch.geometries);
    if (!merged) throw new Error('CAD face attributes could not be combined');
    batch.geometries.forEach(g => g.dispose());
    const mesh = new THREE.Mesh(merged,batch.material); mesh.castShadow = true; mesh.receiveShadow = true;
    compact.add(mesh);
  }
  disposeGroup(group);
  return compact;
}

async function createPCB(generation) {
  const loaded = await new GLTFLoader().loadAsync('data/carrier.glb');
  if (generation !== loadId) { disposeGroup(loaded.scene); return false; }
  const board = compactCAD(loaded.scene);
  board.rotateX(Math.PI/2); // Native board normal +Y becomes this viewer's +Z.
  const box = new THREE.Box3().setFromObject(board);
  const offset = box.getCenter(new THREE.Vector3());
  board.position.sub(offset); board.position.z = .015;
  content.add(board);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(2,2),material('#e5ece0')); ground.receiveShadow = true; content.add(ground);
  const grid = new THREE.GridHelper(.5,20,'#a6b4a2','#cdd7c8'); grid.rotateX(Math.PI/2); grid.position.z = .0002; content.add(grid);
  center.set(0,0,.015); viewDistance = .28;
  const metadata = await fetchJSON('data/pcb-metadata.json');
  if (generation !== loadId) return false;
  metric(1,'Board width','165 mm'); metric(2,'Board depth','100 mm'); metric(3,'Native triangles',metadata.triangle_count.toLocaleString());
  ui.viewer.dataset.cadMeshes = String(board.children.length);
  return true;
}

function setWireframe() {
  content.traverse(node => {
    if (!node.isMesh) return;
    for (const m of [].concat(node.material)) m.wireframe = ui.wireframe.checked;
  });
  needsRender = true;
}

function resetView(top = false) {
  controls.target.copy(center);
  camera.position.copy(center).add(top ? new THREE.Vector3(.0001,-.0001,viewDistance) : new THREE.Vector3(-.6,-.75,.55).normalize().multiplyScalar(viewDistance));
  controls.minDistance = .05; controls.maxDistance = 80; controls.update();
  previousCenter = center.clone(); needsRender = true;
}

function setTime(value) {
  time = Math.min(duration,Math.max(0,value));
  if (!recording || kind === 'pcb') return;
  const {lo,hi,alpha} = bracketFrames(recording.frames,time);
  const a = recording.frames[lo], b = recording.frames[hi];
  const mix = (x,y) => x+(y-x)*alpha;
  if (kind === 'mechanics') {
    meshes.forEach((mesh,i) => {
      mesh.position.fromArray(a.p[i]).lerp(tempPosition.fromArray(b.p[i]),alpha);
      mesh.quaternion.fromArray(a.q[i]).slerp(tempQuaternion.fromArray(b.q[i]),alpha);
    });
    center.fromArray(a.chassis).lerp(tempPosition.fromArray(b.chassis),alpha);
    metric(1,'Longitudinal x',`${mix(a.chassis[0],b.chassis[0]).toFixed(3)} m`);
    metric(2,'World tilt',`${mix(a.telemetry.tilt_deg,b.telemetry.tilt_deg).toFixed(1)}°`);
    metric(3,'Run outcome',activeEntry.summary.overturned ? 'Tilt exceeded 65°' : activeEntry.summary.distance_m < -.01 ? 'Rollback' : 'Forward / stable');
  } else {
    const x = mix(a.x,b.x), y = mix(a.y,b.y);
    let yawDelta = Math.atan2(Math.sin(b.yaw-a.yaw),Math.cos(b.yaw-a.yaw));
    navRover.position.set(x,y,0); navRover.rotation.z = a.yaw+yawDelta*alpha;
    const travel = mix(playedDistance[lo],playedDistance[hi]);
    navWheels.forEach(({steering,wheel,front}) => { steering.rotation.z = front ? mix(a.steer,b.steer) : 0; wheel.rotation.y = travel/recording.tire_radius_m; });
    center.set(x,y,.055);
    metric(1,'Route progress x',`${x.toFixed(2)} m`);
    metric(2,'Curve residual',`${(mix(a.cross_track_m,b.cross_track_m)*1000).toFixed(0)} mm`);
    metric(3,'Fix age',`${mix(a.fix_age_s,b.fix_age_s).toFixed(2)} s`);
  }
  if (previousCenter && ui.follow.checked) {
    const delta = center.clone().sub(previousCenter); camera.position.add(delta); controls.target.add(delta);
  }
  previousCenter = center.clone(); ui.time.value = String(time);
  ui['time-label'].textContent = `${time.toFixed(2)} / ${duration.toFixed(2)} s`;
  ui.viewer.dataset.time = time.toFixed(3); needsRender = true;
}

async function fetchJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response.json();
}

function populateScenarios(preferred) {
  ui.scenario.replaceChildren();
  if (kind === 'pcb') ui.scenario.add(new Option('Native KiCad carrier','carrier'));
  else {
    const groups = new Map();
    for (const entry of manifest[kind]) {
      if (!groups.has(entry.group)) { const group = document.createElement('optgroup'); group.label = entry.group; groups.set(entry.group,group); ui.scenario.append(group); }
      groups.get(entry.group).append(new Option(entry.label,entry.id));
    }
    const fallback = kind === 'mechanics' ? 'root_0.02' : 'nav_sigma_0.5_drop_True';
    ui.scenario.value = manifest[kind].some(e => e.id === preferred) ? preferred : fallback;
  }
  ui.scenario.disabled = kind === 'pcb';
}

async function loadScene() {
  const generation = ++loadId; pause(); stageReady = false; recording = null; time = 0; clearContent();
  ui['fallback-poster'].hidden = true;
  ui.viewer.dataset.ready = 'false'; ui.play.disabled = true; ui.time.disabled = true;
  for (const name of ['reset-view','top-view']) ui[name].disabled = true;
  status('Loading recorded geometry…');
  ui['playback-controls'].hidden = kind === 'pcb'; ui.follow.closest('label').hidden = kind === 'pcb';
  ui['fallback-poster'].src = `posters/${kind === 'pcb' ? 'pcb' : kind === 'navigation' ? 'navigation' : 'crawler'}.png`;
  ui['fallback-poster'].alt = `Static ${kind} model rendition; recorded scenario may differ.`;
  try {
    if (kind === 'pcb') {
      ui['scene-title'].textContent = 'Bare carrier board';
      ui['scene-description'].textContent = 'A native KiCad 10.0.8 GLB export. Rotate it to inspect the board, copper, pads, solder mask and silkscreen.';
      ui['model-boundary'].textContent = 'Connector-only integration prototype, 165 × 100 mm. No assembled modules are shown; active protection is external. Not fabrication ready.';
      ui['report-link'].href = '../experiments/electrical-pcb.html';
      ui['source-link'].href = `https://github.com/pwdel/autonomous-crawler-lab/blob/${manifest.lab_commit}/pcb/carrier.glb`;
      if (!await createPCB(generation)) return;
      duration = 0;
    } else {
      activeEntry = manifest[kind].find(e => e.id === ui.scenario.value);
      const data = await fetchJSON(`data/${activeEntry.file}`);
      if (generation !== loadId) return;
      recording = data; duration = data.frames.at(-1).t;
      if (kind === 'mechanics') createMechanics(data); else createNavigation(data);
      ui['scene-title'].textContent = activeEntry.label;
      ui['scene-description'].textContent = kind === 'mechanics' ? 'Geometry poses reproduced from the original MuJoCo experiment. Play or scrub through the recorded run; drag to change your view.' : 'A 3-D rendition of the original bicycle-model trace. Green is the planned route; orange is the recorded path. Wheel rotation is derived from travel.';
      ui['model-boundary'].textContent = kind === 'mechanics' ? 'Generic rigid-body geometry and assumed contact parameters. Recorded labels retain the original 2 ms pose-time offset. Spokes are orientation marks, not tire geometry.' : 'Kinematic replay with ideal heading and odometry. This is not a tire-contact simulation, and its instant stop does not establish real braking.';
      ui['report-link'].href = `../experiments/${kind === 'mechanics' ? 'mechanics' : 'drive-navigation'}.html`;
      ui['source-link'].href = `https://github.com/pwdel/autonomous-crawler-lab/blob/${manifest.lab_commit}/results/visuals/${activeEntry.file}`;
      ui.time.max = duration.toFixed(6); ui.time.step = '.002'; setTime(0);
    }
    if (generation !== loadId) return;
    ui['source-stamp'].textContent = `Lab snapshot ${manifest.lab_commit.slice(0,12)} · metres · recorded replay / native CAD`;
    ui.play.disabled = kind === 'pcb'; ui.time.disabled = kind === 'pcb';
    for (const name of ['reset-view','top-view']) ui[name].disabled = false;
    stageReady = true; setWireframe(); resetView();
    ui['fallback-poster'].hidden = true;
    ui.viewer.dataset.ready = 'true'; ui.viewer.dataset.mode = kind; status('');
    const url = new URL(location.href); url.searchParams.set('mode',kind);
    if (kind === 'pcb') url.searchParams.delete('case'); else url.searchParams.set('case',activeEntry.id);
    history.replaceState(null,'',url);
  } catch (error) {
    if (generation !== loadId) return;
    console.error(error); ui['fallback-poster'].hidden = false;
    status('The 3-D scene could not load. Use the static renders and source data below.',true);
  }
}

async function init() {
  try {
    renderer = new THREE.WebGLRenderer({antialias:true,alpha:false});
    renderer.setPixelRatio(Math.min(devicePixelRatio,2)); renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap; renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .85;
    renderer.domElement.tabIndex = 0; renderer.domElement.setAttribute('aria-label','Interactive 3-D model. Drag to orbit; scroll to zoom; Space plays or pauses.');
    ui.viewer.prepend(renderer.domElement); ui['fallback-poster'].hidden = true;
    renderer.domElement.addEventListener('webglcontextlost',event => {
      event.preventDefault(); pause(); stageReady = false;
      ui.viewer.dataset.ready = 'false'; ui['fallback-poster'].hidden = false;
      status('The 3-D context was interrupted. Use the static renders below, or reload to restore the interactive view.',true);
    });
    const environment = new THREE.PMREMGenerator(renderer);
    const room = new RoomEnvironment(); scene.environment = environment.fromScene(room,.04).texture; room.dispose(); environment.dispose();
    scene.environmentIntensity = .45;
    scene.add(new THREE.HemisphereLight(0xffffff,0xa5b89c,.7));
    const sun = new THREE.DirectionalLight(0xffffff,1.5); sun.position.set(-1,-2,4); sun.castShadow = true;
    sun.shadow.mapSize.set(2048,2048); Object.assign(sun.shadow.camera,{left:-1,right:1,top:1,bottom:-1,near:.01,far:12}); sun.shadow.bias = -.00008; scene.add(sun);
    controls = new OrbitControls(camera,renderer.domElement); controls.enableDamping = true; controls.dampingFactor = .12;
    const resize = () => { const {width,height} = ui.viewer.getBoundingClientRect(); renderer.setSize(width,height,false); camera.aspect = width/height; camera.updateProjectionMatrix(); needsRender = true; };
    new ResizeObserver(resize).observe(ui.viewer); resize();
    ui.play.addEventListener('click',togglePlay);
    ui.time.addEventListener('input',() => { pause(); setTime(Number(ui.time.value)); });
    ui['reset-view'].addEventListener('click',() => resetView()); ui['top-view'].addEventListener('click',() => resetView(true));
    ui.wireframe.addEventListener('change',setWireframe);
    ui.follow.addEventListener('change',() => { previousCenter = center.clone(); });
    ui['model-kind'].addEventListener('change',() => { kind = ui['model-kind'].value; populateScenarios(); loadScene(); });
    ui.scenario.addEventListener('change',loadScene);
    renderer.domElement.addEventListener('keydown',event => {
      if (event.code === 'Space') { event.preventDefault(); togglePlay(); }
      if (event.code === 'ArrowLeft' || event.code === 'ArrowRight') { event.preventDefault(); pause(); setTime(time+(event.code === 'ArrowLeft' ? -.1 : .1)); }
    });
    manifest = await fetchJSON('data/manifest.json');
    const params = new URLSearchParams(location.search);
    kind = ['mechanics','navigation','pcb'].includes(params.get('mode')) ? params.get('mode') : 'mechanics';
    ui['model-kind'].value = kind; populateScenarios(params.get('case')); await loadScene();
    renderer.setAnimationLoop(now => {
      const elapsed = Math.min(.1,Math.max(0,(now-lastTick)/1000)); lastTick = now;
      if (playing && stageReady) { const next = advanceTime(time,elapsed,Number(ui.speed.value),duration); setTime(next.time); if (next.ended) pause(); }
      const moved = controls.update();
      if (needsRender || moved || playing) { renderer.render(scene,camera); needsRender = false; }
    });
    document.addEventListener('visibilitychange',() => { lastTick = performance.now(); });
  } catch (error) {
    console.error(error); if (renderer) renderer.domElement.hidden = true;
    ui['fallback-poster'].hidden = false;
    status('Interactive 3-D is unavailable in this browser. The static renders and plots below remain available.',true);
  }
}
init();
