const fs=require('fs'),path=require('path'),assert=require('assert'),{chromium}=require('playwright');
const R=path.resolve(__dirname,'..'),E=path.join(R,'evidence-v20'),url=process.env.STUDIO_URL||'http://localhost:8822/web-v20/';
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const p=await b.newPage({viewport:{width:1400,height:1000}}),errors=[],rows=[];
 p.on('pageerror',e=>errors.push(e.message));await p.goto(url);
 await p.waitForFunction(()=>window.library?.getState().ready,null,{timeout:90000});
 const cat=JSON.parse(fs.readFileSync(path.join(R,'library-v20/catalog.json'))),inspection=JSON.parse(fs.readFileSync(path.join(E,'inspection.json')));
 assert.equal(cat.entries.length,2);assert(cat.entries.every(e=>!e.experiment));
 for(const key of ['vivi','vita']){
  const e=cat.entries.find(e=>e.asset_id.includes(key)),d=inspection.diagnostics.entries.find(e=>e.key===key),cold=JSON.parse(fs.readFileSync(path.join(E,key+'-cold.json')));
  await p.evaluate(id=>library.select(id),e.id);
  assert.equal((await p.evaluate(()=>library.getState())).slots[0].sha256,e.model.sha256);
  await p.check('#compare');await p.waitForFunction(()=>library.getState().ready&&library.getState().slots.length===2);
  const changed=new Set(d.changed_vertex_ids),ids=Array.from({length:6648},(_,i)=>i).filter(i=>!changed.has(i)).filter((_,i)=>i%75===0),clips=[];
  for(const clip of ['Idle','Walk','Run','Start','Stop','TurnLeft','TurnRight']){
   const invariant=await p.evaluate(({clip,ids})=>{library.chooseClip(clip);library.setEaseEnabled(true);const count=Math.round(library.getState().duration*60);let max=0;for(let f=0;f<=count;f++){library.seek(f/60,false);const[a,b]=library.region(ids);for(let i=0;i<ids.length;i++)max=Math.max(max,Math.hypot(...a[i].map((v,j)=>v-b[i][j])));}return{clip,samples:count+1,unmodified_vertices_sampled:ids.length,max_error_m:max};},{clip,ids});
   assert(invariant.max_error_m<1e-7);
   await p.evaluate(()=>library.seek(.3,false));const raw=await p.evaluate(()=>library.raw()[1]),names={Facebaked:'Face',Bodybaked:'Body',Hair001baked:'Hair001'};let parity=0;
   for(const mesh of raw.meshes){const expected=cold[clip][names[mesh.name]];assert(expected&&expected.length===mesh.vertices.length);for(let i=0;i<expected.length;i++)parity=Math.max(parity,Math.hypot(...expected[i].map((v,j)=>v-mesh.vertices[i][j])));}
   assert(parity<.00002,clip+' native/browser mismatch '+parity);
   const restored=await p.evaluate(()=>{library.setEaseEnabled(false);const[a,b]=library.raw();let max=0;for(let i=0;i<a.meshes.length;i++)for(let j=0;j<a.meshes[i].vertices.length;j++)max=Math.max(max,Math.hypot(...a.meshes[i].vertices[j].map((v,k)=>v-b.meshes[i].vertices[j][k])));return max;});
   assert(restored<1e-7,'Turning off ease does not restore source');
   await p.evaluate(()=>library.setEaseEnabled(true));clips.push({...invariant,cold_blender_error_m:parity,ease_off_source_error_m:restored});
  }
  for(const f of d.bookmarks){await p.evaluate(id=>library.jumpFinding(id),f.id);assert((await p.evaluate(()=>library.inspectionState())).at_sampled_pose);}
  let pixelsChanged=null,overlayChanged=null;
  if(d.bookmarks.length){
   await p.evaluate(id=>library.jumpFinding(id),d.bookmarks[0].id);
   const on=await p.evaluate(()=>{library.draw();return document.querySelector('#stage canvas').toDataURL()});
   await p.uncheck('#showFinding');const off=await p.evaluate(()=>{library.draw();return document.querySelector('#stage canvas').toDataURL()});overlayChanged=on!==off;assert(overlayChanged);
   await p.evaluate(()=>library.setEaseEnabled(false));assert(!(await p.evaluate(()=>library.inspectionState())).at_sampled_pose);
   const baseline=await p.evaluate(()=>{library.draw();return document.querySelector('#stage canvas').toDataURL()});pixelsChanged=baseline!==off;
   await p.evaluate(()=>library.setEaseEnabled(true));const back=await p.evaluate(()=>{library.draw();return document.querySelector('#stage canvas').toDataURL()});assert(back===off,'Ease switch failed exact restoration');
   await p.check('#showFinding');await p.click('#next');assert(!(await p.evaluate(()=>library.inspectionState())).at_sampled_pose);
  }
  await p.evaluate(()=>{library.chooseClip('Walk');library.seek(.2)});await p.locator('#rate').evaluate(el=>{el.value='.5';el.dispatchEvent(new Event('input',{bubbles:true}))});await p.click('#play');await p.waitForFunction(()=>library.getState().time>.3);await p.click('#play');
  for(const seq of ['walk','turn']){await p.evaluate(id=>library.sequence(id),seq);const plan=await p.evaluate(()=>library.sequencePlan());for(const s of plan.segments){await p.evaluate(t=>library.seek(t+.01,false),s.start);assert.equal((await p.evaluate(()=>library.getState())).slots.at(-1).animation,s.name);}}
  await p.uncheck('#compare');await p.waitForFunction(()=>library.getState().ready&&library.getState().slots.length===1);
  assert.equal((await p.evaluate(()=>library.getState())).slots[0].sha256,e.model.sha256);
  rows.push({key,status:d.status,clips,bookmarks:d.bookmarks.length,overlay_pixels_changed:overlayChanged,ease_pixels_changed_at_bookmark:pixelsChanged,original_pin_restored:true});
 }
 await p.setViewportSize({width:390,height:844});const narrow=await p.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));assert(narrow.scroll<=narrow.width+1);
 await p.screenshot({path:path.join(E,'viewport-390.png'),fullPage:true});
 const bad=await b.newPage();await bad.route('**/evidence-v20/inspection.json',async route=>{const r=await route.fetch();await route.fulfill({response:r,body:(await r.text())+' '})});await bad.goto(url);await bad.waitForFunction(()=>window.library?.getState().ready,null,{timeout:90000});assert(await bad.locator('#compare').isDisabled());await bad.close();
 const tamper=await b.newPage();await tamper.route('**/library-v20/catalog.json',async route=>{const r=await route.fetch(),c=await r.json();c.entries.forEach(e=>e.model.sha256='0'.repeat(64));await route.fulfill({response:r,json:c})});await tamper.goto(url);await tamper.waitForFunction(()=>document.querySelector('#error').textContent.includes('SHA-256'),null,{timeout:90000});assert(!(await tamper.evaluate(()=>library.getState())).ready);await tamper.close();
 await b.close();assert.equal(errors.length,0);
 fs.writeFileSync(path.join(E,'browser-checks.json'),JSON.stringify({entries:rows,errors,renderer:'Actual Chromium WebGL/SwiftShader on GitHub Actions CPU',narrow_viewport:narrow,hash_errors_rejected:true,physical_mobile:'not-tested',human_art:'not-tested'},null,2));
 console.log('V20_ACTUAL_BROWSER_PASS');
})().catch(e=>{console.error(e);process.exit(1)});
