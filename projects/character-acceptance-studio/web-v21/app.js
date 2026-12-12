import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
const $=id=>document.getElementById(id), stage=$('stage');
const labels={Idle:'待機',Walk:'走路',Run:'跑步',Start:'起步',Stop:'停步',TurnLeft:'左轉身',TurnRight:'右轉身',PoseTest:'原有短姿態測試',Turn:'來源軀幹擺動（非轉身）'};
let registry,entry,variants=[],playing=true,t=0,duration=1,loadEpoch=0,abort,frameCount=0,last=performance.now(),metricLast=last,recording=false;
const reviews=[],loader=new GLTFLoader(),camera=new THREE.PerspectiveCamera(35,1,.01,100);
async function assetFetch(url,options){
  const embedded=window.STUDIO_EMBED?.files[url];
  if(embedded){const bytes=Uint8Array.from(atob(embedded.base64),c=>c.charCodeAt(0));return new Response(bytes,{headers:{'Content-Type':embedded.mime,'Content-Length':String(bytes.length)}})}
  if(window.STUDIO_EMBED) return new Response('Embedded resource missing',{status:404});
  return fetch(url,options);
}
function resourceURL(url){const item=window.STUDIO_EMBED?.files[url];return item?'data:'+item.mime+';base64,'+item.base64:window.STUDIO_EMBED?url.replace(/^\.\.\//,''):url}
let renderer,controls,sequence=null;
const scene=new THREE.Scene();scene.background=new THREE.Color('#e1e7e4');
scene.fog=new THREE.FogExp2(0xe1e7e4,.102);
scene.add(new THREE.HemisphereLight(0xf9faff,0xffe2cc,1.32));
for(const [x,y,z,p,color] of [[-3,5,5,2.45,0xfff0dd],[4,2,3,1.02,0xcde5fc],[2,4,-4,2.85,0xffedc9]]){
  const l=new THREE.DirectionalLight(color,p);l.position.set(x,y,z);scene.add(l)
}
const floor=new THREE.Mesh(new THREE.PlaneGeometry(120,120),new THREE.MeshBasicMaterial({color:0xdce2dd}));floor.rotation.x=-Math.PI/2;floor.position.y=-.002;scene.add(floor);
const grid=new THREE.GridHelper(24,48,0x8aa39b,0xb6c9c1);grid.position.y=-.001;
grid.material.transparent=true;grid.material.opacity=.55;scene.add(grid);
const shade=document.createElement('canvas');shade.width=shade.height=128;
const context=shade.getContext('2d'),grad=context.createRadialGradient(64,64,1,64,64,64);
grad.addColorStop(0,'rgba(42,51,41,.4)');grad.addColorStop(.45,'rgba(43,68,61,.17)');grad.addColorStop(1,'rgba(43,68,61,0)');
context.fillStyle=grad;context.fillRect(0,0,128,128);
const contact=new THREE.Mesh(new THREE.PlaneGeometry(1.06,.78),new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(shade),transparent:true,depthWrite:false}));
contact.rotation.x=-Math.PI/2;scene.add(contact);
try{renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.06;stage.prepend(renderer.domElement);controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=false;controls.minDistance=.2;controls.maxDistance=8;controls.target.set(0,.9,0)}catch(e){fail('無法啟動 WebGL：'+e.message)}
function fail(message){$('error').textContent=message+'\n可按「重新載入」重試。';$('error').hidden=false;$('load').hidden=true;}
function busy(text,value){$('load').hidden=false;$('loadText').textContent=text;$('progress').value=value;}
function dispose(root){root.traverse(o=>{o.geometry?.dispose();for(const m of (Array.isArray(o.material)?o.material:[o.material]))if(m){for(const v of Object.values(m))if(v?.isTexture)v.dispose();m.dispose()}})}
async function loadPinned(asset,signal,onprogress){
  if(!/^[a-f0-9]{64}$/.test(asset.sha256))throw Error('資產缺少有效 SHA-256，拒絕載入');
  const response=await assetFetch(asset.url,{signal,cache:'no-cache'});if(!response.ok)throw Error(`HTTP ${response.status}: ${asset.url}`);
  const chunks=[];let loaded=0;const total=asset.bytes,reader=response.body.getReader();
  while(true){const {value,done}=await reader.read();if(done)break;chunks.push(value);loaded+=value.length;onprogress(loaded,total)}
  if(loaded!==total)throw Error(`檔案長度不符：預期 ${total}，收到 ${loaded}`);
  const bytes=new Uint8Array(loaded);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.length}
  if(!crypto.subtle)throw Error('SHA-256 需要安全來源。請使用 localhost 或 HTTPS 開啟工作室');
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
  if(hash!==asset.sha256)throw Error(`SHA-256 不符，已攔截\n預期 ${asset.sha256}\n實際 ${hash}`);
  const result=await loader.parseAsync(bytes.buffer,new URL('.',new URL(asset.url,location.href)).href);
  return result;
}
async function reload(){
  sequence=null;
  if(!renderer)return;const epoch=++loadEpoch;abort?.abort();abort=new AbortController();playing=false;$('error').hidden=true;busy('載入鎖定資產…',0);
  for(const v of variants){scene.remove(v.root,v.helper);v.mixer.stopAllAction();v.mixer.uncacheRoot(v.root);v.helper.dispose();dispose(v.root)}variants=[];
  entry=registry.characters.find(c=>c.id===$('character').value);const compare=$('compare').checked;
  const partner=$('partner').value;
  $('partner').replaceChildren(new Option('原始身形 · v0.3.0','source'));
  const cast=registry.characters;
  for(const c of cast)if(c!==entry)$('partner').add(new Option(c.name+' · '+c.trade,c.id));
  if(partner!==entry.id&&partner)$('partner').value=partner;
  const other=cast.find(c=>c.id===$('partner').value);
  const which=compare?[other?'partner':'source','candidate']:[$('revision').value];
  const assets=which.map(k=>k==='partner'?other.candidate:entry[k]);
  $('revision').hidden=$('revisionTitle').hidden=compare;$('compareRow').hidden=!compare;
  $('leftLabel').textContent=(compare?'A　':'')+assets[0].label;
  $('rightLabel').hidden=!compare;$('rightLabel').textContent='B　'+entry.candidate.label;
  $('name').textContent=entry.name+'　'+entry.trade;
  $('description').textContent=entry.note;
  $('foliono').textContent='PORTRAIT　'+String(cast.indexOf(entry)+1).padStart(2,'0')+'　/　'+entry.profileSummary;
  for(const card of $('roster').children)card.setAttribute('aria-pressed',String(card.dataset.id===entry.id));
  $('sequenceStatus').textContent='';
  $('downloadLinks').replaceChildren();
  for(const [file,url] of [['GLB 模型',entry.candidate.url],['Blender 母檔',entry.candidate.master],['製作紀錄',entry.candidate.report]]){
    const a=document.createElement('a');a.href=resourceURL(url);a.download=url.split('/').pop();
    a.textContent=entry.name+' · '+file;$('downloadLinks').append(a);
  }
  const pending=[];
  try{
    for(let i=0;i<which.length;i++){
      const variant=which[i],asset=assets[i];
      if(!asset)throw Error('此角色尚無該修正版；請切換原始來源');
      const gltf=await loadPinned(asset,abort.signal,(done,total)=>{if(epoch===loadEpoch)busy(`${asset.label} ${(done/1048576).toFixed(2)} / ${(total/1048576).toFixed(2)} MiB`,(i+done/total)/which.length)});
      if(epoch!==loadEpoch){dispose(gltf.scene);for(const v of pending){v.helper.dispose();dispose(v.root)}return}
      const root=gltf.scene;root.updateMatrixWorld(true);const mixer=new THREE.AnimationMixer(root),helper=new THREE.SkeletonHelper(root);helper.visible=$('skeleton').checked;
      pending.push({root,mixer,helper,clips:gltf.animations,variant,asset,action:null,carry:{x:0,z:0,yaw:0},travel:{x:0,z:0,yaw:0}});
    }
    if(epoch!==loadEpoch){for(const v of pending)dispose(v.root);return}
    variants=pending;for(const v of variants)scene.add(v.root,v.helper);
    const names=variants[variants.length-1].clips.map(c=>c.name);const previous=$('clip').value;$('clip').replaceChildren();
    for(const name of names){const o=new Option(`${labels[name]||name} · ${name}`,name);$('clip').add(o)}
    for(const name of ['Idle','Walk','Run','Start','Stop','TurnLeft','TurnRight'])if(!names.includes(name)){const o=new Option(`${labels[name]} · 此版未提供`,name);o.disabled=true;$('clip').add(o)}
    $('clip').value=names.includes(previous)?previous:names.includes('Idle')?'Idle':names[0];
    if(!names.length)throw Error('此資產沒有動畫；不以 A 姿態冒充待機');
    $('identity').textContent=assets.map(a=>[a.id,a.version,a.sha256].join(' / ')).join(' · ');
    $('profileLink').href=resourceURL(assets.at(-1).profile);
    $('metadata').textContent=JSON.stringify({id:entry.id,version:entry.version,source:entry.provenance,
      license:entry.license,assets:assets.map(({motions,...data})=>data),warnings:entry.warnings},null,2);
    setClip();setView('full');$('load').hidden=true;playing=true;$('play').textContent='暫停';
    window.dispatchEvent(new CustomEvent('studio-ready'));
  }catch(e){for(const v of pending){if(!variants.includes(v))dispose(v.root)}if(epoch===loadEpoch&&e.name!=='AbortError')fail(e.message)}
}
function setClip(preserveCarry=false){
  if(!preserveCarry)for(const v of variants)v.carry={x:0,z:0,yaw:0};
  t=0;const name=$('clip').value;let missing=false;
  for(const v of variants){v.mixer.stopAllAction();const clip=v.clips.find(c=>c.name===name);v.action=null;if(!clip){v.root.visible=false;missing=true;continue}v.root.visible=true;v.action=v.mixer.clipAction(clip);v.action.setLoop(THREE.LoopOnce,1);v.action.clampWhenFinished=true;v.action.play()}
  duration=variants.at(-1)?.action?.getClip().duration||1;$('timeline').max=duration;
  $('loop').checked=['Idle','Walk','Run','PoseTest'].includes(name);
  const meta=entry.motions?.[name];$('clipNote').textContent=(meta?.note||'來源原有片段；動態美術未核准。')+(missing?' A 來源無同名片段，僅顯示 B；不可視為修改前對照。':'');
  $('motionNote').textContent=`原生根位移${meta?.speed_mps?` · ${meta.speed_mps.toFixed(2)} m/s`:''}；接地已烘焙，非遊戲端即時IK。`;
  evaluate();
}
function motionAt(v,time){
  const m=v.asset.motions?.[$('clip').value],a=m?.trajectory;
  if(!a?.length)return {x:0,z:(m?.speed_mps||0)*time,yaw:0};
  const f=Math.max(0,Math.min(a.length-1,time/(m.duration_s||duration)*(a.length-1))),i=Math.floor(f),b=a[Math.min(i+1,a.length-1)],w=f-i;
  return {x:a[i].x+(b.x-a[i].x)*w,z:a[i].z+(b.z-a[i].z)*w,yaw:a[i].yaw+(b.yaw-a[i].yaw)*w};
}
function rotateXZ(p,y){return {x:Math.cos(y)*p.x+Math.sin(y)*p.z,z:-Math.sin(y)*p.x+Math.cos(y)*p.z};}
function evaluate(){
  for(const v of variants)if(v.action){const ownDuration=v.action.getClip().duration,ownTime=$('phaseSync').checked?t/duration*ownDuration:Math.min(t,ownDuration);v.action.reset();v.action.play();v.mixer.setTime(ownTime);v.clipTime=ownTime;const local=motionAt(v,ownTime),r=rotateXZ(local,v.carry.yaw);v.travel={x:v.carry.x+r.x,z:v.carry.z+r.z,yaw:v.carry.yaw+local.yaw};
    if(v.asset.motion_kind==='root-motion'){v.root.rotation.y=v.carry.yaw;v.root.position.set($('groundMotion').checked?-r.x:v.carry.x,0,$('groundMotion').checked?-r.z:v.carry.z)}else{v.root.position.set(0,0,0);v.root.rotation.y=0}
    v.root.updateMatrixWorld(true);
  }
  const shown=variants.find(v=>v.variant==='candidate')||variants[0];if($('rootReadout')&&shown)$('rootReadout').textContent=`${shown.variant==='candidate'?'B 根位移':'A 根位移'} X ${shown.travel.x.toFixed(2)} m / Z ${shown.travel.z.toFixed(2)} m · 朝向 ${(shown.travel.yaw*180/Math.PI).toFixed(0)}°`;
  $('timeline').value=t;$('time').textContent=`${t.toFixed(3)} / ${duration.toFixed(3)} s`;
}
function advanceCarry(v){const local=motionAt(v,v.action?.getClip().duration||duration),r=rotateXZ(local,v.carry.yaw);v.carry.x+=r.x;v.carry.z+=r.z;if(v.asset.motion_kind==='root-motion')v.carry.yaw+=local.yaw;}
async function startSequence(names){sequence=null;$('compare').checked=false;$('revision').value='candidate';await reload();sequence={clips:names,index:0};$('clip').value=names[0];setClip();$('loop').checked=false;playing=true;$('play').textContent='暫停';$('sequenceStatus').textContent=`串接1/${names.length} · ${names[0]}（無混合）`;}
$('chainWalk').onclick=()=>startSequence(['Idle','Start','Walk','Walk','Stop','Idle']);
$('chainTurn').onclick=()=>startSequence(['Idle','TurnLeft','Idle','TurnRight','Idle']);
$('stopChain').onclick=()=>{sequence=null;playing=false;$('sequenceStatus').textContent='串接結束；可逐格檢查目前片段。';$('play').textContent='播放';};
$('phaseSync').onchange=evaluate;$('groundMotion').onchange=evaluate;
function setView(name){
  if(!controls)return;
  const h=entry?.height_m||1.7;
  const views={
    front:[[0,.99,3.48],[0,.91,0]],side:[[3.48,.99,0],[0,.91,0]],back:[[0,.99,-3.48],[0,.91,0]],
    full:[[1.50,1.16,3.2],[0,.91,0]],path:[[5.2,3.5,5.2],[0,.8,1.0]],
    elbow:[[1.12,h*.67,.86],[.21,h*.66,0]],chest:[[.15,h*.76,1.17],[0,h*.76,0]],
    hem:[[0,h*.53,1.38],[0,h*.53,0]],feet:[[.55,.2,1.28],[0,.1,0]],
    knees:[[1.1,.62,1.52],[0,.5,0]],
    head:[[0,.025,.83],[0,0,0]],profile:[[.82,.025,.12],[0,0,0]],portrait:[[.37,.07,.90],[0,0,0]]
  };
  const [pos,target]=views[name]||views.full;
  tracked=['head','profile','portrait'].includes(name)?name:null;
  grid.visible=!tracked;
  camera.position.fromArray(pos);controls.target.fromArray(target);controls.update();
  for(const b of document.querySelectorAll('[data-view]'))b.classList.toggle('active',b.dataset.view===name);
}
let tracked=null;
const panelCamera=new THREE.PerspectiveCamera();
function draw(){
  if(!renderer)return;const w=stage.clientWidth,h=stage.clientHeight;const split=variants.length===2,panels=split?2:1;
  if(renderer.domElement.clientWidth!==w||renderer.domElement.clientHeight!==h||renderer.domElement.width!==Math.floor(w*renderer.getPixelRatio()))renderer.setSize(w,h,false);
  renderer.setScissorTest(true);camera.aspect=(w/panels)/h;camera.updateProjectionMatrix();
  for(let i=0;i<panels;i++){variants.forEach((v,j)=>{v.root.visible=!!v.action&&j===i;v.helper.visible=v.root.visible&&$('skeleton').checked});const x=Math.floor(i*w/panels),width=i===panels-1?w-x:Math.floor(w/panels);const v=variants[i];grid.position.x=$('groundMotion').checked&&v?-v.travel.x%0.5:0;grid.position.z=$('groundMotion').checked&&v?-v.travel.z%0.5:0;contact.position.set($('groundMotion').checked?0:v?.travel.x||0,0,$('groundMotion').checked?0:v?.travel.z||0);
    renderer.setViewport(x,0,width,h);renderer.setScissor(x,0,width,h);
    panelCamera.copy(camera);
    if(tracked&&v){
      const head=v.root.getObjectByName('Head')||v.root.getObjectByName('head');
      const focus=head.getWorldPosition(new THREE.Vector3());
      focus.y+=head.name==='Head' ? .07 : .018;
      if(tracked==='portrait')focus.y-=.045;
      panelCamera.position.add(focus);
    }
    const minWidth=tracked ? .37 : 1.12;
    panelCamera.zoom=Math.min(1,Math.max(.48,panelCamera.aspect*camera.position.distanceTo(controls.target)*.63/minWidth));
    panelCamera.updateProjectionMatrix();
    renderer.render(scene,panelCamera)
  }
  renderer.setScissorTest(false);
}
function snapshot(){draw();return {schema_version:1,studio_version:registry.version,character_id:entry.id,version:entry.version,assets:variants.map(v=>({id:v.asset.id,version:v.asset.version,variant:v.variant,sha256:v.asset.sha256})),clip:$('clip').value,time_s:t,rate:Number($('rate').value),loop:$('loop').checked,grid_motion:$('groundMotion').checked,camera:{tracked,position:camera.position.toArray(),target:controls.target.toArray()},root_state:variants.map(v=>({variant:v.variant,carry:v.carry,travel:v.travel,clip_time_s:v.clipTime})),phase_sync:$('phaseSync').checked,sequence,recorded_at:new Date().toISOString(),environment:{userAgent:navigator.userAgent,webgl:renderer.getContext().getParameter(renderer.getContext().VERSION)},art_approved:false,game_ready:false}}
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)}
$('play').onclick=()=>{playing=!playing;$('play').textContent=playing?'暫停':'播放'};
for(const [id,sign] of [['prev',-1],['next',1]])$(id).onclick=()=>{playing=false;$('play').textContent='播放';t=Math.max(0,Math.min(duration,t+sign/(entry?.fps||30)));evaluate()};
$('timeline').oninput=()=>{playing=false;$('play').textContent='播放';t=Number($('timeline').value);evaluate()};
$('rate').oninput=()=>{$('rateValue').textContent=Number($('rate').value).toFixed(2)+'×'};
for(const id of ['character','revision','compare','partner'])$(id).onchange=reload;$('retry').onclick=reload;$('clip').onchange=()=>{sequence=null;setClip()};
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>setView(b.dataset.view);
$('png').onclick=()=>{if(variants.length){draw();renderer.domElement.toBlob(b=>download(b,`${entry.id}-${$('clip').value}-${t.toFixed(3)}.png`))}};
$('record').onclick=()=>{
  if(recording||!variants.length)return;
  if(!window.MediaRecorder||!renderer.domElement.captureStream){$('recordStatus').textContent='此瀏覽器未提供錄影；可儲存逐格 PNG。';return}
  const mime=['video/webm;codecs=vp9','video/webm;codecs=vp8','video/webm'].find(s=>MediaRecorder.isTypeSupported(s));if(!mime){$('recordStatus').textContent='此瀏覽器不支援 WebM；請儲存逐格 PNG。';return}
  recording=true;$('record').disabled=true;const stream=renderer.domElement.captureStream(24),chunks=[],rec=new MediaRecorder(stream,{mimeType:mime});rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};rec.onstop=()=>{download(new Blob(chunks,{type:mime}),`${entry.id}-${$('clip').value}.webm`);stream.getTracks().forEach(t=>t.stop());recording=false;$('record').disabled=false;$('recordStatus').textContent='已儲存。軟體繪圖可能掉格，請搭配逐格檢查。'};rec.start();$('recordStatus').textContent='錄製中… 6 秒';setTimeout(()=>rec.stop(),6000)
};
$('addReview').onclick=()=>{if(!variants.length)return;const r={...snapshot(),region:$('region').value,verdict:$('verdict').value,notes:$('notes').value.trim()};reviews.push(r);$('reviewCount').textContent=`${reviews.length} 筆`;
  const li=document.createElement('li');li.textContent=`${r.character_id} / ${r.clip} @ ${r.time_s.toFixed(3)}s · ${r.region} · ${r.verdict}：${r.notes}`;$('reviewItems').append(li);$('notes').value=''};
$('exportReview').onclick=()=>download(new Blob([JSON.stringify({schema_version:1,observations:reviews,art_approved:false,game_ready:false},null,2)],{type:'application/json'}),'character-review.json');
window.studio={
  async select(id,partner=null){
    $('character').value=id;
    $('compare').checked=!!partner;
    $('revision').value='candidate';
    if(partner&&!Array.from($('partner').options).some(o=>o.value===partner))$('partner').add(new Option('對照',partner));
    $('partner').value=partner||'source';
    await reload();
    if(!this.getState().ready)throw Error(this.getState().error||'載入尚未完成');
  },
  getState:()=>({ready:variants.length>0&&$('error').hidden&&$('load').hidden,loading:!$('load').hidden,error:$('error').hidden?null:$('error').textContent,character:entry?.id,clip:$('clip').value,time:t,duration,playing,sequence,variants:variants.map(v=>{const joints={};v.root.traverse(o=>{if(o.isBone&&/foot_|hand_|pelvis|spine_03/.test(o.name))joints[o.name]=o.getWorldPosition(new THREE.Vector3()).toArray()});return {variant:v.variant,clips:v.clips.map(c=>c.name),sha256:v.asset.sha256,joints,travel:v.travel,clipTime:v.clipTime,carry:v.carry}}),webgl:renderer?.getContext().getParameter(renderer.getContext().VERSION)}),seek(seconds){playing=false;t=Math.max(0,Math.min(duration,seconds));evaluate();draw()},view:setView,snapshot,draw};

function rawFootVertices(v){
  v.root.updateMatrixWorld(true);const rows=[];
  v.root.traverse(mesh=>{if(!mesh.isSkinnedMesh||!(/Sneaker_rubber|Anatomical_Sneakers|shoes03/i.test(mesh.name)))return;mesh.skeleton.update();const p=mesh.geometry.attributes.position,si=mesh.geometry.attributes.skinIndex,sw=mesh.geometry.attributes.skinWeight;
    for(let i=0;i<p.count;i++){let left=0,right=0;for(let k=0;k<4;k++){const name=mesh.skeleton.bones[si.getComponent(i,k)]?.name||'',weight=sw.getComponent(i,k);if(name.endsWith('_l'))left+=weight;if(name.endsWith('_r'))right+=weight}const point=new THREE.Vector3().fromBufferAttribute(p,i);mesh.applyBoneTransform(i,point);point.applyMatrix4(mesh.matrixWorld);if($('groundMotion').checked&&v.asset.motion_kind==='root-motion'){point.x+=v.travel.x;point.z+=v.travel.z}rows.push({key:mesh.name+':'+i,side:left>=right?'l':'r',p:point.toArray(),sole:/Sneaker_rubber|shoes03/i.test(mesh.name)});
    }
  });return rows;
}
window.studioV21={sample(time){playing=false;t=Math.max(0,Math.min(duration,time));evaluate();return variants.filter(v=>v.action).map(v=>({variant:v.variant,vertices:rawFootVertices(v),travel:v.travel}));},state:()=>window.studio.getState()};

function advanceBy(dt){
  if(!playing||!variants.length||!$('error').hidden)return;
  t+=dt*Number($('rate').value);let guard=0;
  while(t>duration&&guard++<30){const extra=t-duration;
    if(sequence&&sequence.index<sequence.clips.length-1){variants.forEach(advanceCarry);sequence.index++;$('clip').value=sequence.clips[sequence.index];setClip(true);t=extra;$('loop').checked=false;$('sequenceStatus').textContent=`串接${sequence.index+1}/${sequence.clips.length} · ${$('clip').value}（無混合）`;}
    else if($('loop').checked){variants.forEach(advanceCarry);t=extra;}
    else{t=duration;playing=false;$('play').textContent='播放';break;}
  }
  evaluate();
}
window.studioV21.advance=seconds=>{playing=true;advanceBy(seconds);playing=false;return studio.getState()};
function animate(now){requestAnimationFrame(animate);const dt=Math.min(1,(now-last)/1000);last=now;advanceBy(dt);draw();frameCount++;if(now-metricLast>1500){$('metrics').textContent=`${(frameCount*1000/(now-metricLast)).toFixed(1)} fps · ${renderer?.getContext().getParameter(renderer.getContext().VERSION)||'無 WebGL'} · 0.5 m 網格`;frameCount=0;metricLast=now}}

try{
  const response=await assetFetch('../library-v21/catalog.json',{cache:'no-cache'});
  if(!response.ok)throw Error('請先解壓縮 V21 交付包，或依使用說明建置角色目錄。');
  registry=await response.json();
  $('count').textContent=registry.characters.length+' 位';
  for(const c of registry.characters){
    $('character').add(new Option(c.name+' · '+c.version,c.id));
    const b=document.createElement('button'),img=new Image(),name=document.createElement('strong'),job=document.createElement('span');
    b.className='card';b.dataset.id=c.id;img.alt='';img.src=resourceURL('../evidence-v21/thumbs/'+c.id+'.jpg');
    img.onerror=()=>{img.hidden=true};name.textContent=c.name;job.textContent=c.trade;
    b.append(img,name,job);b.onclick=()=>{$('character').value=c.id;$('revision').value='candidate';reload()};
    $('roster').append(b)
  }
  await reload();requestAnimationFrame(animate)
}catch(e){fail(e.message)}
