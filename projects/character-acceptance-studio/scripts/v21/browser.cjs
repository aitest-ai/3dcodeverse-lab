// Capture only actual canvas renders. Time sampling is deterministic, not an FPS benchmark.
const { chromium }=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const base='http://127.0.0.1:8851/';
const cast=JSON.parse(fs.readFileSync('library-v21/catalog.json','utf8')).characters;
const offline=process.argv.includes('--offline');
const dir=offline?process.argv[process.argv.indexOf('--offline')+1]:'evidence-v21';
const write=(file,data)=>fs.writeFileSync(path.join(dir,file),Buffer.from(data.split(',')[1],'base64'));
const report={browser:null,roles:[],checks:[],art_approved:false,physical_phone:'untested',game_ready:false};
const errors=[];
async function wait(p) {
  await p.waitForFunction(()=>window.studio&&(studio.getState().ready||studio.getState().error),null,{timeout:65000});
  const state=await p.evaluate(()=>studio.getState());
  if(!state.ready)throw Error(state.error);
  return state;
}

async function visit(b) {
  const p=await b.newPage({viewport:{width:1344,height:987}});
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('console',m=>{if(m.type()==='error'&&m.text().includes('WebGL'))errors.push(m.text().slice(0,180))});
  if(offline)await p.context().setOffline(true);
  await p.goto(offline?require('node:url').pathToFileURL(path.resolve('OPEN_STUDIO_V21.html')).href:base+'web-v21/');
  await wait(p);
  return p
}

async function exercise(p){
  for(const c of cast){
    await p.locator('.card[data-id="'+c.id+'"]').click();
    await p.waitForFunction(id=>studio.getState().ready&&studio.getState().character===id,c.id);
    const state=await wait(p);
    assert.equal(state.variants[0].sha256,c.candidate.sha256);
    const row={id:c.id,sha256:c.candidate.sha256,clips:[],render:state.webgl};
    for(const clip of ['Idle','Walk','Run','Start','Stop','TurnLeft','TurnRight']){
      await p.selectOption('#clip',clip);
      const proof=await p.evaluate(()=>{
        const {duration}=studio.getState();
        studio.seek(.15*duration);
        const a=studio.getState().variants[0];
        studio.seek(.44*duration);
        const b=studio.getState().variants[0];
        return {duration,clip:studio.getState().clip,elapsed:b.clipTime-a.clipTime,
          changed:Object.keys(a.joints).some(k=>a.joints[k].some((v,i)=>Math.abs(v-b.joints[k][i])>1e-6))}
      });
      assert.equal(proof.clip,clip);assert(proof.elapsed>0&&proof.changed,JSON.stringify(proof));row.clips.push(proof)
    }
    report.roles.push(row);
  }
  await p.selectOption('#clip','Walk');
  await p.click('#next');
  const start=await p.evaluate(()=>studio.getState().time);
  await p.click('#prev');
  assert(Math.abs((start-await p.evaluate(()=>studio.getState().time))-1/60)<1e-5);
  await p.click('#play');
  await p.waitForFunction(s=>studio.getState().playing&&studio.getState().time>s,start);
  await p.click('#play');
  assert(!await p.evaluate(()=>studio.getState().playing));
  await p.evaluate(()=>{const rate=document.getElementById('rate');rate.value='.5';rate.dispatchEvent(new Event('input'));});
  assert.equal(await p.textContent('#rateValue'),'0.50×');
  await p.check('#loop');
  const wrapped=await p.evaluate(()=>{const d=studio.getState().duration;studio.seek(d-.05);return studioV21.advance(.3).time});
  assert(Math.abs(wrapped-.1)<1e-4);
  await p.check('#compare');assert.equal((await wait(p)).variants[0].sha256,cast.at(-1).source.sha256);
  await p.selectOption('#partner',cast[0].id);assert.equal((await wait(p)).variants[0].sha256,cast[0].candidate.sha256);
  for(const view of ['head','profile','front','side','back','elbow','chest','hem','knees','feet','path','full']){
    await p.locator('[data-view="'+view+'"]').click();
    assert.equal(await p.locator('.views button.active').getAttribute('data-view'),view)
  }
  await p.click('#addReview');
  const saved=p.waitForEvent('download');await p.click('#exportReview');
  const record=JSON.parse(fs.readFileSync(await (await saved).path(),'utf8')).observations[0];
  assert.deepEqual(record.assets.map(x=>x.id),[cast[0].id,cast.at(-1).id]);
  assert(!record.art_approved);
  report.checks.push('six_cards','42_motion_samples','step_back_and_forward','pause_resume','speed','loop','split_source_and_peer','12_views','export_observation');
  await p.setViewportSize({width:390,height:844});
  await p.locator('[data-view="head"]').click();
  const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
  assert(overflow<=1,'narrow layout overflow '+overflow);
  report.checks.push('390px viewport only');
  await p.screenshot({path:path.join(dir,'narrow.jpg'),quality:89});
  await p.setViewportSize({width:1344,height:987});
  await p.uncheck('#compare');await wait(p);
  if(!offline){
    await p.route('**/'+cast[1].id+'.glb',async route=>{
      const r=await route.fetch(),bytes=Buffer.from(await r.body());bytes[bytes.length-1]^=1;
      await route.fulfill({response:r,body:bytes})
    });
    await p.locator('.card[data-id="'+cast[1].id+'"]').click();
    await p.waitForFunction(()=>studio.getState().error?.includes('SHA-256'));
    assert.equal((await p.evaluate(()=>studio.getState())).variants.length,0);
    await p.unroute('**/'+cast[1].id+'.glb');
    await p.click('#retry');await wait(p);
    report.checks.push('tampered_GLBytes_rejected','retry_recovers')
  }
}

async function still(p,view,width,height,phase=.24){
  return p.evaluate(({view,width,height,phase})=>{
    studio.view(view);studio.seek(phase*studio.getState().duration);
    const c=document.querySelector('#stage canvas'),dst=document.createElement('canvas');
    dst.width=width;dst.height=height;const g=dst.getContext('2d');
    g.imageSmoothingQuality='high';
    const panels=studio.getState().variants.length,src=c.width/panels;
    const w=Math.min(src,c.height*width/height/panels),h=w*panels*height/width;
    for(let i=0;i<panels;i++)g.drawImage(c,src*i+(src-w)*.5,(c.height-h)*.5,w,h,width*i/panels,0,width/panels,height);
    return dst.toDataURL('image/jpeg',.94)
  },{view,width,height,phase})
}

// Make a synchronous turntable of real skinned poses including native A and edited B.
async function video(p,c){
  const tmp=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'port-'));
  let n=0;
  try{
    for(const clip of ['Walk','Run']){
      await p.selectOption('#clip',clip);
      const count=clip==='Walk'?16:12;
      for(let j=0;j<count;j++){
        const data=await p.evaluate(({phase,name,clip})=>{
          const src=document.querySelector('#stage canvas'),out=document.createElement('canvas');
          out.width=1280;out.height=558;
          const ctx=out.getContext('2d');
          ctx.fillStyle='#133837';ctx.fillRect(0,0,out.width,out.height);
          ctx.fillStyle='#fdf8e9';ctx.font='bold 21px sans-serif';
          ctx.fillText(name+'   /   '+clip+'    ·    '+Math.round(phase*100)+'%',20,32);
          const width=src.width/2,h=src.height,w=h*248/470;
          const views=['front','side','back',clip==='Walk'?'elbow':'hem'];
          let col=0;
          for(const view of views){
            studio.view(view);studio.seek(phase*studio.getState().duration);
            for(const i of view==='front'?[0,1]:[1]){
              const x=8+col*254;
              ctx.drawImage(src,width*i+(width-w)/2,0,w,h,x,46,248,470);
              ctx.fillStyle='#fcf6dd';ctx.font='18px sans-serif';
              ctx.fillText(['原角正面','新角正面','新角側面','新角背面',clip==='Walk'?'手肘與袖口':'腰部與衣襬'][col],x+10,543);
              col++
            }
          }
          return out.toDataURL('image/jpeg',.915)
        },{phase:j/count,name:c.name,clip});
        fs.writeFileSync(path.join(tmp,String(n++).padStart(3,'0')+'.jpg'),Buffer.from(data.split(',')[1],'base64'))
      }
    }
    execFileSync('ffmpeg',['-loglevel','error','-framerate','8','-i',path.join(tmp,'%03d.jpg'),'-c:v','libx264','-threads','3','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',path.join(dir,c.id,'motion.mp4')])
  }finally{fs.rmSync(tmp,{recursive:true,force:true})}
}
async function poster(p,photos){
  const data=await p.evaluate(async photos=>{
    const dst=document.createElement('canvas'),g=dst.getContext('2d');
    dst.width=1440;dst.height=958;
    g.fillStyle='#f6f3e9';g.fillRect(0,0,dst.width,dst.height);
    const label=(t,x,y,font,color='#18413d')=>{g.fillStyle=color;g.font=font+' "Noto Sans CJK TC", sans-serif';g.fillText(t,x,y)};
    label('港町人物誌',32,65,'bold 40px');
    label('PORT TOWN    /    06  PORTRAITS',286,62,'bold 17px','#955529');
    label('V21    ·    即時模型截圖    /    待人工美術驗收',1006,62,'18px');
    for(const [i,item] of photos.entries()){
      const x=30+(i%3)*464,y=100+Math.floor(i/3)*421;
      g.fillStyle='#fffefa';g.beginPath();g.roundRect(x,y,450,403,14);g.fill();
      for(const [k,url] of [item.portrait,item.full].entries()){
        const img=new Image();img.src=url;await img.decode();
        g.save();g.beginPath();g.roundRect(x+(k?279:0),y,k?171:276,k?403:306,[13,13,k?13:0,k?13:0]);g.clip();
        g.drawImage(img,x+(k?279:0),y,k?171:276,k?403:306);g.restore()
      }
      label('0'+(i+1),x+15,y+349,'bold 17px','#ae6032');
      label(item.name,x+54,y+351,'bold 27px');
      label(item.trade,x+16,y+382,'17px','#456761');
      label(item.id.toUpperCase(),x+150,y+381,'bold 12px','#6d7c71')
    }
    return dst.toDataURL('image/jpeg',.938)
  },photos);
  write('portraits.jpg',data);
  for(let i=0;i<data.length;i+=19000)console.log('POSTER21 '+data.slice(i,i+19000))
}

async function capture(p){
  fs.mkdirSync(path.join(dir,'thumbs'),{recursive:true});
  const photos=[];
  await p.addStyleTag({content:'#stage{width:1042px!important;height:660px!important;min-height:0!important;}'});
  for(const c of cast){
    fs.mkdirSync(path.join(dir,c.id),{recursive:true});
    await p.evaluate(id=>studio.select(id),c.id);
    await p.selectOption('#clip','Idle');
    const portrait=await still(p,'portrait',480,532);
    const full=await still(p,'full',256,604);
    photos.push({name:c.name,trade:c.trade,id:c.id,portrait,full});
    write('thumbs/'+c.id+'.jpg',await still(p,'portrait',290,252));
    write(c.id+'/portrait.jpg',portrait);
    write(c.id+'/full.jpg',full);
    for(const v of ['front','side','back','head','profile','chest','elbow','hem','feet']){
      const close=!['front','side','back'].includes(v);
      write(c.id+'/'+v+'.jpg',await still(p,v,close?590:355,close?590:640))
      if(['front','side','head','back'].includes(v))console.log('PIC21',c.id,v,await still(p,v,close?298:206,close?298:396))
    }
    await p.evaluate(id=>studio.select(id,'source'),c.id);
    await p.selectOption('#clip','Idle');
    write(c.id+'/before-after.jpg',await still(p,'front',728,640));
    write(c.id+'/face-pair.jpg',await still(p,'head',1008,528));
    console.log('V21 STILLS',c.id)
  }
  await poster(p,photos);
  await p.addStyleTag({content:'#stage{width:766px!important;height:474px!important;}'});
  for(const c of cast){
    await p.evaluate(id=>studio.select(id,'source'),c.id);
    await video(p,c);
    console.log('V21 VIDEO',c.id)
  }
}
(async()=>{
  fs.mkdirSync(dir,{recursive:true});
  const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']});
  report.browser=b.version();
  try{
    if(!offline){const p=await visit(b);await capture(p);await p.close()}
    const q=await visit(b);
    await q.evaluate(()=>studio.seek(.35));
    assert(await q.evaluate(()=>[...document.querySelectorAll('.card img')].every(i=>i.complete&&i.naturalWidth>0)));
    const ui=await q.screenshot({type:'jpeg',quality:86,path:path.join(dir,'viewer.jpg')});
    if(!offline){const u=ui.toString('base64');for(let i=0;i<u.length;i+=19000)console.log('VIEWER21 '+u.slice(i,i+19000))}
    await exercise(q);
    assert.deepEqual(errors,[]);
    fs.writeFileSync(path.join(dir,'browser.json'),JSON.stringify(report,null,2));
    console.log('V21 BROWSER',report.browser,report.roles.length,'roles',report.checks.join(' '));
  }finally{await b.close()}
})().catch(e=>{console.error(e);process.exit(1)});
