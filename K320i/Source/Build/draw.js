/* K320i vector artwork. All paths remain editable, including the master 3:4 designs. */
const {Resvg}=require('@resvg/resvg-js'),fs=require('fs'),path=require('path'),names=require('./names.json'),sharp=require('sharp');
const root=path.resolve(__dirname,'../..'),work=process.argv[2],draft=process.argv.includes('--draft');
const format=[['3x4',3600,4800],['iPhone',2640,5736],['macOS',5120,2880]];
let defs='',content='',sx,sy,W,H,mode,seed;
const fix=v=>+v.toFixed(3),rng=()=> (seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296;
const fill=x=>x==='none'||x.startsWith('url')?x:'#'+x;
const ref=n=>'url(#'+n+')';
function grad(name,points,dir='x1="0" x2="0" y1="0" y2="1"',type='linear'){
 const tag=type+'Gradient'
 defs+='<'+tag+' id="'+name+'" '+dir+'>'+points.map(([x,c,o=1])=>'<stop offset="'+x+'" stop-color="#'+c+'" stop-opacity="'+o+'"/>').join('')+'</'+tag+'>\n';
 return ref(name)
}
const radial=(n,p)=>grad(n,p,'cx=".5" cy=".5" r=".5"','radial');
const rect=(x,y,w,h,c,a=1)=>'<rect x="'+fix(x)+'" y="'+fix(y)+'" width="'+fix(w)+'" height="'+fix(h)+'" fill="'+fill(c)+'" opacity="'+a+'"/>\n';
const ellipse=(x,y,w,h,c,a=1)=>'<ellipse cx="'+fix(x)+'" cy="'+fix(y)+'" rx="'+fix(w)+'" ry="'+fix(h)+'" fill="'+fill(c)+'" opacity="'+fix(a)+'"/>\n';
const circle=(x,y,r,c,a=1)=>ellipse(x,y,r,r,c,a);
const d=(data,c,sty='')=>'<path fill="'+fill(c)+'" d="'+data+'" '+sty+'/>\n';
const line=(p,c,w,a=1,s='')=>d(p,'none','stroke="'+fill(c)+'" stroke-width="'+fix(w)+'" opacity="'+fix(a)+'" stroke-linecap="round" stroke-linejoin="round" '+s);
const group=(id,g,t='',s='')=>'<g '+(id?'id="'+id+'" ':'')+(t?'transform="'+t+'" ':'')+s+'>\n'+g+'</g>\n';
const pos=(x,y,z=1,phi=0)=>'translate('+fix(x)+' '+fix(y)+') rotate('+fix(phi)+') scale('+fix(z)+')';
const bg=c=>rect(sx-1,sy-1,W+2,H+2,c);
const box=(x,y,width)=>{W=width;H=W*format[mode][2]/format[mode][1];sx=x-W/2;sy=y-H/2};
const blur=(name,n)=>{defs+='<filter id="'+name+'" x="-65%" y="-65%" width="230%" height="230%" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="'+n+'"/></filter>\n';return 'filter="url(#'+name+')" '};
// Round closed botanical contours with tangent-continuous cubic joins.
// Trim by arc length so even very short lobes keep their silhouette.
function rounded(path,radius){
 const cmds=path.match(/[A-Z]|-?(?:\d*\.)?\d+/g), seg=[]
 const plus=(a,b)=>[a[0]+b[0],a[1]+b[1]], minus=(a,b)=>[a[0]-b[0],a[1]-b[1]]
 const mult=(p,v)=>p.map(x=>x*v),lerp=(a,b,t)=>plus(a,mult(minus(b,a),t)),norm=p=>Math.hypot(...p)
 let last,first,cmd,k=0
 function read(){return [+cmds[k++],+cmds[k++]]}
 function add(a,b,end){
  if(norm(minus(last,end))>.001)seg.push([last,a,b,end])
  last=end
 }
 while(k<cmds.length){
  if(/[A-Z]/.test(cmds[k]))cmd=cmds[k++]
  if(cmd==='M'){last=first=read();cmd='L'}
  else if(cmd==='L'||cmd==='Z'){let e=cmd==='Z'?first:read();add(lerp(last,e,1/3),lerp(last,e,2/3),e)}
  else if(cmd==='C')add(read(),read(),read())
  else if(cmd==='Q'){let a=read(),e=read();add(lerp(last,a,2/3),lerp(e,a,2/3),e)}
  else throw Error(path)
 }
 function split([a,b,c,d],t){
  let p=lerp(a,b,t),q=lerp(b,c,t),r=lerp(c,d,t),s=lerp(p,q,t),v=lerp(q,r,t),w=lerp(s,v,t)
  return [[a,p,s,w],[w,v,r,d]]
 }
 let trims=seg.map(g=>{
  const l=[0]
  let prev=g[0]
  for(let j=1;j<=80;j++){
   let pt=split(g,j/80)[0][3]
   l.push(l[j-1]+norm(minus(pt,prev)));prev=pt
  }
  const cut=Math.min(radius,l[80]*.245)
  function t(m){
   let n=l.findIndex(b=>b>=m)
   return (n-1+(m-l[n-1])/(l[n]-l[n-1]))/80
  }
  const end=t(l[80]-cut)
  return split(split(g,end)[0],t(cut)/end)[1]
 })
 const text=p=>p.map(fix).join(' ')
 const cubic=([,p,q,r])=>'C'+text(p)+' '+text(q)+' '+text(r)
 let str='M'+text(trims[0][0])
 for(let j=0;j<trims.length;j++){
  const a=trims[j],b=trims[(j+1)%trims.length],pt=seg[j][3]
  const tangent=(p,q)=>{let v=minus(p,q);return plus(p,mult(v,.651*norm(minus(pt,p))/Math.max(.001,norm(v))))}
  str+=cubic(a)+cubic([a[3],tangent(a[3],a[2]),tangent(b[0],b[1]),b[0]])
 }
 return str+'Z'
}

function leaves(){
 box(...[[64,80,128],[64,80,128],[64,80,284.44444444444]][mode])
 let a=bg('20536c');
 a+=line('M50 -70 Q114 40 146 113 M104 77 L113 85 Q130 99 146 113 C177 142 207 174 236 207 M108 121 C120 118 133 115 146 113 C172 109 207 106 245 111','83a4b4',.725);
 const body='M-134 -3 Q-62 12 -3 8 L22 15 L36 20 41 30 44 31 48 43 53 36 59 37 69 36 72 38 78 38 81 40 86 41 86 48 94 51 96 58 100 57 101 67 105 68 104 77 101 82 108 82 113 85 112 90 119 94 113 99 114 103 112 106 115 108 108 121 110 124 124 127 126 130 134 131 138 139 149 137 154 146 163 144 188 164 223 176 222 279 -116 290 Z'
 a+=d(body,'2067a7')
 a+=d('M-12 24 L0 28 5 25 13 26 17 23 20 24 22 21 27 22 31 19 35 21 36 17 10 10 -25 1Z M-100 53 L1 66 4 71 10 71 13 74 16 74 20 77 27 79 32 82 37 82 43 85 47 84 51 88 61 90 63 93 62 97 58 97 57 100 54 100 52 104 47 105 47 109 43 110 42 114 39 115 38 122 34 125 35 128 31 130 29 135 25 137 24 141 20 147 19 156 -39 166Z','3478b9')
 defs+='<clipPath id="BlueLeaf">'+d(body,'fff')+'</clipPath>'
 a+=group('Veins',line('M23 162 C6 124 4 65 -17 -72 M40 270 Q28 208 25 160 C24 138 62 107 101 82 M23 160 Q-47 112 -99 18 M21 159 Q-17 141 -106 146','97b2d3',.81)+line('M-105 46 Q50 48 104 77 M25 160 Q68 133 108 121 M68 259 Q105 175 134 131','4182ba',.4,.56),'','clip-path="url(#BlueLeaf)"')
 // Lay the continuous outline over the clipped vein ends.
 a+=line(body,'7892a7',.73)
 a+=d('M-68 -105 L20 -104 C44 -37 45 -19 52 -1 L53 8 56 12 53 15 48 16 46 19 40 18 38 21 28 20 24 15 21 15 17 12 2 12 2 8 -4 7 -9 2 -22 4 Z','fcfdff')
 a+=ellipse(25,160,8,7.6,'ffffff')
 content=a
}
async function spots(){
 box(...[[64,80,128],[64,80,128],[64,80,284.44444444444]][mode])
 const pixels=await sharp(path.join(root,'Reference','Frames','14.png')).removeAlpha().raw().toBuffer()
 let a='',b='';
 for(let j=-5;j<15;j++)for(let i=-8;i<16;i++){
  let x=i*17.455+11.54,y=[11.1,28.3,45.5,62.5,79.5,96.25,113.25,130,147.1][j]??(j*17+11.14)
  if(i<0)x-=3.82;if(i>6)x+=3.7;if(j<0)y-=2.41;if(j>8)y+=3.95;
  let l=(i>=0&&i<7&&j>=0&&j<9)?pixels[3*(Math.round(x)+128*Math.round(y))]:Math.round(66+128*rng())
  const v=Math.max(73,l).toString(16).padStart(2,'0')
  if(x>sx-8&&x<sx+W+8&&y>sy-8&&y<sy+H+8)a+=circle(x,y,7.96,v.repeat(3))
 }
 content=bg('494949')+group('Dots',a)
}
async function main(){
 const all={6:autumn,7:barcode,8:twister,10:flare,11:leaves,12:medallion,13:hibiscus,14:spots}
 for(let i of process.argv.slice(3).filter(v=>Number(v)>0).map(Number)){
  for(mode=0;mode<3;mode++){
   seed=211;defs='';content='';const [fmt,w,h]=format[mode]
   await all[i]()
   const n=String(i).padStart(2,'0')
   const doc='<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="'+w+'" height="'+h+'" viewBox="'+[sx,sy,W,H].join(' ')+'">\n<title>'+names[i-1]+' / '+fmt+'</title>\n<defs>\n'+defs+'</defs>\n'+content+'</svg>\n'
   const dir=path.join(root,'Source/SVG',fmt)
   fs.mkdirSync(dir,{recursive:true})
   fs.writeFileSync(path.join(dir,n+' '+names[i-1]+'.svg'),doc)
   const data=new Resvg(doc,{fitTo:{mode:'width',value:draft?Math.round(w/10):w}}).render()
   const dest=path.join(work,n+'-'+fmt+'.png')
   fs.writeFileSync(dest,data.asPng())
   console.log(dest)
  }
 }
}


const fit=()=>box(64,80,mode===2?160*16/9:128)
async function hibiscus(){
 fit()
 const ink='897e63'
 const paths=[
 'M-31 30C-4 86 23 97 86 240C135 349 163 344 194 393C136 286 187 240 -31 30Z',
 'M147 84C116 195 167 255 232 432C233 383 207 300 211 203C214 148 183 108 147 84Z',
 'M231 155C232 268 231 358 251 444C247 375 262 323 269 278Q283 205 231 155Z',
 'M-146 -38 C-24 18 -25 193 106 326C172 396 198 412 232 450C80 383 -64 283 -146 -38Z',
 'M-103 216 C-61 265 -42 257 6 298C34 322 44 358 86 378C14 346 -60 315 -103 216Z',
 'M-150 268 C-66 357 51 379 149 420C25 427 -83 365 -150 268Z',
 'M-179 371 C-100 429 123 407 221 457C116 435 -53 549 -179 371Z',
 'M-126 469 C-88 485 2 495 95 490C31 551 -63 558 -126 469Z',
 'M-86 520 C-20 556 -4 544 31 544C23 567 23 580 21 600 C-41 610 -89 568 -86 520Z',
 'M24 611 C53 497 142 452 220 474C143 490 76 522 24 611Z',
 'M-24 762 C2 685 3 599 131 524C188 491 241 475 259 481 C178 541 103 720 -24 762Z',
 'M83 761 C160 727 183 556 255 491C215 562 203 731 83 761Z',
 'M95 834 C282 756 180 633 265 499C271 653 344 869 95 834Z',
 'M290 633Q326 744 290 839 C361 960 387 790 290 633Z',
 'M277 526C345 545 317 693 586 742C570 831 366 849 277 526Z',
 'M309 529 C382 606 634 602 616 677 C585 794 403 661 309 529Z',
 'M305 518C467 589 603 552 651 464C581 647 399 583 305 518Z',
 'M282 503C365 484 655 467 774 308C687 459 600 556 282 503Z',
 'M317 482C473 411 507 286 670 301C564 403 352 485 317 482Z',
 'M283 473C416 417 413 312 531 320C462 383 330 464 283 473Z',
 'M249 456Q283 432 301 391Q300 421 274 474Z'
 ]
 const seeds=[[291,374,13.7],[313,343,12.9],[331,308.5,10.5],[353,277,12.4],[373,249,12.7],[403,231,10.8],[401,265,10.2],[385,291,10],[364,324,15.7],[345,360,14.5],[328,392,14.3]]
 content=bg('bfbab2')+group('Hibiscus',group('Petals',paths.map((t,i)=>d(rounded(t,i===8?12:4.4),ink)).join(''))+group('Anthers',seeds.map(([x,y,r])=>circle(x,y,r,ink)).join('')),'scale(.2)')
}

async function medallion(){
 fit()
 const m=[
 'M58 0 C58 54 123 32 138 103 C144 129 128 141 106 152 C131 105 76 41 42 79 C28 93 22 115 38 110 C62 103 56 145 28 135 C10 128 15 112 21 93 C32 56 15 23 58 0Z',
 'M141 141 C127 167 154 171 145 191 C137 209 111 201 115 178Q116 154 141 141Z',
 'M45 180C42 122 96 117 96 176C96 202 80 216 58 205 C29 181 15 225 21 226 C48 205 67 248 36 254 C1 259 -5 185 45 180Z',
 'M73 263 C36 246 4 276 24 303 C17 283 30 266 44 276 C60 288 25 309 31 333 C40 368 81 346 85 304 Q88 274 73 263Z',
 'M74 377 Q127 373 145 321 C159 369 127 394 74 377Z'
 ].map(x=>d(rounded(x,4.7),'fff')).join('')+circle(119.5,305,18,'fff')+ellipse(112.8,249.4,16.3,28.2,'fff')
 const pivotX=159.1,pivotY=396.6
 let a=''
 for(let ix=-2;ix<=3;ix++)for(let iy=-1;iy<=1;iy++){
   for(let sx of [1,-1]) for(let sy of [1,-1]){
    const dx=ix*pivotX*2+(sx===-1?2*pivotX:0),dy=iy*pivotY*2+(sy===-1?2*pivotY:0)
    a+=group('',m,'translate('+fix(dx)+' '+fix(dy)+') scale('+sx+' '+sy+')')
   }
 }
 const c=radial('Luminous centre'.replace(' ',''),[[0,'9ef9ff'],[.23,'8bfaff'],[.43,'6aecff'],[.61,'38cde7'],[.85,'1d92aa'],[1,'18788b']])
 defs+='<mask id="Carving" x="-420" y="-314" width="1500" height="1470" maskUnits="userSpaceOnUse">'+a+'</mask>'
 content=bg('005265')+group('Scrollwork',rect(-420,-314,1500,1470,'18788b')+ellipse(320,395,305,294,c),'scale(.2)','mask="url(#Carving)"')
}

const arches=[
[80,80.5,80.9,81.2,81.5,81.8,82.1,82.3,82.5,82.8,82.9,83.1,83.3,83.5,83.5,83.5,83.5],
[79,77.9,77.1,75.8,74.4,73.3,72.4,71.8,71.5,71.8,72.1,72.9,74,75.5,77.1,79,81.5],
[78,74.5,71.1,68.1,65.6,63.5,61.8,60.8,60.1,60.5,61.4,63.3,65.9,69,72.6,76,80],
[72.1,67.3,62.6,58.6,55.1,52.3,50.3,48.9,48.5,49.3,51.1,54.3,58.8,64.1,70,75.5,80],
[62.6,57,51.5,46.9,42.9,39.8,37.5,36.5,36.5,38,41.1,46.1,52.6,60,68,74.5,80],
[49.8,43.5,37.8,32.9,28.9,25.8,23.9,23.4,24.3,26.8,31.5,38.5,47.5,57,67,74,80],
[32.9,26.9,21.3,16.5,12.9,10.4,9,9.4,11.4,15.5,22.3,32.1,44,55.5,66,73.6,80],
[12.3,6.6,1.8,-2.5,-5.3,-6.9,-7,-5.2,-1.6,4.1,13.1,25.6,41,54,65.5,73,80],
[-10,-15,-19,-22,-24,-25,-25,-22,-15,-5.5,6,22,39,54,65,73,80]
]
const troughs=[null,
[81,83,84.4,86,87.9,89.3,90.9,92.1,93.3,93.8,94,93.9,93.5,92.9,91.8,90.4,88.7],
[81,84,87.2,90.3,93.5,96.4,98.9,101.6,103.5,104.8,105.4,105.4,104.8,103.5,101.6,99.4,96.8],
[81,85,89.7,94,98.2,102.7,106,110.3,113.6,115.8,117,117.3,116.8,115.4,113.1,110.4,107.3],
[81,86,91,96.5,102,107.5,113.1,118.6,123.4,126.8,128.9,129.8,129.6,128.4,126.4,123.5,120],
[81,87,94,101,107,113.5,120,126.4,133,137.6,140.9,142.6,143.1,142.6,141.1,138.5,135],
[81,89,96,104,111,118.5,126,133.6,142.3,148.6,153.1,156.1,157.6,157.9,157.1,155.4,152.7],
[81,90,98,106,115,123,131,140,151.3,159.3,166.1,170.5,173,174,174,173,171]]
// Each pair of edges is a uniform cubic B-spline converted to editable
// cubic Bezier segments. One continuous curvature through all the guide points.
function filament(n){
 const depth=Math.abs(n),table=n<=0?arches:troughs,ref=Math.min(depth,table.length-1)
 const q=table[ref],side=n>0?-1:1
 const x=a=>n>0?128-a:a
 const end=n===0?136:n<0?135-depth*5.25:125-depth*5.7
 const start=n===0?15:-Math.min(64,(depth-1)*7.85+2.35)
 function centre(u){
  // Outside the K320i frame, continue the tangent gradually, without a hinge.
  const extend=t=>t/Math.sqrt(1+.013*t*t)
  const j=Math.max(0,Math.min(16,u))
  const slope=j===0?(q[2]-q[0])*.5:(q[16]-q[14])*.5
  let y=q[j]+(u-j?extend(u-j)*slope:0)
  // At the vanishing points keep the tails in their original order,
  // even beyond the ends of the visible opacity gradient.
  if(n===-1&&u>15)y=79+2.25*(1-Math.exp(-(u-15)*.92))
  if(n<=-2&&u<2){
   const gap=79.55-.837*depth-q[2]
   y=q[2]+gap*(1-Math.exp(-(2-u)*(q[0]-q[2])*.68/gap))
  }
  if(n<=-2&&u>14){
   const target=81.2-.86*depth
   y=q[14]+(target-q[14])*(1-Math.exp(-(u-14)*.667))
  }
  if(depth>ref)y-=side*(depth-ref)*(n<0?23/(1+Math.exp((8*u-74)/9.9)):21.5/(1+Math.exp((72-8*u)/13)))
  return y
 }
 function axis(u){
   return (-.95*centre(u-2)+2.2*centre(u-1)+11.5*centre(u)+2.2*centre(u+1)-.95*centre(u+2))/14
 }
 const soft=t=>t<=0?0:t>=1?1:t*t*(3-2*t)
 function knot(u,sign){
   const a=x(8*u),slope=(axis(u+1)-axis(u-1))/16
   const envelope=soft((a-start)/(34+Math.min(12,depth*2)))*soft((end-a)/39)
   const width=depth===0?1.62*(1-.29*((a-75)/59)**2):
    (.66+.27*(depth-1))*(1-a/170)+(.07+1.32*Math.exp(-(((a-57)/46)**2)))+.23
   const z=Math.max(0,width)*envelope*Math.sqrt(1+slope*slope)*(depth===0?.96:.77-.0108*depth)
   return [8*u,axis(u)+sign*.5*z]
 }
 // Convert the two edges with the same parameter values for every screen.
 const combine=(a,b,c)=>a.map((v,i)=>(v+4*b[i]+c[i])/6)
 const pair=(a,b)=>a.map((v,i)=>(2*v+b[i])/3)
 const at=a=>a.map(fix).join(' ')
 let path=''
 const left=Math.floor(Math.min(x(start),x(end))/8)-1,right=Math.ceil(Math.max(x(start),x(end))/8)+1
 for(let side of [1,-1]){
  let lo=side>0?left:right,hi=side>0?right:left
  if(side===1)path='M'+at(combine(knot(lo-1,side),knot(lo,side),knot(lo+1,side)))
  for(let m=lo;m!==hi;m+=side){
   const a=knot(m,side),b=knot(m+side,side),c=knot(m+2*side,side)
   path+='C'+at(pair(a,b))+' '+at(pair(b,a))+' '+at(combine(a,b,c))
  }
 }
 return {path:path+'Z',start:x(start),end:x(end)}
}
async function twister(){
 fit()
 let color=grad('Blue',[[0,"010508"],[0.0208,"010508"],[0.0417,"010508"],[0.0625,"010508"],[0.0833,"010508"],[0.1042,"02090d"],[0.125,"06131c"],[0.1458,"071b28"],[0.1667,"0d2c42"],[0.1875,"103955"],[0.2083,"144568"],[0.2292,"17527a"],[0.25,"1a5a88"],[0.2708,"216da4"],[0.2917,"2379b6"],[0.3125,"298cd1"],[0.3333,"2d9ae5"],[0.3542,"30a3f3"],[0.375,"43adf7"],[0.3958,"4bb0f7"],[0.4167,"59b7f7"],[0.4375,"65bcf9"],[0.4583,"6bbff9"],[0.4792,"73c2f9"],[0.5,"73c2f9"],[0.5208,"7ac5f9"],[0.5417,"81c8f9"],[0.5625,"9ad3fb"],[0.5833,"9ad3fb"],[0.6042,"90cefa"],[0.625,"72c2f6"],[0.6458,"55b5f7"],[0.6667,"43adf7"],[0.6875,"30a3f3"],[0.7083,"2b93db"],[0.7292,"2685c7"],[0.75,"2379b6"],[0.7708,"1e699e"],[0.7917,"1a5a88"],[0.8125,"17527a"],[0.8333,"123f5e"],[0.8542,"0e334c"],[0.875,"0a2437"],[0.8958,"071b28"],[0.9167,"06131c"],[0.9375,"02090d"],[0.9583,"010508"],[0.9792,"000001"],[1,"000001"]],'gradientUnits="userSpaceOnUse" x1="-9.17" y1="138.536" x2="137.17" y2="21.464"')
 content=bg(color)
 const silver=grad('Silver',[[0,'131927',0],[.12,'24303c',.09],[.18,'65798c',.28],[.258,'acc7dc',.62],[.348,'f5faff',.96],[.437,'ffffff'],[.605,'fffefe'],[.703,'f4fcff',.92],[.796,'afcada',.63],[.87,'627d8d',.26],[.95,'1f303a',.04],[1,'101726',0]],'gradientUnits="userSpaceOnUse" x1="-9.17" y1="138.536" x2="137.17" y2="21.464"')
 const diffuse=(id,n)=>{
  defs+='<filter id="'+id+'" filterUnits="userSpaceOnUse" x="'+(sx-6)+'" y="'+(sy-6)+'" width="'+(W+12)+'" height="'+(H+12)+'" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="'+n+'"/></filter>'
  return 'filter="url(#'+id+')" '
 }
 const bloom=diffuse('BlueBloom',1.36),edge=diffuse('Pearl',.54)
 let a=''
 for(let n=-12;n<=12;n++){
  const {path,start:st,end:en}=filament(n)
  const shade=grad('Thread'+(n+12),[[0,'334957',0],[.106,'bccad5',.67],[.235,'ffffff'],[.585,'ffffff'],[.734,'e8f4fb',.94],[.917,'839bab',.53],[1,'233949',0]],'gradientUnits="userSpaceOnUse" x1="'+st+'" y1="0" x2="'+en+'" y2="0"')
  a+=d(path,shade)
 }
 defs+='<mask id="EndLight" maskUnits="userSpaceOnUse" x="-120" y="-120" width="400" height="420">'+rect(-120,-120,400,420,silver)+'</mask>'
 defs+=group('Filaments',a,'','mask="url(#EndLight)"')
 const copy='<use xlink:href="#Filaments"/>'
 content+=group('Halation',copy,'',bloom+'opacity=".56"')+group('Diffusion',copy,'',edge+'opacity=".49"')+group('Ribbons',copy)
}
async function flare(){
 fit()
 let result=''
 function l(n,x,y,rx,ry,phi,points,opacity=1){
  result+=group('',ellipse(0,0,rx,ry,radial(n,points),opacity),pos(x,y,1,phi))
 }
 const block=[[0,'ffe940'],[.15,'fde30a'],[.42,'d87409',.64],[.67,'d24a00',.2],[1,'5c2000',0]]
 l('Orb',45,89,22.4,22.9,-13,[[0,'fffaae'],[.26,'e2b961'],[.46,'9c7809'],[.65,'6b3802',.9],[.86,'581400',.31],[1,'300701',0]])
 l('Amber',46.7,95,16,15,-42,block,.95)
 l('Lens',43,85,16.2,10.9,-30,[[0,'b88e80'],[.39,'a08584'],[.65,'9c9b43',.53],[1,'c2bf08',0]])
 l('Corona',49.3,91.6,13.1,14.7,-40,[[0,'ffffff'],[.26,'fff791'],[.52,'feee55',.75],[.79,'ec9c38',.31],[1,'ed6900',0]])
 l('Hotspot',49.4,92.7,8.9,5.1,-41,[[0,'ffffff'],[.48,'ffffff'],[.67,'fffef2',.73],[.89,'fefd9e',.33],[1,'efff9f',0]])
 l('TopGlow',71.1,58.8,10.1,11.66,-23,block)
 l('TopHalo',70.6,58.7,6.5,7.3,-22,[[0,'fbfdff'],[.32,'ccdfff'],[.45,'d5fab4'],[.61,'ccdd09',.68],[1,'fc8100',0]])
 l('TopStar',70.6,58.6,3.14,3.2,8,[[0,'fff'],[.37,'fff'],[1,'ffffde',0]])
 l('Reflex',91,69,11.4,12.5,-29,[[0,'7f814c'],[.23,'828055'],[.37,'656309'],[.69,'8a3a01',.39],[1,'862504',0]])
 l('Gold',83.2,77.5,9,13,-13,block,.77)
 l('Spot',83.1,77.7,3.95,6.5,-18,[[0,'fffd89'],[.32,'fbf22b'],[.55,'e8cf11',.9],[1,'db6303',0]])
 l('Lower',79.8,102.2,9,9.9,11,[[0,'8b6470'],[.17,'8c8841'],[.32,'6a5e00'],[.6,'6c3300',.48],[1,'491800',0]])
 content=bg('040404')+group('Flare',result)
}

function barcode(){
 fit()
 const ver=(n,cols)=>grad(n,cols,'gradientUnits="userSpaceOnUse" x1="0" y1="-4" x2="0" y2="350"')
 const mint=ver('Mint',[[0,'d6fff9'],[.4,'ecfffb'],[.92,'ffffff']])
 const blush=ver('Daylight',[[0,'95beca'],[.4,'c8bdd1'],[1,'ffffff']])
 const chart=ver('Cool',[[0,'5df390'],[1,'ebedac']])
 const base=ver('Paper',[[0,'dcfffb'],[.4,'effefa'],[.94,'ffffff']])
 let a=rect(-420,-340,1500,1480,base)
 const margin=ver('OutsideMint',[[0,'b7ffe2',.99],[.48,'bcf9df',.6],[.82,'dbf9d5',.16],[1,'dbf9d5',0]])
 for(const [x,w,c,o] of [[-16,18,margin,.34],[11,21,blush,.55],[36,33,mint,.73],[81,43,chart,.36],[131,42,blush,.6],[183,11,'60a4b9',.62],[199,15,chart,.4],[236,12,chart,.22],[255,15,chart,.29],[299,26,blush,.6],[331,28,chart,.25],[430,20,chart,.25],[455,19,'7488af',.62],[523,31,chart,.27],[626,5,'8298b8',.53]])a+=rect(x,-343,w,696,c,o)
 a+=d('M1 0 C6 0 9 332 70 279 S20 130 56 109 S191 262 223 210 Q105 394 89 376 L0 424Z','fff', 'opacity=".4"')
 a+=d('M155 0V86 Q206 21 264 50 C206 80 176 185 363 154 C266 139 233 55 405 95 Q467 103 500 61 Q504 243 424 235 T235 218 T155 0Z','89f6cf','opacity=".25"')
 a+=d('M499 0V151Q544 92 658 93 C806 95 760 302 658 338 Q549 379 463 466L422 350Q578 167 555 175Z','b1fff0','opacity=".27"')
 a+=line('M431 -338V-49 C431 17 362 54 376 229 C380 279 417 285 420 315','67998c',32,.58)
 a+=line('M497 -340V-6 C497 108 558 124 560 200 L569 508','aa67c9',14,.43)
 a+=line('M564 -340V-25 C564 101 487 108 484 240 L473 497','ad6092',23,.49)
 a+=line('M460 420 C619 203 470 93 385 168 C300 240 398 361 440 249','bfdc00',22,.56)
 a+=line('M415 349 C406 182 556 261 498 320 C477 339 451 327 462 306','78742b',22,.77)
 a+=line('M415 349 C406 182 556 261 498 320 C477 339 451 327 462 306','a5bc19',13,.74)
 a+=d('M636 348Q814 249 1100 317V1115H-450V365C-238 366 482 434 636 348Z','ffffff','opacity=".67"')
 let g=''
 const stem=(p,c,w)=>line(p,c,w,1)
 const form=(p,c)=>d(rounded(p,3.9),c)
 const lilac='a793fc',rose='69002a',brown='803d02',green='518003',cream='f2eeeb',navy='284774',lemon='e7f912',lime='a5c704',olive='487300'
 function add(c,p,w,q){g+=stem(p,c,w);if(q)g+=form(q,c)}
 // Rear stalks and foliage
 add('d4bbab','M109 327 C102 357 104 488 105 522V1150',14,'M13 380 C38 356 31 319 64 307 C89 296 111 316 145 319 Q130 348 85 376 Q65 383 51 374 Q25 387 13 380Z')
 add('cd8426','M258 1135 V380 Q259 328 194 314',21,'M118 334Q131 277 246 329 C206 349 258 367 300 382 Q277 414 230 394 L229 363 Q182 415 178 363Z')
 add(rose,'M140 1120 V621 C140 525 191 441 141 369',16,'M73 387 C100 364 91 304 150 305 Q178 302 237 343 Q230 383 185 401 L162 379 Q138 426 117 384 L108 407 Q91 409 73 387Z')
 add('3f718e','M302 1122 V506 C302 448 278 426 281 315',12,'M241 309 C244 278 289 302 304 355 L329 370 Q300 381 277 345 L280 366Z')
 add('8c80f7','M120 1117 V543 C120 423 94 359 184 384',10,'M130 391 Q155 353 175 355 C217 373 199 453 179 455 L161 424 C151 440 123 413 130 391Z')
 add(rose,'M435 1125 V501 C435 448 417 423 418 400',19,'M369 375 C381 341 433 336 452 359 Q473 373 475 431 C462 434 461 425 454 411 L451 431 L397 434 L378 400Z')
 add(olive,'M352 1128 V503 C352 436 345 330 359 322',15,'M372 284 C387 268 431 303 412 320 L395 328 C451 342 408 407 365 373 L351 376 L350 352 C335 398 288 355 311 323 Q323 312 340 319 C309 276 352 254 369 298Z')
 add('8d94fe','M448 1110 V609 C448 485 476 342 524 318',10,'M517 329 C506 279 572 291 602 312 C615 327 593 332 568 322 C592 367 557 368 517 329Z')
 // Front stems
 for(const [x,w,c,y,dx] of [[160,10,'59691a',428,26],[177,15,'7155dc',416,17],[195,8,'ffdc5b',395,9],[211,16,'717f0b',401,-14],[224,12,'682601',370,-9],[241,10,'833b00',436,16],[255,11,'264974',449,19],[268,13,'713600',428,30],[281,10,'ffffff',433,18],[295,11,'25507a',454,6],[312,13,'406290',460,8],[328,13,'fff',407,27],[372,9,'27430a',475,14],[383,12,'8467cd',451,11],[396,10,'e5f298',469,12],[410,11,'daed99',460,-9],[452,8,'645ab3',548,-3],[475,14,'d8afbf',380,9],[492,14,'9bba4d',389,-9],[546,11,'5e6703',419,-30]]){
  g+=stem('M'+x+' 1125V622 Q'+x+' 515 '+(x+dx)+' '+y,c,w)
 }
 add(brown,'M243 1119 V489 C243 416 259 367 267 275',15,'M194 264 C221 258 245 218 282 221 C340 219 319 271 358 315 Q324 325 300 301 L301 315 Q275 296 258 295 Q240 297 231 280 C211 291 190 273 194 264Z')
 add('dbb48d','M187 365 C183 299 177 285 169 231',16,'M69 267 C103 246 91 182 134 166 C199 145 203 195 250 201 Q269 206 236 231 Q226 241 211 223 Q210 252 180 246 Q179 230 166 245 C145 250 144 277 121 270 L121 256 Q117 276 101 273 C80 274 80 282 69 267Z')
 const clover='M-5 -2 C-37 -4 -30 -26 -14 -25 C-12 -38 9 -34 6 -20 Q27 -23 19 -8 C44 -7 31 26 9 16 C3 39 -18 26 -15 15 C-38 18 -32 0 -5 -2Z'
 for(const [x,y,s,theta,c] of [[193,401,1.81,11,'89a400'],[119,457,1.19,-10,lilac],[74,512,1.14,-34,lilac],[147,442,1.25,12,green],[122,463,1.05,-3,green],[96,494,.93,-12,green],[496,502,1.02,-36,lilac],[537,490,1.01,5,lilac],[562,540,1.13,19,lilac]]){
  if(x===74)g+=stem('M66 1126V506',lilac,9)
  if(x===96)g+=stem('M94 1130V479',green,13)
  g+=group('',d(rounded(clover,2.34),c),pos(x,y,s,theta))
 }
 add(navy,'M295 1120 V501 C295 476 308 449 315 430',9,'M226 471 Q271 447 257 430 Q272 400 307 413 Q314 421 324 414 Q377 410 393 468 L337 448 L319 477 Q284 463 281 484Z')
 add(cream,'M326 1112 V577 Q326 459 348 407',9,'M266 410 Q297 388 318 391 C336 357 374 384 383 403 Q390 424 417 433 C366 439 363 417 347 418 Q330 429 307 410 Q287 418 266 410Z')
 add('fffbf6','M278 1116 V557 Q280 481 293 445',12,'M249 451 Q283 414 305 430 C332 420 326 462 353 472 Q317 471 306 457 Q289 471 275 452Z')
 add(olive,'M352 1120V583 Q352 508 372 491',11,'')
 add(lemon,'M361 1120V583 Q362 502 420 454',14,'M341 490 C348 466 375 464 386 456 C408 428 447 433 436 465 L411 473 C381 526 348 531 368 490Z')
 add(lemon,'M395 1120 V644 C395 571 475 445 426 452',9,'')
 add(lime,'M367 1120V583 Q366 505 420 454',8,'M385 455 Q414 429 441 442 Q442 462 412 472 L401 468 Q376 525 357 514 Q373 501 387 466Z')

 add(lemon,'M443 1120 V695 C443 630 524 492 441 546',9,'M409 538 Q425 501 465 526 C457 548 423 577 419 548Z')
 add('9588e9','M504 1125 V628 C505 562 473 450 497 388 M566 1125 V618 C566 557 491 427 516 396',13,'')
 add(lemon,'M558 1124V623 C558 519 469 407 538 405',12,'M519 402 Q560 383 608 409 C633 428 605 443 578 430 C613 460 571 488 539 440Z')
 add(lime,'M533 1124 V596 C533 509 429 382 511 378',15,'M506 383 C512 362 556 358 589 381 Q604 407 557 397 Q577 437 543 430 C526 423 506 396 506 383Z')
 const shadow=blur('OffsetSoft',3.65)
 const silhouette=g.replace(/(fill|stroke)="[^"]+"/g,s=>s.includes('none')?s:s.split('=')[0]+'="#2c1e2b"')
 content=group('Poster',a+group('Ink shadow',group('',silhouette,'translate(7.5 6.3)'),'',shadow+'opacity=".44"')+group('Flowers',g),'scale(.2)')
}

async function autumn(){
 fit()
 const pathLeaf='M110 22 Q127 3 142 -24 Q158 -60 164 -121 Q184 -105 211 -97 L238 -76 L276 -60 Q307 -35 344 -12 Q360 8 387 21 L404 34 L415 38 L427 49 Q441 58 452 67 L475 79 L500 96 Q465 88 435 99 L416 105 Q404 113 375 116 L346 120 Q320 137 327 157 Q328 177 354 190 L400 204 L427 210 L456 214 L474 218 Q494 213 500 218 L487 235 L479 240 L476 254 Q467 263 458 267 L414 282 L396 295 Q389 310 399 327 Q422 349 459 378 L441 386 L435 395 Q432 406 438 415 L442 456 L412 443 Q397 437 388 446 Q352 426 321 402 Q311 394 295 406 L270 419 L236 453 Q213 431 199 422 L187 397 L176 353 Q171 326 158 333 L112 353 Q89 356 75 372 L64 383 L59 397 L53 406 Q29 396 23 375 Q10 340 -4 336 L-35 330 L-48 321 Q-67 322 -90 345 L-85 320 L-108 309 L-57 269 L-21 244 Q36 206 17 170 Q3 154 -25 150 Q-70 146 -77 138 L-125 149 Q-107 119 -104 83 Q-40 68 -9 66 Q48 42 60 30Z'
 const stop=(n,colors,x1,y1,x2,y2)=>grad(n,colors,'gradientUnits="userSpaceOnUse" x1="'+x1+'" x2="'+x2+'" y1="'+y1+'" y2="'+y2+'"')
 const field=stop('Sunlit',[[0,'ffe789'],[.22,'fcefad'],[.49,'ffb357'],[.7,'dc5724'],[1,'ab361f']],326,-318,300,885)
 let a=rect(-430,-340,1510,1500,field)
 function glow(name,col){
  return radial(name,[[0,col],[.27,col,.995],[.54,col,.68],[.78,col,.18],[1,col,0]])
 }
 const colors={ivory:'fffece',rose:'f4864c',oxide:'a12219',lemon:'ffeb81',yellow:'ffc154',ruby:'9a1014',brick:'cf3a21',scarlet:'f65825',warm:'fff4b8',wine:'790c15'}
 const circles=Object.fromEntries(Object.entries(colors).map(([k,v])=>[k,glow('G'+k,v)]))
 function light(x,y,w,h,ang,c,opacity=1){
  a+=group('',ellipse(0,0,w,h,circles[c],opacity),pos(x,y,1,ang))
 }
 for(const row of [
 [-168,-127,226,226,20,'lemon'],[305,-260,111,156,61,'rose'],[544,-189,92,172,14,'warm'],[118,-124,136,102,0,'yellow'],[608,-51,116,96,17,'scarlet'],[756,81,175,275,6,'ivory'],
 [-46,11,126,149,0,'ivory'],[55,-27,94,136,46,'yellow'],[421,68,120,228,-56,'rose'],[348,141,143,196,36,'oxide'],[521,157,177,275,30,'ivory'],[584,125,70,175,-14,'ivory'],[605,275,128,80,-42,'ivory'],
 [477,349,192,139,-18,'rose'],[344,299,162,137,25,'brick'],[224,345,202,103,-47,'oxide'],[288,427,183,85,-35,'wine',.88],
 [80,410,129,88,4,'ivory'],[10,408,57,157,2,'ivory'],[0,504,143,75,17,'warm'],[137,505,136,99,43,'scarlet',.84],[223,603,239,233,6,'brick'],[59,676,126,238,45,'rose'],[31,664,88,154,18,'warm'],
 [308,526,103,72,9,'rose'],[269,550,127,85,17,'warm'],[232,570,63,124,-64,'warm'],[341,544,80,68,22,'scarlet',.72],
 [371,444,72,42,-30,'yellow',.82],[361,626,180,249,30,'oxide'],[452,612,84,216,-36,'oxide'],[416,492,93,139,12,'oxide'],[446,537,145,74,14,'oxide'],
 [561,548,175,93,-62,'warm'],[610,520,106,97,14,'ivory'],[625,595,196,74,-32,'lemon'],[510,752,181,80,22,'warm'],[510,770,82,162,0,'yellow'],[418,767,128,85,-28,'yellow'],
 [210,780,192,249,-72,'oxide'],[559,760,94,66,11,'yellow'],[618,699,79,186,25,'brick'],[643,745,75,104,50,'oxide'],
 [-192,380,178,232,10,'rose'],[-242,516,119,181,54,'warm'],[-257,658,238,176,-24,'oxide'],[-110,755,99,159,33,'warm'],[-41,898,142,116,9,'rose'],
 [37,922,118,194,36,'yellow'],[184,863,101,132,-18,'brick'],[386,970,201,112,-46,'oxide'],[152,1032,151,105,33,'warm'],[545,991,172,132,-21,'yellow'],
 [749,671,118,205,35,'oxide'],[785,279,167,138,57,'rose'],[788,422,84,153,-42,'warm'],[845,617,86,165,33,'rose'],[905,155,180,114,49,'yellow'],[982,441,145,194,-21,'yellow'],[859,379,92,122,4,'brick']
 ,[276,557,113,68,12,'warm',.88],[228,540,52,72,61,'lemon',.45],[198,694,100,144,25,'rose',.41],[379,435,95,39,-28,'yellow',.73],[419,506,62,64,30,'brick',.42],[452,302,70,112,21,'warm',.41],[542,172,154,206,21,'ivory',.78],[72,449,89,80,24,'warm',.55],[633,767,43,120,22,'scarlet',.54],[493,763,61,97,47,'warm',.81],[112,620,62,99,-47,'rose',.51],[201,473,122,40,13,'rose',.35],[204,919,137,104,17,'scarlet',.62]
 ])light(...row)
 // Separate pools of light behind the leaf at the lower left and outer edges.
 for (const v of [
 [85,476,153,93,26,'warm',.88],[30,555,117,67,-30,'lemon',.95],[-2,496,116,112,0,'ivory',.8],
 [41,531,56,81,-28,'yellow',.51],[132,437,68,96,58,'rose',.79],[67,394,61,52,22,'ivory',.79],
 [241,544,113,90,24,'yellow',.58],[226,541,81,64,-10,'warm',.82],[278,513,76,41,40,'rose',.69],
 [256,579,87,62,5,'warm',.69],[327,541,76,58,-12,'yellow',.81],[299,553,77,61,2,'warm',.79],
 [176,640,114,73,-50,'rose',.66],[210,719,137,166,-52,'brick',.56],[342,644,79,190,-18,'brick',.72],
 [457,461,99,181,-37,'brick',.66],[429,511,135,62,25,'rose',.36],[480,563,148,63,26,'oxide',.66],
 [557,471,86,80,0,'warm',.82],[564,585,93,68,-5,'lemon',.71],[603,622,57,110,37,'lemon',.84],
 [598,478,114,75,-46,'ivory',.87],[512,697,69,121,-39,'brick',.8],[434,753,75,102,-21,'brick',.54],
 [488,796,112,99,-2,'warm',.88],[530,723,44,72,27,'yellow',.76],[48,694,97,108,12,'rose',.96],
 [365,463,77,58,-51,'yellow',.82],[595,309,123,39,-16,'yellow',.72],[368,137,80,117,33,'oxide',.77],
 [289,763,148,194,-19,'oxide',.71],[59,611,130,91,-60,'scarlet',.64],[52,627,62,87,37,'rose',.72],
 [102,542,56,69,-43,'yellow',.71],[145,532,49,135,21,'scarlet',.5],[58,438,53,69,-10,'warm',.97],
 [671,785,116,86,-50,'oxide',.92],[586,711,67,124,19,'brick',.83],[484,648,124,51,31,'oxide',.69]
 ])light(...v)
 const sun=stop('Blaze',[[0,'9d1b05'],[.21,'dc4805'],[.42,'ed6100'],[.76,'cc3600'],[1,'6f1004']],100,-88,206,449)
 defs+='<clipPath id="Lamina">'+d(pathLeaf,'fff')+'</clipPath>'
 let leaf=d(pathLeaf,sun)
 let glows=''
 for(const [k,c] of Object.entries({saffron:'ff9706',sun:'ffae12',red:'d01400',brown:'700000',oxide:'aa1202',chestnut:'600905',mango:'f77806',peach:'ff9111'}))circles[k]=glow('L'+k,c)
 for(const [x,y,w,h,t,n,o] of [[222,158,158,296,-36,'saffron',.8],[342,140,94,255,-37,'oxide',.74],[344,209,147,36,15,'mango',.89],[423,226,130,68,-4,'mango',.85],[238,375,57,138,4,'mango',.86],[356,369,36,121,-47,'sun',.78],[282,395,59,140,42,'brown',.57],[178,356,41,82,-21,'brown',.68],[40,380,88,96,20,'brown',.7],[77,283,127,125,35,'red',.68],[303,371,38,89,11,'oxide',.51],[450,329,68,110,-53,'chestnut',.84],[353,416,69,26,37,'saffron',.88],[315,81,65,78,41,'red',.56],[32,94,53,156,29,'red',.65],[215,22,164,53,11,'red',.54],[107,99,62,189,23,'mango',.93]]){
  glows+=group('',ellipse(0,0,w,h,circles[n],o),pos(x,y,1,t))
 }
 for(const [x,y,w,h,t,n,o] of [
 [263,337,84,147,-27,'mango',.63],[324,302,88,100,-39,'red',.63],[166,323,92,126,-28,'oxide',.73],
 [306,341,55,107,55,'oxide',.43],[423,268,79,99,14,'oxide',.72],[115,236,59,152,18,'oxide',.7],
 [252,114,99,185,22,'red',.58],[357,240,97,61,-5,'saffron',.58],[179,121,139,193,18,'mango',.57],
 [216,276,108,156,-8,'mango',.65],[280,232,122,63,33,'saffron',.58],[45,294,51,119,33,'brown',.38],
 [396,412,48,72,48,'mango',.64],[275,423,49,104,40,'brown',.67],[150,86,117,58,36,'saffron',.56],
 [24,109,77,115,24,'mango',.46],[194,395,63,84,39,'oxide',.66],[337,365,88,44,43,'saffron',.8]
 ])glows+=group('',ellipse(0,0,w,h,circles[n],o),pos(x,y,1,t))
 // Every branch starts on the exact cubic of its parent. Never extend a
 // minor vein through an earlier vein or across the leaf margin.
 let major='',minor='',dots=''
 const pt=p=>p.map(fix).join(' '),tree=[],segments=[]
 const at=([p,a,b,q],t)=>p.map((v,i)=>v*(1-t)**3+3*a[i]*t*(1-t)**2+3*b[i]*t*t*(1-t)+q[i]*t**3)
 const pathC=p=>'M'+pt(p[0])+'C'+p.slice(1).map(pt).join(' ')
 const diff=(p,q)=>p.map((v,i)=>v-q[i])
 const cross=(a,b)=>a[0]*b[1]-a[1]*b[0]
 const inc=(p,angle,r)=>[p[0]+r*Math.cos(angle),p[1]+r*Math.sin(angle)]
 const record=(p,n)=>{for(let i=0;i<n;i++)segments.push([at(p,i/n),at(p,(i+1)/n)])}
 const taper=(p,width,color,opacity)=>{
  let hi=[],lo=[]
  for(let i=0;i<=36;i++){
   const t=i/36,q=at(p,t),v=diff(at(p,t+.001),at(p,t-.001))
   const n=Math.atan2(v[1],v[0])+Math.PI/2,r=.5*width*(1.02-.78*t**1.46)
   hi.push(inc(q,n,r));lo.push(inc(q,n,-r))
  }
  const edge=points=>{
   let str=''
   for(let i=0;i<points.length-1;i++){
    const a=points[i],b=points[i+1],c=points[Math.max(i-1,0)],e=points[Math.min(points.length-1,i+2)]
    str+='C'+pt(a.map((x,j)=>x+(b[j]-c[j])/6))+' '+pt(b.map((x,j)=>x-(e[j]-a[j])/6))+' '+pt(b)
   }
   return str
  }
  const a=hi[0],b=lo[36]
  return d('M'+pt(a)+edge(hi)+'Q'+pt(at(p,1.002))+' '+pt(b)+edge(lo.reverse())+'Q'+pt(at(p,-.003))+' '+pt(a)+'Z',color,'opacity="'+opacity+'"')
 }
 const primary=(parent,t,x1,y1,x2,y2,x,y,w)=>{
  const start=parent<0?[108,22]:at(tree[parent].p,t)
  const p=[start,[x1,y1],[x2,y2],[x,y]],c=pathC(p)
  tree.push({p,w})
  record(p,120)
  major+=taper(p,w*2.69,'8b1e04',.075)+taper(p,w*1.92,'ffc531',.18)+taper(p,w*.71,'ffde68',.33)
 }
 primary(-1,0,176,149,272,285,441,455,4.2)
 primary(-1,0,225,26,371,35,499,96,2.8)
 primary(-1,0,61,105,48,250,53,404,3.2)
 primary(-1,0,153,124,143,228,160,332,2.1)
 primary(0,.493,306,260,367,218,498,218,3.1)
 primary(0,.493,244,314,254,383,236,451,3.0)
 primary(0,.734,366,336,409,359,457,378,2.65)
 primary(0,.734,316,386,359,417,388,445,2.2)
 primary(-1,0,49,46,-41,128,-123,148,2.35)
 primary(2,.106,40,128,26,221,-89,344,2.4)
 primary(-1,0,140,-15,161,-79,164,-121,1.8)
 primary(1,.224,244,61,302,104,346,119,1.55)
 primary(2,.34,82,182,117,222,139,266,1.35)
 const avoid=(p,n)=>{
  let prev=p[0]
  for(let i=1;i<=n;i++){
   const end=at(p,i/n),d=diff(end,prev)
   for(const [a,b] of segments){
    if(Math.min(a[0],b[0])>Math.max(prev[0],end[0])||Math.max(a[0],b[0])<Math.min(prev[0],end[0])||Math.min(a[1],b[1])>Math.max(prev[1],end[1])||Math.max(a[1],b[1])<Math.min(prev[1],end[1]))continue
    const w=diff(b,a),den=cross(d,w)
    if(Math.abs(den)<1e-7)continue
    const t=cross(diff(a,prev),w)/den,u=cross(diff(a,prev),d)/den
    if(t>=0&&t<=1&&u>=0&&u<=1&&(i>1||t>.12))return false
   }
   prev=end
  }
  return true
 }
 function grow(q,a,length,width,opacity,level){
  let s=rng()*.44-.22
  for(let retry=0;retry<6&&length>3;retry++,length*=.74){
   const p=[q,inc(q,a,.33*length),inc(q,a+s,.69*length),inc(q,a+s*1.45,length)]
   if(!avoid(p,12))continue
   minor+=line(pathC(p),level?'ffbc37':'ffde61',width,opacity)
   record(p,12)
   if(level)for(let j=0;j<3;j++){
    const t=.23+.187*j+rng()*.1
    grow(at(p,t),a+s+(j%2?1:-1)*(.43+rng()*.29),length*(.16+.175*rng()),width*.43,opacity*.69,0)
   }
   return
  }
 }
 for(const {p,w} of tree)for(let j=1;j<19;j++){
  const t=(j+rng()*.68)/19,q=at(p,t),v=at(p,t+.01)
  const ang=Math.atan2(v[1]-q[1],v[0]-q[0])+(j%2===1?-1:1)*(.52+rng()*.51)
  grow(q,ang,(.6+rng()*.66)*(1.25-t)*w*16,.31+w*.22,.14+rng()*.185,1)
 }
 // Keep the original freckle pattern independent of the new branching.
 seed=211
 for(let i=0;i<13*20*(3+6*5+1);i++)rng()

 for(let j=0;j<2150;j++){
  let x=-95+rng()*594,y=-108+574*rng()
  let color=rng()<.53?'Gyellow':'Goxide'
  dots+=ellipse(x,y,1.5+rng()*17,1.8+rng()*14,ref(color),.038+rng()*.161)
 }
 for(let j=0;j<5200;j++){
  let x=-110+rng()*603,y=-100+555*rng()
  let r=(.26+rng()**4*1.56)
  dots+=circle(x,y,r,rng()<.54?'ffc020':'680500',.045+rng()*.22)
 }
 for(let j=0;j<289;j++){
  const x=-80+rng()*538,y=-70+526*rng(),r=4+15*rng(),col=rng()<.5?'Gyellow':'Goxide'
  for(let i=0;i<14;i++){
   const a=rng()*Math.PI*2,b=r*rng()
   dots+=ellipse(x+Math.sin(a)*b,y+Math.cos(a)*b,1+rng()*4,2+rng()*3,ref(col),.023+rng()*.073)
  }
 }
 const stem1=line('M-55 -266 Q61 -90 108 22','84320e',10)+line('M-55 -266 Q61 -90 108 22','d58a29',4,.8)
 const key='clip-path="url(#Lamina)"'
 let leafPart=group('Maple',leaf+group('Warmth',glows,'',key)+group('Minor veins',minor,'',key)+group('Primary veins',major,'',key)+group('Freckles',dots,'',key)+line(pathLeaf,'bd4013',1,.37))
 content=group('Autumn',group('Bokeh',a)+stem1+leafPart,'scale(.2)')
}

main().catch(e=>{console.error(e);process.exitCode=1})
