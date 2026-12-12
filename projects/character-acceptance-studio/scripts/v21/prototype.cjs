const { chromium }=require('playwright');
const fs=require('node:fs');
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']});
  const p=await b.newPage({viewport:{width:1290,height:914}});
  p.on('pageerror',e=>console.log('EXCEPTION',e));
  p.on('console',m=>{if(m.type()==='warning')console.log(m.text().slice(0,180))});
  await p.goto('http://127.0.0.1:8851/web-v21/');
  await p.waitForFunction(()=>window.studio&&(studio.getState().ready||studio.getState().error),null,{timeout:65000});
  const state=await p.evaluate(()=>studio.getState());if(!state.ready)throw Error(state.error);
  for(const {id} of JSON.parse(fs.readFileSync('library-v21/catalog.json')).characters){
    await p.evaluate(id=>studio.select(id),id);
    for(const v of ['front','side','back','head','profile','chest']){
      const data=await p.evaluate(v=>{
        studio.view(v);studio.seek(.34);
        const c=document.querySelector('#stage canvas'),o=document.createElement('canvas');
        const close=['head','profile','chest'].includes(v);
        o.width=close?390:290;o.height=close?390:500;const w=c.height*o.width/o.height;
        o.getContext('2d').drawImage(c,(c.width-w)/2,0,w,c.height,0,0,o.width,o.height);
        return o.toDataURL('image/jpeg',.89)
      },v);
      console.log('PIC21',id,v,data)
    }
  }
  await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
