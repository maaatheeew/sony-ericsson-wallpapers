# Device mockups

[View all 15 images](../../../Previews/Devices/README.md)

The editable [layout](scene.html) positions three product photos on a 2520 × 1392 canvas. Each K320i frame comes from `Reference/Frames`. The two other screens use the final iPhone and Mac wallpapers. Adjust the three anchors and scales in [render.cjs](render.cjs) to change the placement.

Save the following front views in a separate input folder. The masks in the layout are specific to these images. Product photos belong to their respective owners.

| Filename | Pixels | Source |
| --- | --- | --- |
| `k320i.jpg` | 500 × 650 | [PhoneArena](https://m-cdn.phonearena.com/images/phones/6505-940/Sony-Ericsson-K320.jpg) |
| `iphone.png` | 1800 × 1800 | [Bonne-Promo](https://img.bonne-promo.com/guide/26657/apple-iphone-18-pro-1-to-argent-mjt04f-a-2.png) |
| `imac.jpg` | 2520 × 1360 | [Apple](https://www.apple.com/v/imac/y/images/overview/closer-look/colors_pf_silver__di535sz3p16q_large_2x.jpg) |

With Node.js and Google Chrome installed, run the following from this folder. Replace `photos` with the input folder. The output goes to `rendered`. Omit the numbers to create the whole series.

```sh
npm install --no-save --package-lock=false --prefix .. sharp@0.34.5 playwright
node render.cjs photos rendered 04 09
```
