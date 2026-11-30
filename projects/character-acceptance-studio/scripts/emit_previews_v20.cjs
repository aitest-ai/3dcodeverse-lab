// Small actual browser JPEGs in job logs allow review when the task workspace is unavailable.
const fs=require('fs'),path=require('path'),{chromium}=require('playwright');
const R=path.resolve(__dirname,'..'),E=path.join(R,'evidence-v20');
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}),p=await b.newPage({viewport:{width:1200,height:850}});await p.goto('http://localhost:8822/web-v20/');await p.waitForFunction(()=>window.library?.getState().ready,null,{timeout:90000});
 for(const key of ['vivi','vita']){
  await p.evaluate(id=>library.select(id+'-baseline'),key);await p.check('#compare');await p.waitForFunction(()=>library.getState().ready&&library.getState().slots.length===2);await p.uncheck('#showFinding');
  for(const view of ['front','side','back','leftHand']){
   const data=await p.evaluate(view=>{library.chooseClip('Walk');library.seek(.3);library.view(view);library.draw();const c=document.querySelector('#stage canvas'),o=document.createElement('canvas');o.width=800;o.height=Math.round(800*c.height/c.width);o.getContext('2d').drawImage(c,0,0,o.width,o.height);return o.toDataURL('image/jpeg',.72);},view);
   console.log('STUDIO_PREVIEW '+key+' '+view+' '+data);
  }
 }
 await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
