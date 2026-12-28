const {chromium} = require('playwright')
const {pathToFileURL} = require('node:url')
const fs = require('node:fs')
const path = require('node:path')
const sharp = require('sharp')
const root = path.resolve(__dirname, '../../..')
const [photos, output, ...keys] = process.argv.slice(2)
if (!photos || !output) throw Error('Usage: node render.cjs photos output [04 09 ...]')
const anchors = [[280,1194,1.03], [755,1194,.533], [1718,1290,.987]]
const url = (...args) => pathToFileURL(path.resolve(...args)).href

async function main() {
  const devices = {}
  for (const [id, file, width, height] of [
    ['arena','k320i.jpg',500,650], ['argent','iphone.png',1800,1800], ['macfront','imac.jpg',2520,1360]
  ]) {
    const meta = await sharp(path.join(photos, file)).metadata()
    if (meta.width !== width || meta.height !== height) throw Error('Wrong dimensions for ' + file)
    devices[id] = url(photos, file)
  }
  const designs = keys.length ? keys : Array.from({length:15}, (_, i) => String(i+1).padStart(2,'0'))
  fs.mkdirSync(output, {recursive:true})
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    const page = await browser.newPage({viewport:{width:2520, height:1392}})
    await page.goto(url(__dirname, 'scene.html'))
    for (const key of designs) {
      if (!/^(0[1-9]|1[0-5])$/.test(key)) throw Error('Use a two-digit number from 01 to 15')
      const images = {phone:url(root, 'Reference', 'Frames', key+'.png')}
      for (const [id, dir] of [['apple','macOS'], ['pro','iPhone']]) {
        const base = path.join(root, 'Wallpapers', dir)
        const file = fs.readdirSync(base).find(x => x.startsWith(key+' ') && /[.](png|jpg)$/i.test(x))
        if (!file) throw Error('Missing wallpaper '+key+' in '+base)
        images[id] = url(base, file)
      }
      await page.evaluate(async ({images, anchors, devices}) => {
        layout(...anchors)
        await populate(images, devices)
      }, {images, anchors, devices})
      const png = await page.screenshot({type:'png'})
      await sharp(png).withIccProfile('srgb').jpeg({quality:94, chromaSubsampling:'4:4:4', optimiseCoding:true})
        .toFile(path.join(output, key+'.jpg'))
    }
  } finally {
    await browser.close()
  }
}
main().catch(error => {console.error(error); process.exitCode = 1})
