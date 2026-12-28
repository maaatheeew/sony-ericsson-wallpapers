const fs=require('fs'),path=require('path')
process.chdir(path.join(__dirname,'../..'))
let rows=JSON.parse(fs.readFileSync('Previews/verification.json'))
for(let r of rows){if(!fs.existsSync('Wallpapers/'+r.format+'/'+r.file)||!fs.existsSync('Reference/Frames/'+r.id+'.png'))throw Error(r.id)}
let doc=fs.readFileSync(__dirname+'/comparison.template.html','utf8').replace('__FILES__',JSON.stringify(rows)).replace('__FIRST__',JSON.stringify(JSON.parse(fs.readFileSync('Archive/Review-1/verification.json')))).replace('__SECOND__',JSON.stringify(JSON.parse(fs.readFileSync('Archive/Review-2/verification.json')))).replace('__BEFORE__',JSON.stringify(JSON.parse(fs.readFileSync('Archive/Review-3/verification.json'))))
new Function(doc.split('<script>')[1].split('</script>')[0])
fs.writeFileSync('Сравнение.html',doc)
