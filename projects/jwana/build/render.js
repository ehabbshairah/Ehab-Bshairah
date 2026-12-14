// usage: node render.js preview t1 t2 ...   |   node render.js range startFrame endFrame out.mov
const { chromium } = require('playwright'); const fs=require('fs'); const {spawn}=require('child_process');
(async()=>{
  const TL=JSON.parse(fs.readFileSync(__dirname+'/timeline.json','utf8'));
  const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
  await p.goto('file://'+__dirname+'/overlay.html'); await p.evaluate(tl=>window.setTL(tl),TL);
  await p.evaluate(()=>document.fonts.ready);
  await p.evaluate(()=>Promise.all([...document.images].map(i=>i.complete?1:new Promise(r=>i.onload=r))));
  const mode=process.argv[2];
  if(mode==='preview'){ for(const t of process.argv.slice(3)){ await p.evaluate(t=>window.render(t),+t);
      await p.screenshot({path:`prev/ov_${t}.png`,omitBackground:true}); } }
  else { const [s,e,out]=[+process.argv[3],+process.argv[4],process.argv[5]];
    const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','png','-i','-','-c:v','png','-pix_fmt','rgba',out]);
    for(let f=s;f<e;f++){ await p.evaluate(t=>window.render(t),f/30);
      const buf=await p.screenshot({omitBackground:true,type:'png'});
      if(!ff.stdin.write(buf)) await new Promise(r=>ff.stdin.once('drain',r));
      if(f%150==0) console.log(out,f); }
    ff.stdin.end(); await new Promise(r=>ff.on('close',r)); }
  await b.close();
})();
