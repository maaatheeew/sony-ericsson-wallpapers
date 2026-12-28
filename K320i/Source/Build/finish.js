const {Resvg}=require('@resvg/resvg-js'),fs=require('fs'),path=require('path')
const root=path.resolve(__dirname,'../..'),work=process.argv[2],names=require('./names.json')
for(let i of process.argv.slice(3)){
 const n=String(+i).padStart(2,'0')
 for(let fmt of ['3x4','iPhone','macOS']){
  const doc=fs.readFileSync(path.join(root,'Source/SVG',fmt,n+' '+names[i-1]+'.svg'),'utf8')
  const png=new Resvg(doc).render()
  fs.writeFileSync(path.join(work,n+'-'+fmt+'.png'),png.asPng())
  console.log(n,fmt,png.width,png.height)
 }
}
