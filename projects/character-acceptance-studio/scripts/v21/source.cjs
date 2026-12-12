const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']}),p=await b.newPage({viewport:{width:1200,height:880}});p.on('pageerror',e=>console.log(e));await p.goto('http://127.0.0.1:8851/web-v03/');await p.waitForFunction(()=>window.studio?.getState().ready,null,{timeout:60000});
for(const id of ['harbor-courier-review','taiwan-oldman-review']){
 await p.selectOption('#character',id);await p.waitForFunction(id=>studio.getState().ready&&studio.getState().character===id,id,{timeout:45000});
 await p.selectOption('#clip','Idle');for(const view of ['front','side','back','chest','head']){
 const data=await p.evaluate(view=>{studio.seek(.3);studio.view(view==='head'?'front':view);studio.draw();const c=document.querySelector('#stage canvas'),o=document.createElement('canvas');o.width=view==='head'?320:360;o.height=view==='head'?310:510;const w=view==='head'?c.height*.215:c.height*.70,h=view==='head'?c.height*.205:c.height;o.getContext('2d').drawImage(c,(c.width-w)/2,view==='head'?c.height*.08:0,w,h,0,0,o.width,o.height);return o.toDataURL('image/jpeg',.88)},view);console.log('PIC21',id,view,data)
 }}await b.close()})().catch(e=>{console.error(e);process.exit(1)});
