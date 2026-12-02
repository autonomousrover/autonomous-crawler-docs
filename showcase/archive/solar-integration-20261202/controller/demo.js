import {Controller} from './control-model.js';
const $=id=>document.getElementById(id), controller=new Controller();let seq=0,held=false,lastState='';
const names={disarmed:'Disarmed',sync:'Synchronizing at neutral',armed:'Armed',timeout:'Link timeout: neutral latched',stopped:'Stopped: neutral latched','hardware-stop':'Physical disconnect open'};
function receive(now){if($('link').checked)controller.receive({seq:seq++,steer:Number($('steer').value)/100,throttle:Number($('throttle').value)/100,deadman:held},now);}
function render(now){
 const out=controller.outputs();
 if(lastState!==controller.state){$('state').textContent=names[controller.state];lastState=controller.state;}
 const age=now-controller.lastRx;$('lease').textContent=Number.isFinite(age)?`Last accepted command: ${Math.round(age)} ms ago`:'No accepted command';
 $('steer-value').textContent=$('steer').value+'%';$('throttle-value').textContent=$('throttle').value+'%';
 $('permit').textContent=out.permit?'HIGH (requested)':'LOW';$('esc').textContent=out.esc===null?'Inhibited':out.esc+' µs';$('servo').textContent=out.servo===null?'Inhibited':out.servo+' µs';
 for(const [id,us,base] of [['esc-wave',out.esc,90],['servo-wave',out.servo,160]])$(''+id).setAttribute('d',us===null?`M20 ${base}H480`:`M20 ${base}H36V${base-35}H${36+us/5000*420}V${base}H480`);
 $('output-note').textContent=!out.permit?'Signals inhibited. No motor-power or braking claim follows from a flat waveform.':controller.state==='armed'?'Release run for immediate neutral; throttle increases are limited to 100 µs/s.':'Neutral pulses retained while the illustrated control loop is alive. Rearm is explicit.';
 $('run').setAttribute('aria-pressed',String(held));
}
function update(){const now=performance.now();receive(now);controller.tick(now);render(now);}
function release(){held=false;update();}
for(const e of document.querySelectorAll('#controller-demo [disabled]'))e.disabled=false;
$('arm').addEventListener('click',()=>{const now=performance.now();receive(now);$('demo-help').textContent=controller.arm(now)?'Keep requests centered for three seconds. Then hold run and adjust the requests.':'Center requests, release run and restore the link/switch before arming.';render(now);});
$('stop').addEventListener('click',()=>{held=false;controller.stop();render(performance.now());});
$('center').addEventListener('click',()=>{$('steer').value='0';$('throttle').value='0';release();});
$('physical').addEventListener('change',()=>{held=false;controller.setStop($('physical').checked);render(performance.now());});
for(const id of ['steer','throttle','link'])$(id).addEventListener('input',update);
$('run').addEventListener('pointerdown',e=>{if(e.button!==0)return;e.preventDefault();$('run').setPointerCapture(e.pointerId);held=true;update();});
for(const event of ['pointerup','pointercancel','lostpointercapture'])$('run').addEventListener(event,release);
$('run').addEventListener('keydown',e=>{if(e.code==='Space'||e.code==='Enter'){e.preventDefault();held=true;update();}});
$('run').addEventListener('keyup',e=>{if(e.code==='Space'||e.code==='Enter'){e.preventDefault();release();}});
$('run').addEventListener('blur',release);window.addEventListener('blur',release);
// A hidden page stops issuing commands; on return, evaluate expiry BEFORE refreshing.
document.addEventListener('visibilitychange',()=>{held=false;if(!document.hidden){controller.tick(performance.now());update();}});
setInterval(()=>{if(document.hidden)return;const now=performance.now();controller.tick(now);receive(now);render(now);},50);
update();
