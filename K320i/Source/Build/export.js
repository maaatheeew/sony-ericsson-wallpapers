const fs=require('fs'),path=require('path'),sharp=require('sharp');
sharp.concurrency(4);
const root=path.resolve(__dirname,'../..'), names=require('./names.json'), work=process.argv[2];
const formats=[['3x4',3600,4800],['iPhone',2640,5736],['macOS',5120,2880]];
const pad=i=>String(i).padStart(2,'0');
async function pack(i){
for (const [fmt,w,h] of formats){
const base=pad(i)+' '+names[i-1];
let input=path.join(work,pad(i)+'-'+fmt+'.png');
const dest=path.join(root,'Wallpapers',fmt,base),limit=fmt==='macOS'?15000000:10000000;
const s=sharp(input,{limitInputPixels:false,failOn:'warning'}).removeAlpha().toColourspace('srgb').withIccProfile('srgb');
const meta=await s.metadata();
if(meta.width!==w||meta.height!==h)throw Error('Wrong dimensions '+input);
let bytes=await s.clone().png({compressionLevel:8,adaptiveFiltering:true}).toBuffer(),ft='png',q=100;
while(bytes.length>limit){
 q-=1;ft='jpg';
 bytes=await s.clone().jpeg({quality:q,chromaSubsampling:'4:4:4',progressive:true,optimiseCoding:true}).toBuffer()
}
fs.writeFileSync(dest+'.'+ft,bytes);
const other=dest+(ft==='jpg'?'.png':'.jpg');
if(fs.existsSync(other))fs.unlinkSync(other);
console.log(base,fmt,ft,q,bytes.length)
}}
(async()=>{for(let arg of process.argv.slice(3))await pack(Number(arg))})().catch(e=>{console.error(e);process.exit(1)})
