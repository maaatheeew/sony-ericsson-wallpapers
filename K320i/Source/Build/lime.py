import bpy,sys
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
pct=int(args[0])
root=Path(args[1]).resolve()
for sub in ['raw','draft','models']:
 (root/sub).mkdir(exist_ok=True,parents=True)
i,m,p=bpy.data.scenes
p.name='03   Portrait 3×4'
p.render.resolution_x=3600;p.render.resolution_y=4800
p.camera.name='3×4   /   3600 × 4800'
cam=p.camera.data
cam.lens*=.9375
cam.shift_x=cam.shift_x*.9375-.008
cam.shift_y*=.9375
# Preserve the same centre and field of view at the phone frame boundary.
for sc,H in [(i,128*5736/2640),(m,160)]:
 fac=(128*4/3)/H
 sc.camera.location=p.camera.location.copy();sc.camera.rotation_euler=p.camera.rotation_euler.copy()
 c=sc.camera.data;c.lens=cam.lens*fac;c.shift_x=cam.shift_x*fac;c.shift_y=cam.shift_y*fac
for o in m.objects:
 if o.type=='MESH' and '16×9' in o.name:
  for v in o.data.vertices:v.co.x=(v.co.x+22.5)*1.38-22.5
# Round off the two folds of the optical-density UV along the circumference.
# Work on the wide view only. Keep the two portrait scenes linked as before.
def soften_edges(scene):
 import numpy as np
 ring=next(o for o in scene.objects if o.type=='MESH' and len(o.data.vertices)>500)
 clone=ring.copy();clone.data=ring.data.copy()
 scene.collection.objects.link(clone)
 # shared collections need a private scene link for the Mac
 scene.collection.objects.unlink(ring)
 clone.name='Кольцо   /   Lime 5K'
 me=clone.data; uv=me.uv_layers.active.data
 coords=np.empty(len(uv)*2,dtype=np.float32)
 uv.foreach_get('uv',coords)
 a=coords.reshape(192,640,4,2)[:,:,0,0].copy()
 # Smooth mirrored texture coordinates across the seams without blurring the bands.
 sigma=16
 b=sum(np.roll(a,j,axis=1)*np.exp(-.5*(j/sigma)**2) for j in range(-64,65))/sum(np.exp(-.5*(j/sigma)**2) for j in range(-64,65))
 f=np.clip((np.abs(a-.5)-.18)/.21,0,1)
 g=a+(b-a)*f*f*(3-2*f)
 for n,(di,dj) in enumerate([(0,0),(0,1),(1,1),(1,0)]):
  coords.reshape(192,640,4,2)[:,:,n,0]=np.roll(g,(-di,-dj),axis=(0,1))
 uv.foreach_set('uv',coords)
 me.update()
soften_edges(m)

for s,fmt in [(i,'iPhone'),(m,'macOS'),(p,'3x4')]:
 s.cycles.device='CPU';s.cycles.use_denoising=True;s.cycles.samples=36
 s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.014;s.cycles.adaptive_min_samples=4
 s.render.image_settings.color_depth='16';s.render.image_settings.color_mode='RGB';s.render.image_settings.file_format='PNG';s.render.image_settings.compression=4
 s.render.filepath='//15-'+fmt+'.png';s.render.resolution_percentage=100
bpy.context.window.scene=p
bpy.context.preferences.filepaths.save_version=0
if pct==100:bpy.ops.wm.save_as_mainfile(filepath=str(root/'models'/'15 Glass.blend'),compress=True)
for s,fmt in [(p,'3x4'),(m,'macOS'),(i,'iPhone')]:
 if len(args)>2 and fmt not in args[2:]:continue
 s.render.resolution_percentage=pct
 s.render.filepath=str(root/('raw' if pct==100 else 'draft')/('15-'+fmt+'.png'))
 s.cycles.samples=36 if pct==100 else 5
 if pct==100:s.cycles.adaptive_threshold=.014
 print('START',fmt,flush=True)
 bpy.ops.render.render(scene=s.name,write_still=True)
