// 1:1 pixel samples from the final exports, plus a material override proof.
const sharp=require('sharp'), fs=require('fs'), path=require('path'), names=require('./names.json')
sharp.cache(false);sharp.concurrency(2)
const root=path.resolve(__dirname,'../..'),out=path.join(root,'Previews','Review')
fs.mkdirSync(out,{recursive:true})
const id=k=>('0'+k).slice(-2)
const centres=[[93,123],[31,92],[84,68],[81,79],[60,28],[46,43],[88,88],[23,55],[64,66],[49,91],[103,81],[47,62],[48,92],[68,70],[56.4,37.6]]
const title=k=>id(k)+'   '+names[k-1]
function get(k,dir=path.join(root,'Wallpapers'),fmt='3x4'){
 const folder=path.join(dir,fmt)
 return path.join(folder,fs.readdirSync(folder).find(file=>file.startsWith(id(k)+' ')))
}
async function crop(file,k,w,h,tail=false,xy){
 const [u,v]=tail?[-17,42]:xy||centres[k-1]
 const {width:W,height:H}=await sharp(file).metadata()
 const scale=Math.min(W/128,H/160)
 return sharp(file).extract({left:Math.round(W/2+(u-64)*scale-w/2),top:Math.round(H/2+(v-80)*scale-h/2),width:w,height:h}).png().toBuffer()
}
async function board(mode,list,width,height,cols,heading,sub,columns,name,previous,fmt='3x4'){
 let rows=Math.ceil(list.length/cols),m=30,gap=24,pad=8
 let cw=width*columns+pad*(columns-1),ch=height+55
 let W=m*2+(cw+gap)*cols-gap,H=m+98+rows*ch
 let text='<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'" height="'+H+'"><rect width="100%" height="100%" fill="#111316"/><g font-family="Helvetica Neue,Arial,sans-serif" fill="#fcfcfc">'
 text+='<text x="'+m+'" y="41" font-weight="600" font-size="29">'+heading+'</text><text x="'+m+'" y="73" fill="#b4bdc7" font-size="19">'+sub+'</text>'
 let imgs=[]
 for(let j=0;j<list.length;j++){
  let entry=list[j], k=entry.id||entry, x=m+(cw+gap)*(j%cols), y=102+ch*Math.floor(j/cols)
  const rim=k===15&&(mode==='before'||mode==='detail'&&fmt==='macOS')
  const tail=k===8&&(mode==='before'||mode==='detail'&&fmt==='macOS')
  const files=mode==='detail'?[get(k,undefined,fmt)]:mode==='clay'?[path.join(out,'Clay-'+id(k)+'.png'),get(k)]:[get(k,previous,(rim||tail)?'macOS':fmt),get(k,undefined,(rim||tail)?'macOS':fmt)]
  for(let i=0;i<files.length;i++){
   const input=rim?await sharp(files[i]).extract({left:Math.round(4150-width/2),top:Math.round(2150-height/2),width,height}).png().toBuffer():mode==='clay'?await sharp(files[i]).resize(width,height).png().toBuffer():await crop(files[i],k,width,height,tail,entry.xy)
   imgs.push({input,left:x+i*(width+pad),top:y})
  }
  text+='<text x="'+x+'" y="'+(y+height+29)+'" font-size="19" fill="#e4e9ed">'+title(k)+(entry.label?'    /    '+entry.label:'')+(rim||tail?'    macOS':'')+'</text>'
 }
 if(mode==='clay'){
  const lines=['Слева те же объекты с серым материалом.','У стеклянных шаров оставлена прозрачность,','чтобы были видны детали внутри.','Справа рендер со штатными материалами.']
  text+=lines.map((s,j)=>'<text x="'+(m+cw+gap)+'" y="'+(102+3*ch+112+j*33)+'" font-size="19" fill="#c2c8d1">'+s+'</text>').join('')
 }
 text+='</g></svg>'
 await sharp(Buffer.from(text)).composite(imgs).png().toFile(path.join(out,name+'.png'))
 console.log('OK',name)
}
async function triplets(previous){
 const list=[1,4,9], width=368, height=460, gap=14, edge=32, group=width*3+gap*2
 const W=2*edge+group,H=114+(height+63)*3, layers=[]
 let svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'" height="'+H+'"><rect width="100%" height="100%" fill="#111416"/><g font-family="Helvetica Neue,Arial,sans-serif">'
 function label(x,y,txt,size,color,w=400){svg+='<text x="'+x+'" y="'+y+'" fill="'+color+'" font-size="'+size+'" font-weight="'+w+'">'+txt+'</text>'}
 label(edge,47,'Sony Ericsson  K320i',28,'#f4f5f7',600)
 label(edge+2*(width+gap),46,'Три сюжета в границах кадра K320i',19,'#b5bfc6')
 for(let k=0;k<3;k++)label(edge+k*(width+gap),94,['Оригинал','До правок','После правок'][k],18,['#d3dadf','#b5bfc6','#c2f179'][k],500)
 for(const [j,n] of list.entries()){
  const x=edge,y=110+(height+63)*j
  const files=[path.join(root,'Reference','Frames',id(n)+'.png'),get(n,previous),get(n)]
  for(const [k,f] of files.entries()){
   const image=sharp(f)
   if(k)image.extract({left:0,top:150,width:3600,height:4500})
   layers.push({input:await image.resize(width,height).png().toBuffer(),left:x+(width+gap)*k,top:y})
  }
  label(x,y+height+29,id(n),18,'#8d999f',500)
  label(x+34,y+height+29,names[n-1],19,'#f4f5f7',500)
 }
 await sharp(Buffer.from(svg+'</g></svg>')).composite(layers).png().toFile(path.join(out,'Scenes-Comparison.png'))
 console.log('OK Scenes-Comparison')
}
;(async()=>{
 const flags=process.argv.slice(2)
 if(!flags.length||flags.includes('detail'))await board('detail',names.map((_,i)=>i+1),504,274,3,'K320i    /    Детали в полном разрешении','В каждом фрагменте 504 × 274 пикселя из файла 3600 × 4800. Для просмотра 1∶1 откройте лист в полном размере.',1,'Details')
 if(flags.includes('devices'))for(let [fmt,W,H] of [['iPhone',2640,5736],['macOS',5120,2880]]){
  await board('detail',names.map((_,i)=>i+1),504,274,3,'K320i    /    '+fmt+' в полном разрешении','В каждом фрагменте 504 × 274 пикселя из файла '+W+' × '+H+'. Для просмотра 1∶1 откройте лист в полном размере.',1,'Details-'+fmt,null,fmt)
 }
 if(!flags.length||flags.includes('clay'))await board('clay',[15,1,2,3,4,5,9],261,348,2,'K320i    /    Семь сцен Blender','Материалы заменены только на время проверки. Все пары сняты через сохранённые камеры.',2,'Geometry')
 const i=flags.indexOf('--before')
 if(i>=0)await triplets(flags[i+1])
 if(i>=0)await board('before',[
  {id:1,label:'Загиб в дальнем шаре',xy:[58.3,33]},
  {id:1,label:'Дорожки у основания',xy:[94,134.3]},
  {id:4,label:'Кромка линзы',xy:[75,46.1]},
  {id:4,label:'Стык четырёх ячеек',xy:[119,69]},
  {id:9,label:'Выемка',xy:[64.42,66]},
  {id:9,label:'Отражение на кромке',xy:[87.5,101.4]}
 ],492,324,2,'K320i    /    Что изменилось','Слева предыдущая версия, справа новая. Один и тот же участок в масштабе 1∶1.',2,'Before-After',flags[i+1])
})().catch(e=>{console.error(e);process.exitCode=1})
