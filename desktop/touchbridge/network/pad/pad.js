"use strict";
const el = id => document.getElementById(id);
const pad = el("pad"), title = el("status"), hint = el("hint");
const secret = location.hash.slice(1);
history.replaceState(null, "", "/");
let ws, prefix, key, probe, sequence = 0, outgoing = 1, incoming = 0;
let pending, flushTimer, lastSent = -10, lastProbe = 0;
const encode = new TextEncoder(), decode = new TextDecoder();
const colors = ["#232625","#294766","#694258","#315a4c","#453f64","#76422c"];
let color = 0;
el("color").onclick = () => {
  color = (color + 1) % colors.length;
  pad.style.background = el("color").style.background = colors[color];
};

function finish() {
  probe = null;
  key = null;
  clearTimeout(flushTimer);
  pending = null;
  if (ws && ws.readyState < 2) ws.close();
  title.textContent = "Disconnected";
  hint.textContent = "Choose Mouse on the computer and scan the new QR code.";
  document.querySelector("footer").hidden = el("stop").hidden = el("color").hidden = true;
}

function nonce(i) {
  const n = new Uint8Array(24);
  n.set(prefix);
  new DataView(n.buffer).setUint32(20, i);
  return n;
}
function transmit(text) {
  if (!key || ws.readyState !== 1 || ws.bufferedAmount > 8192) return finish();
  ws.send(nacl.secretbox(encode.encode(text), nonce(outgoing), key));
  outgoing += 2;
}
function receive(event) {
  const data = new Uint8Array(event.data);
  if (!prefix) {
    if (data.length !== 16) return finish();
    prefix = data;
    return transmit("TouchBridge/1");
  }
  const bytes = nacl.secretbox.open(data, nonce(incoming), key);
  if (!bytes) return finish();
  incoming += 2;
  const text = decode.decode(bytes);
  if (incoming === 2 && /^[0-9]{6}$/.test(text)) {
    title.textContent = text;
    hint.textContent = "If these numbers match, choose Allow on your computer.";
    return;
  }
  const msg = JSON.parse(text);
  if (msg.type !== (probe ? "heartbeat" : "ready")) return finish();
  probe = msg.nonce;
  lastProbe = performance.now();
  if (msg.type === "heartbeat") return transmit(text);
  title.textContent = "Connected";
  hint.textContent = "Slide to move · Tap to click\nTwo fingers to scroll or right-click";
  document.querySelector("footer").hidden = el("stop").hidden = el("color").hidden = false;
}
function connect() {
  if (!/^[0-9a-f]{64}$/.test(secret)) return finish();
  key = Uint8Array.from(secret.match(/../g), x => parseInt(x,16));
  ws = new WebSocket("ws://" + location.host + "/input");
  ws.binaryType = "arraybuffer";
  ws.onmessage = e => {try {receive(e);} catch {finish();}};
  ws.onclose = ws.onerror = finish;
}
function send(action) {
  if (!probe) return;
  if (performance.now() - lastProbe > 1200) return finish();
  transmit(JSON.stringify({...action,version:1,sequence:++sequence,nonce:probe})+"\n");
}
function flush() {
  clearTimeout(flushTimer);
  flushTimer = null;
  if (!pending) return;
  send(pending);
  pending = null;
  lastSent = performance.now();
}
function action(type, fields) {
  flush();
  send({type,...fields});
}
function move(type, dx, dy) {
  if (!probe) return;
  if (pending && pending.type !== type) flush();
  pending ||= {type,dx:0,dy:0};
  pending.dx += dx;
  pending.dy += dy;
  const wait = 6.25 - (performance.now()-lastSent);
  if (wait <= 0 && ws.bufferedAmount < 512) flush();
  else if (!flushTimer) flushTimer = setTimeout(flush, Math.max(4,wait));
}

let fingers = 0, start, last, mode, began, lastTap = -500, gain, velocity, coast, zoomTime = -500;
const dist = (a,b) => Math.hypot(a.x-b.x,a.y-b.y);
function sample(touches) {
  const points = Array.from(touches, p => ({x:p.clientX,y:p.clientY}));
  const n = points.length;
  const x = points.reduce((s,p)=>s+p.x,0)/n;
  const y = points.reduce((s,p)=>s+p.y,0)/n;
  return {x,y,t:performance.now(),spread:points.reduce((s,p)=>s+dist(p,{x,y}),0)/n};
}
function release() {
  if (mode === "drag") action("button_up",{button:"left"});
  mode = "lift";
}
function touch(e) {
  e.preventDefault();
  if (!probe) return;
  const count = e.touches.length;
  if (e.type === "touchcancel") { release(); fingers = 0; return; }
  if (e.type === "touchstart") {
    cancelAnimationFrame(coast);
    title.textContent = hint.textContent = "";
    if (!fingers) began = performance.now();
    if (mode === "drag") release();
    fingers = count;
    start = last = sample(e.touches);
    mode = count > 4 ? "lift" : "tap";
    gain = 1;
    velocity = {x:0,y:0};
    return;
  }
  if (e.type === "touchend") {
    const now = performance.now();
    if (mode === "tap" && now-began < 260 && fingers <= 2) {
      action("click",{button:fingers===1 ? "left" : "right"});
      lastTap = fingers===1 ? now : -500;
    }
    if (mode === "scroll" && now-last.t < 75) {
      let prev = now;
      function tick(t) {
        const dt = Math.min(32, Math.max(0,t-prev));
        prev = t;
        const decay = Math.exp(-dt/125);
        velocity.x *= decay; velocity.y *= decay;
        if (!probe || t-now>520 || Math.hypot(velocity.x,velocity.y)<.03) return;
        move("scroll",-3*velocity.x*dt,3*velocity.y*dt);
        coast = requestAnimationFrame(tick);
      }
      coast = requestAnimationFrame(tick);
    }
    release();
    if (!count) fingers = 0;
    return;
  }
  if (mode === "lift" || count !== fingers) return;
  const p = sample(e.touches), dt = Math.max(4,p.t-last.t);
  const travel = dist(p,start), spread = p.spread-start.spread;
  if (mode === "tap") {
    if (fingers === 1) {
      if (travel < 1.5) return;
      mode = began-lastTap < 290 ? "drag" : "move";
      if (mode === "drag") action("button_down",{button:"left"});
      lastTap = -500;
    } else if (fingers === 2) {
      if (Math.max(Math.abs(spread),travel) < 4) return;
      mode = Math.abs(spread) > travel ? "zoom" : "scroll";
    } else {
      if (Math.abs(spread) > 24 && fingers===4) {
        action("workspace",{direction:spread>0?"down":"up"});
      } else if (travel > 44) {
        const x = p.x-start.x, y = p.y-start.y;
        action("workspace",{direction:Math.abs(x)>Math.abs(y)?(x>0?"right":"left"):(y>0?"down":"up")});
      } else return;
      return release();
    }
  }
  const dx = p.x-last.x, dy = p.y-last.y;
  if (mode === "scroll") {
    velocity.x = .65*velocity.x+.35*Math.max(-2.4,Math.min(2.4,dx/dt));
    velocity.y = .65*velocity.y+.35*Math.max(-2.4,Math.min(2.4,dy/dt));
    move("scroll",-dx*3,dy*3);
  } else if (mode === "zoom") {
    if (Math.abs(spread)>12 && p.t-zoomTime>110) {
      action("zoom",{amount:Math.sign(spread)});
      start = p; zoomTime = p.t;
    }
  } else {
    const v2 = (dx*dx+dy*dy)/(dt*dt);
    gain += (1+1.7*v2/(v2+1.5)-gain)*(1-Math.exp(-dt/24));
    move("move",dx*gain,dy*gain);
  }
  last = p;
}
for (const kind of ["touchstart","touchmove","touchend","touchcancel"])
  pad.addEventListener(kind,touch,{passive:false});
for (const button of ["left","right"]) el(button).onclick = () => action("click",{button});
el("stop").onclick = finish;
window.addEventListener("pagehide",finish);
document.addEventListener("visibilitychange",()=>{ if(document.hidden) finish(); });
setInterval(()=>{ if(probe && performance.now()-lastProbe>2200) finish(); },500);
connect();
