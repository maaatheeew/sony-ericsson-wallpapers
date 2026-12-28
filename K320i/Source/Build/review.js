const sharp=require('sharp'),fs=require('fs'),path=require('path')
sharp.cache(false);sharp.concurrency(4)
const root=path.resolve(__dirname,'../..'),names=require('./names.json')
const sheets=[['3x4',3600,4800,5,240,320],['iPhone',2640,5736,5,196,426],['macOS',5120,2880,3,448,252],['Comparison',128,160,3,342,210]]
const pad=n=>String(n).padStart(2,'0'),entries=[]
async function check(fmt,w,h,cols,dw,dh){
 let gap=24,m=26,cb=fmt==='Comparison'
 let width=cols*(dw+gap)-gap+2*m,height=(dh+58)*Math.ceil(15/cols)+m*2-(cb?0:8)+(cb?40:0)
 let labels='<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+height+'"><rect width="100%" height="100%" fill="#121416"/><g font-family="Helvetica Neue, Arial, sans-serif" font-weight="500" font-size="19" fill="#f3f5f8">'
 if(cb)labels+='<text x="26" y="39" font-size="22">Слева оригинал K320i, справа восстановленный кадр</text>'
 let imgs=[]
 for(let i=1;i<=15;i++){
  const key=pad(i),title=names[i-1],dir=path.join(root,'Wallpapers',cb?'3x4':fmt)
  const files=fs.readdirSync(dir).filter(f=>f.startsWith(key+' '))
  if(files.length!==1)throw Error(key+' missing or duplicates '+dir)
  const file=path.join(dir,files[0]),size=fs.statSync(file).size,src=sharp(file,{failOn:'warning'}),info=await src.metadata()
  if(!cb&&(size>(fmt==='macOS'?15:10)*1e6||info.width!==w||info.height!==h||info.hasAlpha))throw Error(file+' wrong size or format '+JSON.stringify([size,info.width,info.height,info.hasAlpha]))
  const x=(i-1)%cols*(dw+gap)+m,y=Math.floor((i-1)/cols)*(dh+58)+m+(cb?40:0)
  const frame=path.join(root,'Reference/Frames',key+'.png')
  const tw=fmt==='macOS'?h*.8:info.width,th=tw*1.25
  const crop=src.clone().extract({left:(info.width-tw)/2,top:(info.height-th)/2,width:tw,height:th})
  if(!cb){
   const r=await sharp(frame).removeAlpha().raw().toBuffer(),b=await crop.clone().resize(128,160).removeAlpha().raw().toBuffer()
   let err=0; for(let j=0;j<r.length;j++)err+=Math.abs(r[j]-b[j])
   entries.push({id:key,name:title,format:fmt,width:w,height:h,bytes:size,file:files[0],mae:+(err/r.length).toFixed(2)})
   imgs.push({input:await src.clone().resize(dw,dh).png().toBuffer(),left:x,top:y})
  }else{
   imgs.push({input:await sharp(frame).resize(168,210).png().toBuffer(),left:x,top:y})
   imgs.push({input:await crop.resize(168,210).png().toBuffer(),left:x+174,top:y})
  }
  labels+='<text x="'+x+'" y="'+(y+dh+28)+'" fill="#9ba6ae">'+key+'</text><text x="'+(x+34)+'" y="'+(y+dh+28)+'">'+title+'</text>'
 }
 await sharp(Buffer.from(labels+'</g></svg>')).composite(imgs).png().toFile(path.join(root,'Previews',fmt+'.png'))
 console.log(fmt,'ok')
}
(async()=>{
 for(const a of sheets)await check(...a)
 fs.writeFileSync(path.join(root,'Previews','verification.json'),JSON.stringify(entries,null,2))
 for(let a of sheets.slice(0,3)){const x=entries.filter(e=>e.format===a[0]);console.log(a[0],x.length,Math.max(...x.map(e=>e.bytes)),x.map(e=>e.mae))}
})().catch(e=>{console.error(e);process.exitCode=1})
