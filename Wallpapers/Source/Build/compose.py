"""K320i. Blender 5.2 • self-contained procedural scenes. See README for invocation."""
import bpy, os, sys, json, math, random
from math import pi,sin,cos,sqrt,exp,radians
from pathlib import Path
from mathutils import Vector,Matrix
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0])
pct=int(args[1])
names=json.loads(Path(__file__).with_name('names.json').read_text())
savedir=out.parent/'models'
savedir.mkdir(exist_ok=True,parents=True)
sizes=[('3x4',3600,4800),('iPhone',2640,5736),('macOS',5120,2880)]
def col(c):
 if isinstance(c,str):
  s=bytes.fromhex(c.lstrip('#'))
  return tuple((((v/255+.055)/1.055)**2.4 if v>10 else v/3294.6) for v in s)+(1.,)
 return c
def node(typ,*inputs,**kw):
 global track
 t=tree.nodes.new(typ)
 for k,v in kw.items():setattr(t,k,v)
 for i,v in enumerate(inputs):
  if v is not None:wire(t.inputs[i],v)
 t.location=(0,0)
 return t
def wire(a,v):
 if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,a)
 else:a.default_value=col(v)
def mathn(op,x,y=None):return node('ShaderNodeMath',x,y,operation=op).outputs[0]
def mul(x,y):return mathn('MULTIPLY',x,y)
def sub(x,y):return mathn('SUBTRACT',x,y)
def add(x,y):return mathn('ADD',x,y)
def powr(x,y):return mathn('POWER',x,y)
def sq(x):return mul(x,x)
def ramp(x,values,mode='LINEAR'):
 n=node('ShaderNodeValToRGB',x)
 r=n.color_ramp;r.interpolation=mode
 for k,(a,b) in enumerate(values):
  e=r.elements[k] if k<2 else r.elements.new(a)
  e.position=a;e.color=col(b)
 return n.outputs[0]
def mix(f,a,b,mode='MIX'):
 return node('ShaderNodeMixRGB',f,a,b,blend_type=mode).outputs[0]
def light(c,p=1):return node('ShaderNodeEmission',c,p).outputs[0]
def shader(f,a,b):return node('ShaderNodeMixShader',f,a,b).outputs[0]
def gloss(c,r=.015):
 g=node('ShaderNodeBsdfAnisotropic',c,r)
 return g.outputs[0]
def glass(c='ffffff',r=0,ior=1.46):
 g=node('ShaderNodeBsdfGlass',c,r,ior)
 return g.outputs[0]
def worldxyz():
 return node('ShaderNodeSeparateXYZ',node('ShaderNodeNewGeometry').outputs['Position']).outputs
def begin(name,world=False):
 global tree,mat
 if world:
  mat=bpy.data.worlds.new(name);sc.world=mat
 else:mat=bpy.data.materials.new(name)
 mat.use_nodes=True
 tree=mat.node_tree;tree.nodes.clear()
def done(s,world=False):
 last=node('ShaderNodeOutputWorld' if world else 'ShaderNodeOutputMaterial',s)
 # Lay out connected nodes in layers from the shader output.
 levels={}
 def visit(n,k):
  if levels.get(n,-1)>=k:return
  levels[n]=k
  for inlet in n.inputs:
   for link in inlet.links:visit(link.from_node,k+1)
 visit(last,0)
 slots={}
 for n,k in levels.items():
  n.location=(300-k*315,-slots.get(k,0))
  slots[k]=slots.get(k,0)+(460 if n.type in ['VALTORGB','NEW_GEOMETRY','TEX_COORD'] else 300)
 return mat
def solid(name,c,p=1):
 begin(name);return done(light(c,p))
def setup(num,angle):
 global sc,ca,sa,eye,up,right
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.context.preferences.filepaths.save_version=0
 sc=bpy.context.scene
 ca,sa=cos(radians(angle)),sin(radians(angle))
 eye=Vector((0,-ca,sa));up=Vector((0,sa,ca));right=Vector((1,0,0))
 sc.render.engine='CYCLES'
 sc.cycles.device='CPU'
 sc.cycles.samples=(8 if num!=1 else 12) if pct>=100 else 4
 sc.cycles.max_bounces=12;sc.cycles.glossy_bounces=7;sc.cycles.transmission_bounces=10;sc.cycles.diffuse_bounces=1
 sc.cycles.sample_clamp_indirect=14
 sc.cycles.use_denoising=False
 sc.cycles.use_adaptive_sampling=False
 sc.cycles.use_light_tree=False
 sc.cycles.caustics_reflective=False;sc.cycles.caustics_refractive=False
 sc.view_settings.view_transform='Standard'
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
 sc.render.image_settings.color_depth='16';sc.render.image_settings.compression=8
 sc.render.resolution_percentage=100
 sc.render.film_transparent=False
 sc.render.filter_size=1.45
 sc.render.use_persistent_data=False
 sc.render.dither_intensity=1
 sc.world=None
 sc.name='01   Portrait'
 random.seed(num)
def point(x,h,d=0):return x*right+h*up+d*eye
def mesh(name,v,faces,m,smooth=True):
 me=bpy.data.meshes.new(name);me.from_pydata(v,[],faces);me.update()
 ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);me.materials.append(m)
 if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
 return ob
def grid(name,n,k,func,m,attribute=False):
 verts=[func(i/n,j/k) for i in range(n+1) for j in range(k+1)]
 faces=[(a,a+k+1,a+k+2,a+1) for i in range(n) for j in range(k) for a in [i*(k+1)+j]]
 o=mesh(name,verts,faces,m)
 if attribute:
  at=o.data.attributes.new('Across','FLOAT','POINT')
  at.data.foreach_set('value',[j/k for i in range(n+1) for j in range(k+1)])
 return o
def sphere(name,center,rad,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=(192 if name!='Contact' else 20),ring_count=(128 if name!='Contact' else 12),radius=rad,location=center)
 o=bpy.context.object;o.name=name;o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 return o
def plane(name,m,depth=-7,scale=14):
 return mesh(name,[point(x*scale,y*scale,depth) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(0,1,2,3)],m,False)
def path(name,pts,width,m):
 cu=bpy.data.curves.new(name,'CURVE')
 cu.dimensions='3D';cu.bevel_depth=width;cu.bevel_resolution=4;cu.use_fill_caps=True
 sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for k,(p,q) in enumerate(zip(sp.points,pts)):
  p.co=(*q,1)
  if name.startswith('Main bus'):
   t=min(k,len(pts)-1-k)
   if t<6:p.radius=.008+.992*sin(.5*pi*t/6)**.64
 ob=bpy.data.objects.new(name,cu);sc.collection.objects.link(ob);cu.materials.append(m);return ob
def oval(x,y,a,b,w,h,falloff=1.):
 dist=add(sq(mul(sub(x,a),1/w)),sq(mul(sub(y,b),1/h)))
 return mathn('EXPONENT',mul(dist,-falloff))
def studio(kind):
 begin('Softboxes  /  panoramic studio',True)
 raw=node('ShaderNodeTexCoord').outputs['Generated']
 x,y,z=node('ShaderNodeSeparateXYZ',raw).outputs
 h=add(.5,mul(z,.5))
 if kind=='gold':
  c=ramp(h,[(0,'32153e'),(.12,'62407a'),(.24,'ffce64'),(.34,'fffffa'),(.385,'aa4710'),(.46,'792219'),(.56,'f7a622'),(.63,'fff9a1'),(.72,'ffffef'),(.84,'e3a733'),(1,'fffad5')])
 elif kind=='pink':
  c=ramp(h,[(0,'ffdbff'),(.15,'ffbffc'),(.27,'e434ae'),(.43,'491057'),(.49,'1d073b'),(.58,'33206b'),(.7,'968cff'),(.84,'ffeefd'),(1,'6375f7')])
 else:
  c=ramp(h,[(0,'101529'),(.24,'242332'),(.38,'334459'),(.48,'514c48'),(.56,'494a4b'),(.74,'758193'),(.89,'e6eeff'),(1,'bdd9f3')])
 if kind=='window':
  c=ramp(h,[(0,'13100f'),(.45,'292929'),(.54,'373339'),(.7,'38332e'),(.88,'443424'),(.95,'785d40'),(1,'4c4037')])
 for u,v,w,k,gain in [(-.69,.49,.14,.048,6),(.4,.67,.19,.034,7),(-.16,.28,.038,.14,4),(.85,.12,.047,.23,2.6),(-.37,.91,.52,.04,2)]:
  if kind!='window':c=mix(oval(x,z,u,v,w,k),c,(gain,gain,gain,1),'ADD')
 return done(node('ShaderNodeBackground',c,1).outputs[0],True)
def heart_diffusion(scene,fmt,scale):
 # All distances are specified relative to the 128x160 film gate. The same
 # radius falls on the same part of the frame on each of the three cameras.
 nt=bpy.data.node_groups.new('09   /   Diffusion   /   '+fmt,'CompositorNodeTree')
 nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
 scene.compositing_node_group=nt
 scene.render.use_compositing=True
 scene.render.compositor_device='CPU'
 scene.render.compositor_precision='FULL'
 def create(typ,title,x,y):
  node=nt.nodes.new(typ);node.label=title;node.location=(x*235,y);node.width=187
  return node
 def connect(n,key,value):
  if isinstance(value,bpy.types.NodeSocket):nt.links.new(value,n.inputs[key])
  else:n.inputs[key].default_value=value
 def blend(a,b,t,mode,x,y,label):
  n=create('ShaderNodeMix',label,x,y);n.data_type='RGBA';n.blend_type=mode
  n.clamp_factor=True
  for i,q in zip([0,6,7],[t,a,b]):connect(n,i,q)
  return n.outputs[2]
 def blur(a,r,x,y,label):
  n=create('CompositorNodeBlur',label,x,y)
  connect(n,'Image',a);connect(n,'Type','Fast Gaussian')
  connect(n,'Size',(r*scale,r*scale))
  return n.outputs['Image']
 def gamma(a,g,x,y):
  n=create('ShaderNodeGamma','Working gamma',x,y)
  connect(n,0,a);connect(n,1,g)
  return n.outputs[0]
 def curve(a,lo,hi,x,y,label):
  n=create('ShaderNodeMapRange',label,x,y);n.clamp=True
  connect(n,0,a);connect(n,1,lo);connect(n,2,hi)
  return n.outputs[0]
 layers=create('CompositorNodeRLayers','Cycles',0,360)
 layers.scene=scene
 frame=layers.outputs['Image']
 # Derive the mask from the refracted red inclusion. Feather outside it to
 # leave the surface reflections, horizon, perimeter and shadow untouched.
 rgb=create('CompositorNodeSeparateColor','Transmission',1,-90)
 connect(rgb,'Image',frame)
 red=create('ShaderNodeMath','Red minus green',2,-90);red.operation='SUBTRACT'
 connect(red,0,rgb.outputs['Red']);connect(red,1,rgb.outputs['Green'])
 mask=curve(red.outputs[0],.025,.25,3,-90,'Heart')
 mask=blur(mask,7.5,4,-90,'Soft boundary')
 mask=curve(mask,.008,.18,5,-90,'Protect the glass')
 soft=gamma(frame,.454545,2,320)
 soft=blur(soft,5.64,3,320,'Heart   /   diffusion')
 soft=gamma(soft,2.2,4,320)
 result=blend(frame,soft,mask,'MIX',6,330,'Inclusion only')
 final=create('NodeGroupOutput','Final colour',7,330)
 connect(final,0,result)

def camera_configs(num,frames):
 x0,y0,h0=frames[0]
 # Original is 128 x 160. Change canvas extent exclusively.
 frames=[(x0,y0,h0*f) for f in (1.,.75*5736/2640,.9375)]
 sc.cycles.samples={1:17,2:17,3:15,4:10,5:16,9:24}[num] if pct>=100 else (24 if num==9 else 6 if num in (1,2,3,4) else 3)
 sc.cycles.use_adaptive_sampling=num in [1,2,3,4,5,9];sc.cycles.adaptive_threshold=.013;sc.cycles.adaptive_min_samples=4
 sc.cycles.use_denoising=num in [1,2,3,4,5,9]
 sc.render.image_settings.compression=6
 sc.render.filter_size=1.25
 views=[]
 for i,((fmt,w,h),(x,y,span)) in enumerate(zip(sizes,frames)):
  src=sc if i==0 else sc.copy()
  src.name=['01   Portrait','02   iPhone','03   macOS'][i]
  cam=bpy.data.cameras.new(fmt)
  cam.type='ORTHO';cam.ortho_scale=span*max(1,w/h)
  obj=bpy.data.objects.new('Camera   /   '+fmt,cam);src.collection.objects.link(obj)
  for old in list(src.objects):
   if old.type=='CAMERA' and old!=obj:src.collection.objects.unlink(old)
  src.camera=obj;obj.location=point(x,y,32);obj.rotation_euler=Matrix([right,up,eye]).transposed().to_euler()
  src.render.resolution_x=w;src.render.resolution_y=h
  src.render.filepath='//'+fmt+'.png'
  for layer in src.view_layers:layer.update()
  src.use_fake_user=True
  views.append(src)
 if num==9:
  for src,(fmt,w,h) in zip(views,sizes):
   src['K320i variant']='B'
   heart_diffusion(src,fmt,min(w/128,h/160)*(pct or 100)/100)
 bpy.context.window.scene=sc
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_perspective='CAMERA'
   area.spaces.active.overlay.show_overlays=False
 if pct>=100 or pct==0:
  bpy.ops.wm.save_as_mainfile(filepath=str(savedir/f'{num:02d} {names[num-1]}.blend'),compress=True)
 for idx,src in enumerate(views):
  if pct==0 or (len(args)>3 and str(idx) not in args[3]):continue
  dest=out / ('%02d-%s.png'%(num,sizes[idx][0]))
  src.render.filepath=str(dest);src.render.resolution_percentage=pct
  print('RENDER',dest,flush=True)
  bpy.ops.render.render(scene=src.name,write_still=True)
def blue():
 setup(4,43)
 studio('clear')
 # A continuous die-pressed sheet. Its normal points up and left in
 # camera space so that the right and lower walls of the caps can be seen.
 N=point(-.246,.678,.695).normalized()
 def tile(s,t,z=0):
  v=max(-1.28,min(4.56,t))
  u=max(-1.36,min(2.36,s))
  x=81.86-7.55*v-.975*v*v+(t-v)*(-7.55-1.95*v)
  y=7.44+27.55*v+1.51*v*v+(t-v)*(27.55+3.02*v)
  # Extend the perspective without a break in the first derivative.
  mixterm=(u+2.3*math.tanh((s-u)/2.3))*(v+2.58*math.tanh((t-v)/2.58))
  x+=u*36.85-2.08*u*u+(s-u)*(36.85-4.16*u)+3.53*mixterm
  y+=-u*5.58+.672*u*u+(s-u)*(-5.58+1.344*u)-2.087*mixterm
  x=(x-64)/32;y=(80-y)/32
  return point(x,y,-(N.dot(point(x,y)))/N.dot(eye))+N*z
 def palette():
  x,wy,wz=worldxyz()
  y=add(mul(wy,sa),mul(wz,ca))
  base=ramp(add(.48,add(mul(y,.134),mul(x,-.061))),[(0,'005f76'),(.18,'007da2'),(.31,'069acd'),(.5,'3faab9'),(.71,'39bd97'),(.87,'24b890'),(1,'1a977c')])
  base=mix(ramp(add(.448,mul(x,.23)),[(0,'ffffff'),(.24,'efefef'),(.77,'000000')]),base,ramp(add(.45,mul(y,.18)),[(0,'7aa2a8'),(.5,'a0a69a'),(1,'667d6a')]))
  focus=add(x,mul(y,-.327))
  glow=oval(focus,y,-.083,-1.23,.73,1.9)
  return base,glow,focus,y
 def att(tag):
  return node('ShaderNodeAttribute',attribute_name=tag).outputs['Fac']
 def applyattr(obj,key,values):
  ob=obj.data.attributes.new(key,'FLOAT','POINT')
  ob.data.foreach_set('value',values)
 begin('Pressed foil   /   folded dividers')
 base,glow,fx,y=palette()
 u,v=att('Tile X'),att('Tile Y')
 s,t=[mathn('ABSOLUTE',sub(mul(2,x),1)) for x in (u,v)]
 level=add(sq(s),sq(t))
 corners=ramp(level,[(.36,'040404'),(.76,'353535'),(.965,'ffffff')],'EASE')
 c=mix(.57,base,'002334','MULTIPLY')
 # Side and bottom facets catch separate lights. The middle of the pressed
 # groove carries a thin crest continuous between neighbouring tiles.
 crest=add(oval(t,t,.994,.994,.061,.061),oval(s,s,.994,.994,.056,.056))
 bottom=oval(v,v,.923,.923,.091,.091)
 side=oval(u,u,.912,.912,.085,.085)
 top=oval(v,v,.039,.039,.049,.049)
 left=oval(u,u,.033,.033,.051,.051)
 power=add(.031,oval(fx,y,.344,-.419,.321,3.06))
 spec=mul(add(.095,mul(1.17,corners)),add(mul(.82,bottom),mul(.61,side)))
 c=mix(mul(mul(1.37,spec),power),c,'edffff','ADD')
 c=mix(mul(mul(.69,spec),oval(fx,y,-.862,-.05,.323,3.16)),c,'dffffa','ADD')
 c=mix(mul(mul(1.51,spec),oval(fx,y,1.327,-.47,.201,2.73)),c,'a3f4ff','ADD')
 c=mix(mul(.41,add(top,left)),c,'0b3542','MULTIPLY')
 c=mix(mul(mul(.34,crest),add(.074,power)),c,'d3fffc','ADD')
 c=mix(mul(mul(.385,power),corners),c,'e9ffff','ADD')
 c=mix(mul(mul(.21,glow),corners),c,'60dbff','ADD')
 caustic=mul(mul(oval(u,u,.901,.901,.083,.083),oval(v,v,.582,.582,.277,.277)),oval(fx,y,1.43,-.81,.236,2.69))
 c=mix(mul(1.52,caustic),c,'bcfaff','ADD')
 c=mix(mul(mul(1.71,oval(fx,y,1.495,-.569,.431,2.93)),mul(oval(u,u,.939,.939,.103,.103),oval(v,v,.67,.67,.397,.397))),c,'c4ffff','ADD')
 c=mix(mul(mul(.74,oval(fx,y,-.854,-.35,.438,2.64)),mul(oval(u,u,.836,.836,.129,.129),oval(v,v,.729,.729,.245,.245))),c,'dafaf5','ADD')
 # Adjacent pressed surfaces have a common, narrow highlight. Both sides
 # approach it smoothly, even when the angled light hits only one facet.
 near=mathn('MAXIMUM',s,t)
 fillet=ramp(near,[(.86,'000000'),(.95,'8d8d8d'),(1,'ffffff')],'EASE')
 seam=mix(.48,base,'002334','MULTIPLY')
 seam=mix(mul(mul(.76,power),corners),seam,'ccfffa','ADD')
 seam=mix(mul(mul(.27,glow),corners),seam,'7ce9ff','ADD')
 strip=add(oval(s,s,.996,.996,.037,.037),oval(t,t,.996,.996,.037,.037))
 seam=mix(mul(mul(strip,add(.076,mul(.32,power))),add(.39,mul(.53,corners))),seam,'a3deed','ADD')
 seam=mix(mul(mul(oval(fx,y,1.495,-.56,.35,2.67),oval(s,s,.992,.992,.12,.12)),mul(.31,oval(t,t,.31,.31,.48,.48))),seam,'b6f7ff','ADD')
 c=mix(fillet,c,seam)
 foil=done(light(c))
 begin('Aqua glass   /   domed button')
 base,glow,fx,y=palette()
 dx=att('East')
 dy=att('South')
 r=att('Across')
 # Positive values on the near wall facing the viewer.
 slope=add(dy,mul(dx,.405))
 facing=ramp(add(.46,mul(slope,.6)),[(0,'73a69e'),(.22,'a7c6b9'),(.51,'f1fff5'),(.77,'eefff7'),(1,'9cc7bc')],'EASE')
 tint=mix(.52,base,facing,'MULTIPLY')
 hi=add(oval(fx,y,-.063,-1.43,.51,1.64),mul(.262,oval(fx,y,1.053,-1.476,.424,1.56)))
 tint=mix(mul(mul(1.23,hi),add(.962,mul(.664,slope))),tint,(1.26,1.52,1.73,1),'ADD')
 tint=mix(mul(mul(.47,glow),oval(slope,slope,.391,.391,.38,.38)),tint,'e4ffff','ADD')
 edge=ramp(r,[(.5,'000000'),(.61,'0d0d0d'),(.77,'e5e5e5'),(.881,'ffffff')],'EASE')
 wall=ramp(r,[(.55,'256979'),(.73,'13505f'),(.845,'013c51'),(.962,'0f5263'),(1,'246774')],'EASE')
 tint=mix(mul(.825,edge),tint,wall,'MULTIPLY')
 tint=mix(mul(mul(.83,edge),hi),tint,'005673')
 tint=mix(mul(edge,mul(.54,oval(fx,y,.283,-1.33,1.085,1.53))),tint,'00608a')
 tint=mix(mul(mul(.31,oval(fx,y,-.773,-.57,.347,2.62)),oval(dx,dy,.654,.422,.214,.257)),tint,'effff8','ADD')
 reflection=mul(oval(r,r,.59,.59,.071,.071),ramp(slope,[(.06,'090909'),(.64,'ffffff')],'EASE'))
 tint=mix(mul(reflection,add(.024,mul(1.24,oval(fx,y,-.043,.49,.675,2.74)))),tint,'e7fffb','ADD')
 tint=mix(mul(mul(1.27,oval(dx,dy,-.769,.154,.144,.59)),oval(fx,y,1.067,-.61,.59,2.95)),tint,'befffb','ADD')
 tint=mix(mul(.187,oval(dx,dy,.568,-.43,.325,.291)),tint,'005567','MULTIPLY')
 tint=mix(mul(mul(.58,oval(dx,dy,-.632,.49,.265,.402)),oval(fx,y,1.07,-1.21,.58,1.88)),tint,'9ce4ff','ADD')
 ref=node('ShaderNodeBsdfRefraction','b8f2f9',0,1.48).outputs[0]
 material=done(shader(mul(.046,sub(1,mul(.58,edge))),light(tint),ref))
 # All contacting edges of the tile surfaces share the same world coordinates.
 nf=58 if pct>=100 else 30
 nt=144 if pct>=100 else 84
 nr=64 if pct>=100 else 40
 uv=[(i/nf,j/nf) for i in range(nf+1) for j in range(nf+1)]
 east=[];south=[]
 def cap(t,u):
  q=u*pi/2
  radius=.96*sin(q)+.04*u
  du=radius*cos(t*2*pi);dv=radius*sin(t*2*pi)
  return du,dv,.139*(.49*cos(q)+.51*(1-radius**8)**.54)
 for i in range(nt+1):
  for j in range(nr+1):
   a,b,_=cap(i/nt,j/nr)
   east.append(a);south.append(b)
 for row in range(-6,10):
  for column in range(-7,11):
   center=tile(column,row)
   if abs(center.dot(right))>6.42 or abs(center.dot(up))>6.32:continue
   if abs(center.dot(right))>3.57 and abs(center.dot(up))>3.4:continue
   def bed(s,t):
    ax,ay=abs(2*s-1),abs(2*t-1)
    def ridge(q):
     return .029*exp(-((q-.88)/.125)**2)+.009*exp(-((q-1)/.055)**2)
    return tile(column+s-.5,row+t-.5,-.073+ridge(ax)+ridge(ay))
   def cell(t,u):
    a,b,z=cap(t,u)
    return tile(column+.457*a,row+.450*b,z)
   tag='   /   %d · %d'%(row,column)
   ob=grid('Pressed foil'+tag,nf,nf,bed,foil)
   applyattr(ob,'Tile X',[a for a,b in uv])
   applyattr(ob,'Tile Y',[b for a,b in uv])
   ob=grid('Glass lens'+tag,nt,nr,cell,material,True)
   applyattr(ob,'East',east);applyattr(ob,'South',south)
 # Apply the selected finish once, then share the material across cameras.
 import runpy
 coat=runpy.run_path(str(Path(__file__).resolve().parents[1]/'Gloss'/'finish.py'))['coat']
 coat('F')
 camera_configs(4,[(0,0,16/3)])

def normal():
 return node('ShaderNodeSeparateXYZ',node('ShaderNodeNewGeometry').outputs['Normal']).outputs
def shell(name,ior):
 begin(name)
 nx,ny,nz=normal()
 # Trace the reflected view direction from the actual hit point to
 # a common finite wall in world coordinates. The three marbles therefore
 # see different panes, foreshortening and naturally curved mullions.
 wx,wy,wz=worldxyz()
 dview=add(mul(ny,-ca),mul(nz,sa))
 rx,ry,rz=mul(mul(2,dview),nx),add(mul(mul(2,dview),ny),ca),sub(mul(mul(2,dview),nz),sa)
 wall=mathn('DIVIDE',sub(-8.20,wx),mathn('MINIMUM',-.001,rx))
 u,v=add(wy,mul(wall,ry)),add(wz,mul(wall,rz))
 ny=add(mul(ny,sa),mul(nz,ca))
 d=add(sq(nx),sq(ny))
 env=ramp(add(.5,mul(ny,.5)),[(0,'675852'),(.23,'151317'),(.4,'302a2a'),(.68,'728187'),(.89,'d0d2d7'),(1,'313136')])
 # Thin window bars, broad light falloff, and the weaker side panel.
 for cx,cy,w,h,energy in [(-1.42,6.49,.913,1.57,31),(.26,6.49,.629,1.57,27),(-1.42,4.18,.913,.576,16),(.26,4.18,.629,.576,9),(-7.31,4.49,1.19,1.12,27),(-7.31,2.84,1.19,.41,11)]:
  haze=oval(u,v,cx,cy,w*1.19,h*1.16)
  pane=mul(boxmask(u,v,cx,cy,w,h,.33),add(.34,mul(.88,haze)))
  env=mix(pane,env,(energy*.85,energy,energy*1.07,1),'ADD')
  env=mix(haze,env,(4.3,4.85,5.49,1),'ADD')
 env=mix(oval(u,v,-.623,5.91,2.69,3.26),env,(2.42,2.68,2.97,1),'ADD')
 # Ceiling strip in a second plane, also evaluated on the reflected ray.
 ceiling=mathn('DIVIDE',sub(10.5,wz),mathn('MAXIMUM',.001,rz))
 xx=add(wx,mul(ceiling,rx))
 yy=add(wy,mul(ceiling,ry))
 env=mix(boxmask(xx,yy,3.288,6.42,1.44,1.066,.58),env,(11.,8.4,5.8,1),'ADD')
 env=mix(oval(xx,yy,3.23,6.39,2.36,1.26),env,(4.6,3.3,1.79,1),'ADD')
 env=mix(oval(nx,ny,.84,-.386,.044,.103),env,(5.2,4.9,4.3,1),'ADD')
 env=mix(mul(.56,boxmask(add(nx,mul(.46,ny)),ny,.665,-.379,.027,.123,.6)),env,(14.,13.,12.,1),'ADD')
 env=mix(mul(.47,oval(nx,ny,-.85,-.49,.052,.21)),env,(6.,5.7,4.,1),'ADD')
 env=mix(mul(.43,oval(nx,ny,-.34,.72,.62,.32)),env,(1.7,1.74,1.92,1),'ADD')
 tint=ramp(d,[(0,'fffefe'),(.62,'f9ffff'),(.836,'e8eef1'),(1,'c3c7d0')])
 # White studio ceiling above the two nearer balls.
 wx,wy,wz=worldxyz()
 card=ramp(add(.333,mul(wy,.276)),[(0,'ffffff'),(.574,'ffffff'),(.922,'000000')])
 illum=mix(.22,oval(nx,ny,.015,.69,.96,.585),oval(nx,ny,-.26,.76,.835,.215))
 env=mix(mul(mul(card,illum),sub(1,d)),env,(1.0,1.1,1.3,1),'ADD')

 # Edge of the warm reflector as it wraps the lower left side of the ball.
 edge=oval(d,d,.942,.942,.074,.074)
 side=mix(oval(nx,ny,-.876,-.416,.26,.35),(.24,.136,.025,1),(2.44,1.97,1.51,1))
 env=mix(mul(edge,ramp(ny,[(0,'ffffff'),(.27,'070707')])),env,side,'ADD')
 env=mix(oval(nx,ny,-.924,-.254,.024,.088),env,(2.4,2.1,1.8,1),'ADD')
 return done(optical(tint,env,ior,'fbfcfd',.15))
def curve(points,t):
 # Uniform cubic B-spline. All interior joins have continuous curvature.
 p=[points[0]]*2+points+[points[-1]]*2
 u=t*(len(p)-3)
 k=min(len(p)-4,int(u));v=u-k
 a,b,c,d=[Vector(q) for q in p[k:k+4]]
 return (a*((1-v)**3)+b*(3*v**3-6*v*v+4)+c*(-3*v**3+3*v*v+3*v+1)+d*v**3)/6
def life():
 setup(1,20)
 studio('window')
 balls=[(.757,-2.045,1.108),(-1.242,.956,.842),(.249,3.167,.659)]
 begin('Silver sweep  /  caustic pools')
 x,y,z=worldxyz()
 c=ramp(add(.371,mul(y,.064)),[(0,'e4f6ff'),(.215,'e6f1fc'),(.308,'d8e2e8'),(.386,'d4dee8'),(.46,'8d9093'),(.545,'55565a'),(.77,'363739'),(1,'27272a')],'EASE')
 for j,(a,b,r) in enumerate(balls):
  c=mix(mul(.62,oval(x,y,a+.41*r,b+.005*r,1.38*r,1.06*r)),c,'211d19')
  c=mix(oval(x,y,a,b-.074*r,.99*r,.769*r),c,'15110f')
  c=mix(oval(x,y,a-.282*r,b-.366*r,.314*r,.243*r),c,[(1.32,1.35,1.,1),(1.47,.83,.37,1),(.2,.4,.72,1)][j],'ADD')
  c=mix(oval(x,y,a-.276*r,b-.409*r,.211*r,.196*r),c,(1.4,1.4,1.4,1),'ADD')
 # A neutral card visible through the back of each marble.
 shade=ramp(add(.31,mul(y,.077)),[(0,'f0eff0'),(.178,'dadada'),(.33,'676763'),(.48,'161410'),(.591,'67686e'),(.74,'515357'),(1,'303032')],'EASE')
 shade=mix(mul(.97,oval(x,y,-1.21,1.01,1.43,1.56)),shade,'261e19')
 shade=mix(mul(.48,oval(x,y,.56,-2,.94,1.29)),shade,'402c22')
 # Neutral cards in the transmitted view at the far side of each marble.
 shade=mix(oval(x,y,-1.22,2.06,1.38,.923),shade,'aaa7a2')
 shade=mix(oval(x,y,.774,-.51,1.76,.844),shade,'dededb')
 c=mix(mul(.98,node('ShaderNodeLightPath').outputs['Is Transmission Ray']),c,shade)
 grain=node('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=415
 grain.inputs['Detail'].default_value=2
 c=mix(.085,c,grain.outputs['Fac'],'MULTIPLY')
 ground=done(light(c))
 mesh('Ground',[(-30,-30,0),(30,-30,0),(30,40,0),(-30,40,0)],[(0,1,2,3)],ground,False)
 IOR=1.485
 gm=shell('Crystal  /  window light',IOR)
 for k,(x,y,r) in enumerate(balls):sphere('Crystal %02d'%(k+1),(x,y,r),r,gm)
 def inside(index,x,y,depth):
  # Place physical inlays along refracted rays through landmark points.
  center=Vector(balls[index]);radius=balls[index][2]
  a=((x-64)*4.34/170.6666667-center.x)/radius
  b=((80-y)*4.34/170.6666667+.8-center.dot(up))/radius
  r=math.hypot(a,b)
  if r>.994:a*=.994/r;b*=.994/r;r=.994
  z=sqrt(1-r*r)
  n=point(a,b,z)
  ray=-eye/IOR+(z/IOR-sqrt(1-(r/IOR)**2))*n
  return center+radius*(n+ray*(z*(1-depth)+.025))
 def leaf(x,y,d=0):
  return inside(0,x,y,.03+.052*cos((y-73)*.058)-.00057*(x-89)**2+d)
 left=[(85.8,55.25),(77,56.5),(68,66),(66.4,89),(72,108),(80,123),(85,138),(91,141.5),(95,141.2)]
 rightside=[(85.8,55.25),(90,55),(97,63),(107,73),(111,93),(116,108),(111,123),(106,139),(95,141.2)]
 begin('Embedded circuitry  /  teal')
 x,y,z=worldxyz()
 c=ramp(mul(z,.474),[(0,'284732'),(.37,'00494d'),(.7,'00676d'),(.92,'008384'),(1,'159581')])
 c=mix(mul(.43,oval(x,z,.976,1.34,.33,.77)),c,'004550','MULTIPLY')
 c=mix(mul(.3,oval(x,z,.44,1.92,.27,.62)),c,'23ad70','ADD')
 green=done(light(c))
 def blade(u,v):
  a=curve(left,u).lerp(curve(rightside,u),v)
  return leaf(a.x,a.y)
 grid('Core  /  green circuit',128,56,blade,green)
 begin('Gold traces and pads')
 gx,gy,gz=worldxyz()
 gc=ramp(mul(gz,.48),[(0,'81862b'),(.39,'a0a514'),(.71,'c8d810'),(.97,'e5ef24'),(1,'dafa3b')])
 trace=done(light(gc))
 # Coordinates in the plane of the leaf, in original pixel units.
 # Each segment starts at the same 45° tangent, mirrored about the spine.
 # The following distances are the outgoing run, the lateral step and
 # the final diagonal. Negative steps follow the spine towards the tip.
 rows=[
  ((2.45,1.56,0),(2.93,0,0)),
  ((3.05,3.12,1.24),(4.78,-1.31,0)),
  ((3.98,3.86,1.72),(5.03,-1.41,2.28)),
  ((4.22,4.83,2.02),(5.22,1.97,2.33)),
  ((4.43,5.68,2.74),(5.91,1.45,3.35)),
  ((4.1,5.98,3.93),(5.32,1.03,6.13)),
  ((4.22,6.25,4.9),(13.17,0,0)),
  ((6.03,5.52,3.87),(7.01,-1.09,7.42)),
  ((6.21,5.88,3.82),(9.33,-2.13,6.83)),
  ((7.08,4.93,2.74),(11.32,-1.6,5.96)),
  ((7.61,4.28,1.22),(12.36,-1.6,5.71)),
  ((7.04,3.93,0),(9.04,-1.6,9.53)),
  ((6.28,2.12,1.54),(10.28,-1.6,8.25)),
  ((4.21,2.1,1.78),(11.98,-1.6,6.65)),
  ((4.57,1.58,1.14),(13.05,-1.6,5.76)),
  ((4.36,1.38,.59),(13.98,-1.6,3.17)),
  ((4.01,1.39,0),(11.93,-1.65,4.79)),
  ((3.62,1.16,0),(9.84,-1.51,6.19)),
  ((3.38,.92,0),(8.01,-1.67,5.51)),
  ((3.61,0,0),(9.89,-1.44,5.27)),
  ((2.49,0,0),(8.11,-1.03,4.19))]
 def routepoints(n,sgn):
  h=3.84+3.849*n
  d,a,b=rows[n][int(sgn>0)]
  pts=[(0,h),(sgn*d,h-d)]
  if a:
   d+=max(0,a);h+=a
   pts.append((sgn*d,h-d))
  if b:pts.append((sgn*(d+b),h-d-b))
  return pts
 # Scribe the copper strips on the refracted leaf surface. Generate both
 # edges in screen units before refraction so even the last row retains
 # its width. The spine is one step above the fingers in the glass.
 axis=Vector((.138,1)).normalized()
 across=Vector((axis.y,-axis.x))
 def xy(d,h):
  return Vector((83.4,57.4))+d*across+h*axis
 def strip(name,pts,width,height,material):
  route=[pts[0]]
  for a,b,c in zip(pts,pts[1:],pts[2:]):
   dist=min(.54,.38*(b-a).length,.38*(c-b).length)
   f=b+(a-b).normalized()*dist
   g=b+(c-b).normalized()*dist
   for j in range(13):
    t=j/12
    route.append((1-t)**2*f+2*t*(1-t)*b+t**2*g)
  route.append(pts[-1])
  pp=[]
  for a,b in zip(route,route[1:]):
   steps=max(1,math.ceil((a-b).length/.19))
   for j in range(steps):pp.append(a.lerp(b,j/steps))
  pp.append(pts[-1])
  vs=[]
  for j,p in enumerate(pp):
   if j==0:t=(pp[1]-pp[0]).normalized()
   elif j==len(pp)-1:t=(pp[-1]-pp[-2]).normalized()
   else:t=((p-pp[j-1]).normalized()+(pp[j+1]-p).normalized()).normalized()
   side=Vector((t.y,-t.x))
   for w in (-.5,0,.5):
    vs.append(leaf(*(p+side*(w*width)),height))
  faces=[(j,j+1,j+4,j+3) for j in range(len(vs)-3) if j%3<2]
  o=mesh(name,vs,faces,material)
  o['Projected width (K320i px)']=width
  return o
 def disc(name,p,r,height,material):
  def shape(t,u):
   q=p+Vector((cos(t*2*pi),sin(t*2*pi)))*(r*u)
   return leaf(*q,height)
  return grid(name,72,5,shape,material)
 for n in range(len(rows)):
  for sgn in (-1,1):
   route=[xy(d,h) for d,h in routepoints(n,sgn)]
   key=('L' if sgn<0 else 'R')+str(n+1).zfill(2)
   strip('PCB  /  trace '+key,route,.707,.024,trace)
   disc('Contact  /  '+key,route[-1],.682,.034,trace)
 for tag,clr,width,height in [('recessed stem','143f37',1.58,.053),('raised ridge','839335',.571,.068)]:
  m=solid('Midrib   /   '+tag,clr)
  start,end=xy(0,.31),xy(0,82.31)
  strip('Main bus  /  '+tag,[start,end],width,height,m)
  for j,p in enumerate([start,end]):disc('Stem end  /  '+tag+str(j),p,width*.5,height+.002,m)
 for sgn in [-1,1]:
  def side(u,v):
   if sgn<0:
    a=curve([(61,79),(57,89),(55,109),(66,129),(81,139),(92,141)],u)
    b=curve([(61,79),(68,86),(78,104),(85.43,118),(88.33,132),(92,141)],u)
   else:
    a=curve([(131,75),(114,84),(106,97),(110,115),(106,136),(103,140)],u)
    b=curve([(131,75),(136,90),(133,109),(125,122),(117,132),(103,140)],u)
   xy=a.lerp(b,v)
   return inside(0,*xy,.265-.09*(2*v-1)**2 if sgn<0 else -.239+.084*(2*v-1)**2)
  begin('Peridot' if sgn<0 else 'Moss')
  sx,sy,sz=worldxyz()
  u=node('ShaderNodeAttribute',attribute_name='Across').outputs['Fac']
  cr=ramp(u,[(0,'1e430e'),(.26,'5e7830'),(.45,'42772a'),(.49,'254119'),(.51,'80aa47'),(.58,'708b38'),(.88,'628f32'),(1,'529d39')])
  cr=mix(mul(.52,oval(sx,sz,.54,.528,.48,.33)),cr,'a8b582')
  cr=mix(mul(.445,oval(sx,sz,1.23,.72,.31,.51)),cr,'223808')
  rib=add(mul(48,sz),mul(11,mathn('ABSOLUTE',sub(u,.5))))
  cr=mix(mul(.178,powr(mul(.5,add(1,mathn('SINE',rib))),4)),cr,'2c4b0e')
  grain=node('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=41;grain.inputs['Detail'].default_value=4
  cr=mix(.24,cr,grain.outputs['Fac'],'MULTIPLY')
  cr=mix(mul(.28,oval(u,u,.52,.52,.019,.019)),cr,'52911b','ADD')
  grid('Side leaf',140,48,side,done(light(cr)),True)
 for n,pal in [(1,['a3a219','bf2715','aab916','bb550a','ee8d22','80c834','cf4323','ab870b','761d0f']), (2,['084a76','598315','086331','17509e','0a74ad','98b336','035c52','597216','3d700a'])]:
  if n==1:
   A=[(-16,62),(-13,70),(-3,79),(7,79),(15,72),(22,56),(30,44),(34,38.8)]
   B=[(-16,62),(-9,76),(5,90),(17,89),(28,83),(40,71),(42,53),(40.5,43.7)]
  else:
   # The tail curls towards the far side of the marble. Each filament
   # follows the rounded bend and tapers smoothly inside the glass.
   A=[(55.57,29.77),(57.14,27.39),(59.73,27.95),(61.04,29.12),(62.7,32.1),(63.88,35.91),(66.2,39.6),(70,41),(83,42),(88,46),(91,50.5)]
   B=[(55.57,29.77),(54.1,32.01),(52.6,35.35),(52.4,38.92),(53.39,42.64),(55.21,45),(59,49),(64,59),(75,58),(85,52),(91,50.5)]
  for j,shade in enumerate(pal):
   def stripe(u,v):
    t=(j+v*1.002)/len(pal)
    xy=curve(A,u).lerp(curve(B,u),t)
    depth=.053+.22*sin(u*pi)-.156*t+.016*sin(v*pi)
    if n==2:depth-=.54*(1-math.tanh((u-.242)*10))*.5
    return inside(n,*xy,depth)
   begin('Embedded ribbon %02d'%j)
   sx,sy,sz=worldxyz()
   u=node('ShaderNodeAttribute',attribute_name='Across').outputs['Fac']
   m=ramp(u,[(0,'846344'),(.14,'dcce9d'),(.44,'ffffee'),(.76,'e9cda4'),(1,'6c561f')])
   colour=mix(.61,shade,m,'MULTIPLY')
   colour=mix(mul(.53,oval(sz,sz,.39,.42,.42,.56)),colour,'3c271a','MULTIPLY')
   if n==2:
    fold=node('ShaderNodeAttribute',attribute_name='Along').outputs['Fac']
    colour=mix(ramp(fold,[(.03,'ffffff'),(.135,'dedede'),(.348,'000000')],'EASE'),colour,'4d5666','MULTIPLY')
   band=grid('Coloured glass filaments',252 if n==2 else 180,16,stripe,done(light(colour)),True)
   if n==2:
    along=band.data.attributes.new('Along','FLOAT','POINT')
    along.data.foreach_set('value',[u/252 for u in range(253) for _ in range(17)])
    band.name='Rear inlay  /  continuous fold %02d'%(j+1)
 camera_configs(1,[(0,.8,4.34)])

def artglass(c,tint,gain=.78,trans=.19):
 # A tinted solid core transmits the background and its neighbours.
 x,y,z=normal()
 f=node('ShaderNodeFresnel',1.466).outputs[0]
 env=ramp(add(.5,mul(y,.5)),[(0,'f69dfa'),(.18,'ba68dc'),(.35,'140323'),(.58,'210858'),(.72,'bea9fa'),(1,'473a9d')])
 for a,b,w,h,q in [(-.433,.623,.095,.025,4.1),(-.268,.62,.038,.023,7.3),(.593,.446,.023,.118,3.6),(-.76,-.08,.024,.137,1.51),(.34,-.67,.14,.023,1.23)]:
  env=mix(boxmask(add(x,mul(y,.24)),sub(y,mul(x,.136)),a,b,w,h,.31),env,(q,q*.85,q,1),'ADD')
 c=mix(mul(.64,f),c,env,'ADD')
 front=node('ShaderNodeAddShader',light(c,gain),node('ShaderNodeBsdfRefraction',mix(trans,'000000',tint),0,1.466).outputs[0]).outputs[0]
 front=shader(.136,front,glass(tint,.008,1.466))
 back=node('ShaderNodeBsdfRefraction','fbecff',0,1.466).outputs[0]
 return done(shader(node('ShaderNodeNewGeometry').outputs['Backfacing'],front,back))
def jewel(name,colors,boost=1,star=False):
 begin(name)
 x,y,z=normal()
 f=node('ShaderNodeLayerWeight',.5).outputs['Facing']
 c=ramp(y2:=add(.5,mul(y,.5)),[(0,colors[2]),(.16,colors[1]),(.32,colors[0]),(.58,colors[0]),(.755,colors[2]),(.82,colors[3]),(1,colors[2])],'EASE')
 c=mix(oval(x,y,.08,.45,.72,.235),c,colors[3],'ADD')
 c=mix(mul(.83,powr(f,1.7)),c,colors[1],'MULTIPLY')
 c=mix(mul(.87,powr(f,6)),c,colors[2],'ADD')
 c=mix(oval(x,y,-.21,.65,.17,.075),c,(.66,.63,.84,1),'ADD')
 for xx,yy,rr,b in [(-.21,.65,.045,3.5),(.56,.53,.04,.62),(-.7,.37,.029,.52),(.26,.87,.022,.33)]:
  c=mix(oval(x,y,xx,yy,rr,rr),c,(b,b*.92,b,1),'ADD')
 if star:
  for w,h,g in [(.024,.37,1.85),(.14,.028,.88),(.065,.092,2.4),(.24,.4,.53)]:
   c=mix(oval(x,y,-.015,(-.314 if name=='Indigo' else -.198),w,h),c,(g,.54*g,1.4*g,1),'ADD')
 middle=sub(y,mul(.35,sq(x)))
 c=mix(mul(.37,oval(x,middle,-.06,-.41,.92,.038)),c,colors[2],'ADD')
 c=mix(mul(.93,oval(x,y,.67,-.51,.073,.29)),c,colors[2],'ADD')
 c=mix(mul(.91,oval(x,y,-.69,-.44,.067,.4)),c,colors[1],'ADD')
 c=mix(mul(.28,oval(x,y,0,.03,.92,.37)),c,colors[0],'MULTIPLY')
 c=mix(mul(.44,oval(x,y,-.28,.58,.44,.22)),c,colors[3],'ADD')
 trans=node('ShaderNodeBsdfRefraction',mix(.28,colors[2],'382441','ADD'),0,1.32).outputs[0]
 rad=add(sq(x),sq(y))
 c=mix(mul(.71,mathn('EXPONENT',mul(-132,sq(sub(rad,.77))))),c,colors[0],'MULTIPLY')
 c=mix(mul(.52,mathn('EXPONENT',mul(-644,sq(sub(rad,.86))))),c,colors[2],'ADD')
 c=mix(oval(x,y,-.48,.56,.11,.029),c,colors[3],'ADD')
 c=mix(oval(x,y,.12,.69,.42,.018),c,colors[3],'ADD')
 if name in ('Ruby','Orchid','Indigo','Fuchsia'):
  # Coloured studio strips reflected by the plastic at grazing angles.
  for v,w,q in [(.019,.023,.58),(.078,.009,.46),(.13,.041,.36)]:
   distort=add(x,mul(.37,sq(y)))
   c=mix(mul(q,oval(distort,y,.78-v,.25,w,.439)),c,colors[3],'ADD')
   c=mix(mul(q,oval(distort,y,-.68+v,.18,w,.506)),c,colors[2],'ADD')
  c=mix(mul(.67,oval(x,y,0,.035,.97,.032)),c,colors[0],'MULTIPLY')
  c=mix(mul(.48,oval(x,y,0,-.14,.94,.037)),c,colors[0],'MULTIPLY')
  c=mix(mul(.54,oval(x,y,-.12,.06,.81,.152)),c,colors[0],'MULTIPLY')
  c=mix(oval(x,y,.17,-.62,.176,.034),c,colors[3],'ADD')
  if name=='Indigo':
   c=mix(mul(.65,oval(x,y,.02,.59,.79,.36)),c,'101a49','MULTIPLY')
   c=mix(mul(.91,oval(x,y,-.21,.631,.42,.27)),c,'060e2c','MULTIPLY')
   c=mix(mul(.54,oval(x,y,.01,.46,.95,.66)),c,'002569','ADD')
   c=mix(mul(.91,oval(x,y,-.012,-.86,.065,.073)),c,'ff6af2','ADD')
   c=mix(mul(.8,oval(x,y,-.012,-.67,.022,.24)),c,'f28aed','ADD')
   for k in range(3):
    r2=add(sq(mul(x,.97)),sq(add(y,.33+k*.127)))
    c=mix(mul(.64,mathn("EXPONENT",mul(-319,sq(sub(r2,.87-k*.074))))),c,'0c0f37','MULTIPLY')
   c=mix(mul(.87,oval(x,y,.015,.36,.662,.524)),c,'00134b','MULTIPLY')
   c=mix(mul(.53,oval(x,y,-.2,.53,.456,.327)),c,'1127a6','ADD')
   arc=add(y,mul(.61,sq(x)))
   c=mix(mul(.57,oval(x,arc,.0,.768,.72,.061)),c,'15138c','ADD')
   c=mix(mul(.56,oval(x,y,.007,-.856,.12,.114)),c,'ff82fa','ADD')
   c=mix(mul(.36,oval(x,y,.015,-.38,.193,.317)),c,'e66aef','ADD')
   c=mix(mul(.64,oval(x,y,.0,.49,.72,.491)),c,'010f4f','MULTIPLY')
   c=mix(oval(x,y,-.008,-.30,.136,.035),c,(1.44,1.,1.61,1),'ADD')
   c=mix(mul(.46,oval(x,y,.01,-.318,.044,.248)),c,'ffe4ff','ADD')
  if name in ['Ruby','Orchid']:
   c=mix(mul(.83,oval(x,y,-.02,-.12,.78,.34)),c,'990000' if name=='Ruby' else '44028a','MULTIPLY')
   c=mix(mul(.42,oval(x,y,.23,.27,.74,.29)),c,'ff6541' if name=='Ruby' else 'b51bfa','ADD')
   c=mix(mul(.81,oval(x,y,-.21,.65,.265,.133)),c,colors[3])
   c=mix(oval(x,y,-.022,.606,.067,.067),c,'fffffe','ADD')
   c=mix(mul(.83,oval(x,y,0,.018,.85,.074)),c,colors[0],'MULTIPLY')
   c=mix(mul(.77,oval(x,y,0,-.63,.59,.24)),c,colors[2],'ADD')
   c=mix(mul(.67,oval(x,y,.04,.4,.91,.26)),c,colors[3],'ADD')
   c=mix(mul(.83,oval(x,y,0,-.18,.84,.53)),c,'ad0006' if name=='Ruby' else '48004e','MULTIPLY')
   c=mix(mul(.8,oval(x,y,.22,-.185,.78,.12)),c,'7b0002' if name=='Ruby' else '250057','MULTIPLY')
  if name=='Fuchsia':
   c=mix(mul(.99,oval(x,y,-.01,.08,.89,.29)),c,'490150','MULTIPLY')
   c=mix(mul(.85,oval(x,y,-.01,.08,.89,.23)),c,'57005e','MULTIPLY')
   c=mix(mul(.88,oval(x,y,.01,-.23,.77,.077)),c,'ed77ff','ADD')
   c=mix(mul(.88,oval(x,y,.018,.455,.055,.08)),c,'fff3ff','ADD')
 if name=='Glass rose':
  c=ramp(y2,[(0,'20012b'),(.122,'30074d'),(.27,'ad91ec'),(.54,'e1bbff'),(.78,'ffd5ff'),(1,'e230d9')])
  c=mix(powr(f,2.),c,'780588','MULTIPLY')
  c=mix(oval(x,y,.05,.21,.66,.25),c,'e9acff','ADD')
  c=mix(oval(x,y,-.06,-.17,.088,.027),c,'ffffff','ADD')
 if name.startswith('Rose'):
  c=ramp(y2,[(0,colors[1]),(.38,colors[2]),(.74,colors[3]),(1,colors[1])],'EASE')
  c=mix(mul(1.,powr(f,.84)),c,colors[1],'MULTIPLY')
  c=mix(oval(x,y,-.34,.166,.045,.069),c,'fff2ff','ADD')
  c=mix(mul(.75,mathn('EXPONENT',mul(-96,sq(sub(rad,.73))))),c,colors[0],'MULTIPLY')
  if name.startswith('Rose'):
   c=mix(powr(f,1.29),'ffbdf8' if name=='Rose small' else 'ffaefb','a91aab')
   c=mix(.33,c,colors[3],'ADD')
   return artglass(c,'febfff',.91,.163)
 if name=='Glass rose':
  c=ramp(y2,[(0,'100026'),(.147,'350050'),(.29,'bdaeee'),(.57,'febaff'),(.91,'ffcfff'),(1,'e868d0')],'EASE')
  k=add(y,mul(-.38,mathn('ABSOLUTE',x)))
  c=mix(ramp(add(.835,k),[(0,'ffffff'),(.109,'000000')]),c,'1b0025')
  c=mix(mul(.97,powr(f,1.05)),c,'82018e','MULTIPLY')
  c=mix(oval(x,y,-.03,.13,.093,.029),c,'ffe0ff','ADD')
  c=mix(oval(x,y,0,.859,.06,.082),c,'ffebff','ADD')
  gx,gy,gz=worldxyz()
  apex=add(gy,mul(-.9,mathn('ABSOLUTE',gx)))
  c=mix(ramp(add(2.05,apex),[(0,'ffffff'),(.187,'000000')]),c,ramp(add(.5,mul(gx,1.9)),[(0,'612077'),(.5,'100327'),(1,'3d125b')]))
  c=mix(mul(.86,mathn('EXPONENT',mul(-110,sq(sub(rad,.94))))),c,'931e93','MULTIPLY')
  c=mix(mul(.48,oval(x,y,.12,.69,.83,.124)),c,'ff6ad0')
  c=mix(mul(.79,oval(x,y,.02,.13,.76,.65)),c,'ffb7fc')
  c=mix(mul(.23,oval(x,y,0,-.234,.073,.034)),c,'fffdff','ADD')
  c=mix(mul(.69,oval(x,y,.012,.66,.93,.096)),c,'f472ef')
  c=mix(mul(.51,oval(x,y,.017,.77,.059,.071)),c,'fdfdff','ADD')
  c=mix(mul(.18,oval(x,y,-.49,-.43,.118,.46)),c,'94a1cc','ADD')
  c=mix(mul(.18,oval(x,y,.46,-.47,.174,.36)),c,'aebdff','ADD')
  c=mix(mul(.58,oval(x,y,0,-.48,.71,.42)),c,'b7c4fa')
  c=mix(ramp(add(2.127,apex),[(0,'ffffff'),(.214,'000000')]),c,ramp(add(.5,mul(gx,1.9)),[(0,'7b24a1'),(.5,'100327'),(1,'480e69')]))
  c=mix(mul(.46,oval(x,y,0,-.224,.093,.026)),c,'fff6ff','ADD')
  c=mix(mul(.67,oval(x,y,-.55,-.5,.086,.363)),c,'a68edb','ADD')
  c=mix(mul(.85,oval(x,y,.02,.683,.42,.028)),c,'ed55fb','ADD')
  return artglass(c,'f9b8fe',1.004,.091)
 if name in ['Orchid','Ruby']:
  c=mix(mul(.65,oval(x,y,.02,-.072,.86,.32)),c,'710116' if name=='Ruby' else '390051','MULTIPLY')
  c=mix(mul(.59,oval(x,y,.008,-.46,.76,.12)),c,colors[2],'ADD')
  c=mix(mul(.84,oval(x,y,.0,-.25,.92,.416)),c,'bb0227' if name=='Ruby' else '610071','ADD')
  c=mix(mul(.42,oval(x,y,.0,-.38,.76,.26)),c,'cc0011' if name=='Ruby' else '440072','MULTIPLY')
  c=mix(mul(.69,oval(x,y,.04,.0,1.,.025)),c,'8f000c' if name=='Ruby' else '390044','MULTIPLY')
 if name=='Fuchsia':
  c=mix(mul(.48,oval(x,y,.0,-.017,.83,.291)),c,'410144','MULTIPLY')
 return artglass(c,{'Ruby':'ff2644','Orchid':'a94bf8','Indigo':'525cfa','Fuchsia':'ea5fef'}.get(name,'f66aff'),boost*.834,.18 if name!='Indigo' else .112)
def bridge(side):
 # A single closed surface of revolution through the narrow waist.
 begin('Violet gradient' if side<0 else 'Rose gradient')
 x,y,z=normal()
 gx,gy,gz=worldxyz()
 u=mul(gx,side)
 t=add(.5,mul(y,.5))
 a=ramp(t,[(0,'a4188f'),(.21,'d558cc'),(.51,'f69cf4'),(.75,'fea5fc'),(.93,'ea81e7'),(1,'b53fbd')])
 b=ramp(t,[(0,'49148b'),(.12,'77109e'),(.29,'cb4adc'),(.52,'f08efc'),(.76,'ffb2ff'),(1,'d459f1')] if side<0 else [(0,'b60129'),(.12,'dc1324'),(.29,'fd5e72'),(.52,'ffad9d'),(.76,'ffbea3'),(1,'ee6456')])
 c=mix(ramp(sub(u,.472),[(0,'000000'),(.285,'151515'),(.632,'ffffff')],'EASE'),a,b)
 c=mix(mul(.47,oval(u,y,.6,.07,.45,.96)),c,'ffaaf9','ADD')
 c=mix(oval(u,y,1.644,.541,.067,.09),c,'fff2eb','ADD')
 c=mix(oval(u,y,1.66,-.478,.053,.066),c,'ffe9cc','ADD')
 c=mix(mul(.4,oval(u,y,1.375,-.282,.387,.093)),c,'90155e' if side<0 else 'ff0a16','MULTIPLY')
 m=artglass(c,'fa8aff' if side<0 else 'ffac99',.89,.21)
 def profile(u,v):
  q=curve([(.035,0),(.11,.16),(.45,.243),(.78,.125),(.97,-.029),(1.264,.137),(1.545,.505),(1.92,.568),(2.168,.293),(2.19,0)],u)
  a=-side*2*pi*v
  return (q.x*side,-.216+q.y*cos(a)+.014*q.x,-.486+q.y*sin(a))
 grid('Continuous neck',256,128,profile,m)
def pink():
 setup(2,90)
 studio('pink')
 begin('Aurora   /   reflected colour')
 x,y,z=worldxyz()
 c=ramp(add(.5,mul(y,.163)),[(0,'1a5596'),(.22,'96b8eb'),(.48,'f9e2ea'),(.58,'ffb9e0'),(.76,'b777d0'),(.94,'112450'),(1,'061232')],'EASE')
 for xx,yy,w,h,b in [(2.02,.66,1.57,1.61,'fd5316'),(-1.5,1,2.4,1.12,'d63aff'),(1.55,-1.,2.3,1.39,'ffbb90'),(-1.51,2.2,2.29,.694,'0164be'),(.05,.03,3,.68,'ffe7ff'),(-1.71,-1.59,1.27,1.22,'99bcf7')]:
  c=mix(oval(x,y,xx,yy,w,h),c,b)
 plane('Colour sweep',done(light(c)))
 purple=['210026','72058f','d248ff','ad9dff']
 red=['5e0006','ac0016','fe506d','f59bb8']
 violet=['0b0128','1e064d','12157a','4943bf']
 magenta=['770082','910281','f340f3','ffb4fd']
 pink=['de65fc','eaa1f9','fdd4ff','ffabf2']
 def petal(name,center,a,b,phi,pinch,m):
  def p(u,v):
   t=u*2*pi;v=pi*(v-.5)
   xx=cos(t)*cos(v);yy=sin(t)*cos(v);zz=sin(v)
   if name=='Wing':xx*=1-.43*max(0,-yy)**2
   w=(1-pinch*yy)*a
   px,py=xx*w,yy*b
   return (center[0]+px*cos(phi)-py*sin(phi),center[1]+px*sin(phi)+py*cos(phi),center[2]+zz*w)
  return grid(name,192,104,p,m)
 petal('Indigo  /  crown',(0,1.724,-.132),.8,.825,pi,.049,jewel('Indigo',violet,1.,True))
 for side,pal in [(-1,purple),(1,red)]:
  petal('Wing', (side*.981,.87,.305),.685,.766,side*-.82,-.306,jewel('Ruby' if side>0 else 'Orchid',pal))
  bridge(side)
 petal('Central bead',(0,.307,.031),.562,.652,0,.068,jewel('Fuchsia',magenta,1.,True))
 for side in [-1,1]:
  petal('Reflection  /  wings',(side*.619,-1.048,-.49),.427,.53,side*-1.24,-.1,jewel('Rose',['db45ff','8508cc','cca9f7','fcbaff'],.61))
 for side in [-1,1]:
  petal('Internal reflection',(side*.189,-.145,.535),.168,.245,side*-.68,-.21,jewel('Bounce',['58005a','92068f','fc67dd','ac52de'],.76))
 petal('Reflection  /  droplet',(0,-1.322,.55),.646,1.114,pi,.592,jewel('Glass rose',['7d28a1','e38bf7','fdb0ff','e979ff'],1.))
 camera_configs(2,[(0,.16,4.94),(0,.64,8.05),(0,.16,4.88)])
def ribbon():
 setup(3,90)
 studio('gold')
 begin('Diffuse gold   /   purple sweep')
 X,Y,Z=worldxyz()
 x=add(64,mul(X,32));y=sub(80,mul(Y,32))
 c=ramp(add(.3,add(mul(x,.0029),mul(y,.00292))),[(0,'fff7b0'),(.31,'fff8ac'),(.48,'ead142'),(.72,'b8953c'),(.9,'a97836'),(1,'51417b')],'EASE')
 c=mix(ramp(add(-.66,add(mul(y,.0091),mul(x,.004))),[(0,'000000'),(.31,'939393'),(.65,'ffffff')]),c,'4d4c8b')
 for a,b,w,h,shade,weight in [(10,34,45,49,'ffee38',.49),(83,58,24,31,'4d1d42',.87),(38,86,36,8,'a9560b',.79),(72,105,39,28,'8a2911',.81),(45,128,27,31,'853815',.66),(108,116,37,31,'421688',.93),(11,140,33,49,'aec978',.39),(104,142,55,46,'645a8e',.43),(45,80,12,19,'7c4010',.85)]:
  c=mix(mul(weight,oval(x,y,a,b,w,h)),c,shade)
 c=mix(mul(.54,oval(x,sub(y,mul(.62,x)),66,-6,29,10)),c,'623112')
 c=mix(mul(.69,oval(x,y,64,84,18,15)),c,'6f1903')
 c=mix(mul(.61,oval(x,y,40,105,9,22)),c,'602039')
 c=mix(mul(.54,oval(x,y,83,134,17,11)),c,'512069')
 c=mix(mul(.61,oval(x,sub(y,mul(.55,x)),38,3,15,9)),c,'674426')
 plane('Warm sweep',done(light(c)),depth=-6)
 def band(label,rows,stops,spec=.19,wave=.1,gold='fff83a',highlight=None):
  idx=int(label[:2]);a=[Vector(v[:3]) for v in rows];b=[Vector(v[3:]) for v in rows]
  begin('Amber glass   /   '+label)
  u=node('ShaderNodeAttribute',attribute_name='Across').outputs['Fac']
  t=node('ShaderNodeAttribute',attribute_name='Length').outputs['Fac']
  nx,ny,nz=normal()
  tint=ramp(t,stops,'EASE')
  tint=mix(.44,tint,ramp(u,[(0,'e5af61'),(.07,'bc9237'),(.16,'f7dd71'),(.3,'fffdd0'),(.56,'fffcca'),(.8,'e9b265'),(.96,'ba6b29'),(1,'ffd548')],'EASE'),'MULTIPLY')
  tint=mix(mul(.09,mathn('SINE',add(mul(39,u),mul(t,3)))),tint,'733406','MULTIPLY')
  if highlight:
   for px,py,w,h,colour,gain in highlight:tint=mix(mul(gain*.53,oval(t,u,px,py,w,h)),tint,colour,'ADD')
  line=ramp(u,[(0,'ffffff'),(.019,'ffffff'),(.063,'070707'),(.945,'020202'),(.983,'ffffff'),(1,'ffffff')],'EASE')
  tint=mix(mul(.88,line),tint,gold)
  if idx in [12,10]:
   end=ramp(t,[(0,'ffffff'),(.043,'000000'),(.953,'000000'),(1,'ffffff')],'EASE')
   tint=mix(mul(.79,end),tint,gold)
  if idx==2:
   tint=mix(mul(.98,oval(t,u,.49,.312,.08,.444)),tint,'ffec03','ADD')
   tint=mix(mul(.73,oval(t,u,.43,.86,.056,.272)),tint,'fff344','ADD')
  if idx==4:
   tint=mix(mul(.44,oval(t,u,.56,.16,.37,.155)),tint,'fff965','ADD')
   tint=mix(mul(.82,oval(t,u,.68,.63,.41,.39)),tint,'5a1b00','MULTIPLY')
  if idx==6:
   tint=mix(mul(.86,oval(t,u,.545,.34,.058,.38)),tint,'ffec14','ADD')
  if idx==8:
   tint=mix(mul(.94,oval(t,u,.62,.57,.18,.53)),tint,'ffcb0c','ADD')
  if idx==11:
   # Warm contact shadow at the throat and a continuous return on the inside.
   tint=mix(mul(.55,oval(t,u,.515,.21,.149,.542)),tint,'553638')
   tint=mix(mul(.83,oval(t,u,.137,.65,.035,.59)),tint,'751913','MULTIPLY')
   tint=mix(mul(.94,oval(t,u,.536,.53,.012,1.14)),tint,'ffb814','ADD')
   tint=mix(mul(.34,oval(t,u,.198,.57,.049,.48)),tint,'ffe61c','ADD')
   tint=mix(mul(.62,oval(t,u,.316,.656,.064,.129)),tint,'fff11a','ADD')
  # A thin refracting glass skin and straight-through transmission for the
  # optically flat faces. Richer transmitted gold at oblique angles.
  transmission={4:.098,13:.31,1:.22,2:.346,3:.18,5:.37,6:.48,7:.41,8:.32,9:.28,10:.21,11:.051,12:.082}[idx]
  dye=mix(.24,'fff2ce',tint)
  film=shader(.255,node('ShaderNodeBsdfTransparent',dye).outputs[0],glass(dye,.013,1.465))
  result=shader(mul(transmission,sub(1,mul(.78,line))),light(tint,.969),film)
  result=shader(node('ShaderNodeNewGeometry').outputs['Backfacing'],result,node('ShaderNodeBsdfTransparent','fffaf5').outputs[0])
  mat=done(result)
  depth={4:24,13:-92,1:-64,2:-51,3:-36,5:-23,6:17,7:-8,8:5,9:28,10:-79,11:40,12:55}[idx]
  def profile(t,u):
   # Cut the two swallowtails in intrinsic coordinates.
   cut=(.178 if idx==3 else .138 if idx==8 else 0)*(1-abs(2*u-1))
   v=t+cut*(1-t)**3
   l=curve(a,v);r=curve(b,v)
   p=l.lerp(r,u)
   if idx==11:
    # Closed periodic spline for a complete loop, including both turns.
    def periodic(q):
     f=t*len(q);k=int(f);d=f-k
     A,B,C,D=[q[(k+j)%len(q)] for j in (-1,0,1,2)]
     return (A*((1-d)**3)+B*(3*d**3-6*d*d+4)+C*(-3*d**3+3*d*d+3*d+1)+D*d**3)/6
    p=periodic(a).lerp(periodic(b),u)
    p.y+=(.61*sin(4*pi*u)+.34*sin(7*pi*u))*exp(-((t-.135)/.072)**2)
    p.y+=.69*sin(2.18*pi*u)*exp(-((t-.542)/.082)**2)
    p.z+=1.24*sin(pi*u)+.253*sin(6*pi*u)
    return (p.x-64)/32,(80-p.y)/32,p.z/32
   p.z=depth+.133*p.z+.97*sin(pi*u)+.56*sin(2*pi*t)
   if idx==12:
    p.y+=.84*sin(pi*u)*exp(-((t-.037)/.177)**2)
   if idx in [12,10]:
    p.y+=(.47*sin(5*pi*u)+.28*sin(9*pi*u))*pow(abs(cos(pi*t)),5)
   return (p.x-64)/32,(80-p.y)/32,p.z/32
  np=(len(rows)+1)*28;ns=44
  ob=grid(label,np,ns,profile,mat,True)
  d=ob.data.attributes.new('Length','FLOAT','POINT')
  d.data.foreach_set('value',[j/np for j in range(np+1) for i in range(ns+1)])
  if idx==11:
   # Weld the seam behind the visible fold.
   weld=ob.modifiers.new('Continuous return','WELD');weld.merge_threshold=.00001
  mod=ob.modifiers.new('Glass thickness','SOLIDIFY');mod.thickness=.004
  bevel=ob.modifiers.new('Rolled rim','BEVEL');bevel.width=.0018;bevel.segments=3

 band('01   Long spiral',[(19, -64, -5, 38, -64, 0), (35, -19, -5, 51, -19, 0), (38, 6, -5, 53, 5, 0), (44, 18, -5, 58, 20, 0), (57, 23, -5, 67, 24, 0), (80, 31, -5, 87, 31, 0), (91, 47, -2, 99, 45, 5), (95, 63, 1, 102, 65, 6), (94, 76, 1, 103, 78, 6)],
 [(0,'ffcb21'),(.38,'b76505'),(.45,'bb7908'),(.56,'ffe414'),(.62,'ffff41'),(.69,'ca5500'),(.87,'fcdb51'),(1,'9a3432')],.11,.21)
 band('02   Halo return',[(103, 78, -7, 114, 75, 7), (101, 52, -7, 114, 45, 7), (89, 31, -6, 106, 26, 7), (83, 31, -3, 96, 25, 7), (77, 39, 2, 70, 36, 7), (79, 47, 4, 61, 46, 7), (88, 58, 5, 68, 56, 7), (99, 68, 6, 81, 66, 7), (103, 70, 6, 83, 72, 7)],
 [(0,'7b2851'),(.29,'ba8376'),(.405,'853229'),(.469,'ffc62a'),(.55,'ffdc05'),(.59,'ab4604'),(.61,'fdb412'),(.64,'cc6404'),(.73,'e9980e'),(.86,'9b3a05'),(1,'fb900d')],.122,.29,'ffd93b',[(.58,.52,.067,.27,'fff847',.91)])
 band('03   Amber tail',[(8, 65, -5, 2, 80, 6), (17, 72, -5, 13, 87, 6), (30, 79, -5, 27, 92, 6), (46, 70, -4, 43, 86, 6), (58, 64, -5, 56, 78, 6), (72, 66, -5, 72, 79, 6), (86, 69, -5, 86, 77, 6), (95, 70, -4, 95, 75, 6)],
 [(0,'ba7006'),(.15,'bc6500'),(.27,'ffbf0c'),(.46,'8c3904'),(.72,'a3621a'),(1,'843010')],.09,.13)

 # A narrow gathered band tucks under the rolled edge of the front loop.
 band('04   Knot',[(75.7,66.92,1,75.7,66.98,6),(75.7,65.63,1,75.7,68.35,6),(77.98,64.07,1,78.01,70.2,6),(85,63.8,1,83,73.5,6),(97,65.6,1,97,78.2,6),(108,67.2,1,107,76.6,6),(110,69.2,1,110,74.1,6)],[(0,'b86715'),(.23,'ea9405'),(.41,'ec9512'),(.67,'b13815'),(.82,'a22f11'),(1,'9f4401')],gold='ffe342')
 band('05   Under curl',[(92, 72, -5, 95, 76, 5), (80, 77, -5, 82, 82, 6), (61, 80, -4, 61, 84, 5), (42, 87, -4, 45, 91, 6), (35, 102, -4, 39, 106, 7), (38, 116, -4, 44, 113, 6), (51, 126, -4, 59, 117, 5), (62, 129, -4, 71, 112, 5), (75, 118, -4, 78, 107, 5)],
 [(0,'e88018'),(.22,'8c3910'),(.42,'6a210c'),(.64,'6f1e2c'),(.86,'ce5215'),(1,'742c23')],.09,.17)
 band('06   Upper roll',[(93, 70, -7, 93, 75, 6), (78, 64, -6, 80, 77, 5), (60, 59, -5, 65, 76, 6), (48, 63, -5, 50, 74, 5), (40, 72, -5, 47, 83, 5), (40, 87, -5, 46, 94, 5), (47, 102, -5, 52, 100, 5), (58, 105, -5, 58, 99, 5), (71, 98, -5, 70, 94, 5)],
 [(0,'cc390b'),(.33,'bb812d'),(.39,'965c1f'),(.5,'e69007'),(.59,'fff02b'),(.66,'efab04'),(.8,'872512'),(1,'ff8a02')],.1,.12)
 band('07   Lower coil',[(78, 92, -6, 78, 86, 6), (54, 110, -6, 67, 107, 6), (48, 123, -4, 64, 125, 6), (52, 137, -3, 66, 139, 6), (71, 145, 0, 76, 133, 6), (84, 151, 2, 91, 122, 6), (91, 127, 3, 90, 111, 6)],
 [(0,'ed9f06'),(.29,'ffb706'),(.48,'a03d06'),(.6,'4b1537'),(.89,'82567e'),(1,'4d2280')],.09,.23,'f8ec60')
 band('08   Low streamer',[(35, 148, -6, 31, 155, 5), (28, 139, -6, 21, 141, 5), (26, 124, -5, 21, 124, 5), (32, 112, -4, 33, 115, 6), (48, 105, -5, 49, 108, 6), (64, 103, -5, 65, 106, 6), (80, 101, -5, 82, 104, 6)],
 [(0,'6d2209'),(.11,'a14c0a'),(.25,'ffd113'),(.44,'fff708'),(.67,'ffc21d'),(.91,'983006'),(1,'d67f08')],.09,.07)
 band('09   Fishtail',[(6, 109, -6, 7, 122, 6), (7, 125, -6, 10, 134, 6), (16, 135, -5, 18, 144, 6), (32, 137, -4, 33, 145, 6), (51, 127, -3, 53, 137, 6), (56, 115, -3, 61, 125, 6), (63, 106, -3, 67, 108, 6), (68, 99, -2, 76, 106, 6)],
 [(0,'ef7709'),(.17,'fff529'),(.36,'a74c03'),(.6,'7c2705'),(.78,'b24404'),(1,'ffb818')],.09,.065)
 band('10   Dropped end',[(110, 78, -4, 91, 78, 6), (111, 105, -4, 93, 105, 6), (115, 129, -4, 94, 129, 6), (118, 148, -4, 93, 148, 6)],
 [(0,'8b1a0e'),(.24,'77271a'),(.47,'93335c'),(.61,'eced98'),(.7,'d0f7a1'),(.96,'463578'),(1,'aff6a1')],.085,.29,'f4d853')
 # From the gathered neck, over the crown, down the front of the bow,
 # under the lower bend, and back inside to the same fastening point.
 band('11   Gilded loop',[
 (85,76,35, 104,77,35),
 (81,69,39, 105,71,39),
 (78,68,49, 103,71,49),
 (73,72,56, 99,78,56),
 (67,84,62, 95,90,62),
 (63,101,64, 93,109,64),
 (63,117,60, 93,129,60),
 (64,125,53, 93,136,53),
 (65,122,45, 95,132,45),
 (66,115,38, 101,118,38),
 (70,104,33, 105,100,33),
 (76,92,32, 107,91,32),
 (82,83,32, 106,83,32)],
 [(0,'7d1e16'),(.094,'ffe853'),(.152,'853316'),(.213,'f8d921'),(.317,'eac400'),(.394,'efaa00'),(.48,'b17910'),(.518,'835110'),(.546,'fcbe14'),(.612,'ab410c'),(.797,'801a13'),(.93,'db6805'),(1,'7d1e16')],gold='ffcb31')
 band('12   Right return',[(109, 54, -6, 138, 52, 6), (104, 63, -5, 146, 64, 6), (103, 81, -4, 151, 80, 6), (106, 106, -4, 148, 101, 6), (111, 119, -4, 139, 120, 6)],
 [(0,'ffce19'),(.196,'b05a08'),(.284,'fffa30'),(.46,'ffea17'),(.65,'ffc815'),(.83,'b46914'),(1,'502437')],.065,.47,'ffeb0d',[(.43,.39,.154,.205,'fff000',.51),(.52,.69,.15,.087,'ffe482',.69)])
 band('13   Reverse loop',[(115,64,-3,108,65,4),(141,88,-3,132,77,4),(148,119,-3,118,106,4),(131,133,-3,111,114,4),(106,140,-3,102,115,4),(91,130,-3,90,111,4)],[(0,'883e2c'),(.47,'ae4515'),(.71,'8e3d39'),(1,'592f65')])
 camera_configs(3,[(0,0,16/3)])
def boxmask(x,y,cx,cy,w,h,soft=.08):
 # Soft-edged rectangular studio card
 def cut(t):return mathn('MINIMUM',1,mathn('MAXIMUM',0,t))
 def edge(z,a,b):return cut(mul(sub(1,mathn('ABSOLUTE',mul(sub(z,a),1/b))),1/soft))
 return mul(edge(x,cx,w),edge(y,cy,h))
def optical(tint,shine,ior,backtint='ffffff',reflect=.16):
 # An explicit specular lobe, deterministic transmitted paths and a Cycles
 # glass lobe for secondary reflections of the surrounding objects.
 geo=node('ShaderNodeNewGeometry')
 fres=node('ShaderNodeFresnel',ior).outputs[0]
 front=node('ShaderNodeBsdfRefraction',tint,0,ior).outputs[0]
 back=node('ShaderNodeBsdfRefraction',backtint,0,ior).outputs[0]
 front=shader(mul(.78,fres),front,light(shine))
 if reflect:
  front=shader(reflect,front,glass(tint,.005,ior))
 return shader(geo.outputs['Backfacing'],front,back)
def heart():
 setup(9,90)
 studio('clear')
 begin('Periwinkle backdrop')
 x,y,z=worldxyz()
 c=ramp(add(mul(y,.184),.51),[(0,'557ab4'),(.31,'557ab4'),(.56,'839dca'),(.92,'c9d1eb'),(1,'dbe2f1')],'EASE')
 r=add(sq(mul(add(x,.05),1/.764)),sq(mul(add(y,1.148),1/.286)))
 sh=ramp(r,[(0,'ffffff'),(.895,'ffffff'),(1,'010101')],'EASE')
 c=mix(mul(sh,node("ShaderNodeLightPath").outputs["Is Camera Ray"]),c,ramp(add(.5,mul(x,.64)),[(0,'466cb0'),(.52,'2956a5'),(1,'2657a1')]))
 c=mix(node("ShaderNodeLightPath").outputs["Is Transmission Ray"],c,ramp(add(.5,mul(y,-.078)),[(0,'4b68aa'),(.29,'7085be'),(.52,'97a3c7'),(.83,'b6c1de'),(1,'b0c5ea')]))
 plane('Horizon',done(light(c)),depth=-3.95,scale=120)
 begin('Vermilion   /   polished heart')
 x,y,z=normal()
 c=ramp(mathn('ABSOLUTE',z),[(0,'74000e'),(.42,'92000a'),(.7,'ac0000'),(1,'a90000')],'EASE')
 c=mix(mul(mul(.021,oval(x,y,-.38,.62,.32,.18)),ramp(sub(0,worldxyz()[0]),[(0,"000000"),(.19,"ffffff")])),c,'ffa677','ADD')
 c=mix(mul(mul(.04,oval(x,y,-.36,.64,.172,.085)),ramp(sub(0,worldxyz()[0]),[(0,"000000"),(.19,"ffffff")])),c,'ffe8d3','ADD')
 hm=done(light(c))
 # Both lobes share a single profile and the X axis of the enclosing
 # sphere. Parallel tangents at the notch, the crown and the rounded tip.
 control=[[(0,.206),(.009,.206),(.081,.327),(.182,.327)],
          [(.182,.327),(.284,.327),(.358,.246),(.358,.137)],
          [(.358,.137),(.358,.004),(.262,-.114),(.153,-.212)],
          [(.153,-.212),(.091,-.267),(.031,-.311),(0,-.311)]]
 center=.013
 def icon(t,u):
  k=t*8
  if k>4:k=8-k
  j=min(3,int(k));s=k-j
  a,b,c,d=[Vector(v) for v in control[j]]
  v=(1-s)**3*a+3*(1-s)**2*s*b+3*(1-s)*s*s*c+s**3*d
  phi=(.5-u)*pi; radius=cos(phi)
  # Flatten the inset near the poles, rounding the edge with an elliptic roll.
  radius=radius*(1+.38*(1-radius))
  return (center+(1 if t<=.5 else -1)*radius*v.x,.082+radius*v.y,.165*sin(phi)-.008)
 h=grid('Heart   /   mirrored lobes',512,128,icon,hm)
 begin('Blue optical glass   /   IOR 1.47')
 nx,ny,nz=normal()
 r=add(sq(nx),sq(ny))
 # A large overhead light and two side cards follow the curvature of the ball.
 # Use the reflected ray for the thin strip lights at grazing angles.
 rx,ry,rz=mul(mul(2,nz),nx),mul(mul(2,nz),ny),sub(mul(2,sq(nz)),1)
 top=add(sq(mul(add(nx,.018),1/.714)),sq(mul(sub(ny,.369),1/.501)))
 key=mul(ramp(top,[(.64,'ffffff'),(.95,'efefef'),(1,'000000')]),ramp(ny,[(.049,'000000'),(.48,'747474'),(.84,'ffffff')],'EASE'))
 tint=ramp(r,[(0,'fffdff'),(.30,'fcf6ff'),(.54,'c7daff'),(.76,'83a5e8'),(.94,'365598'),(1,'253c78')],'EASE')
 lower=ramp(sub(.6,ny),[(.31,'000000'),(.74,'ffffff')],'EASE')
 tint=mix(mul(.68,lower),tint,'cceaff')
 tint=mix(mul(.52,oval(r,r,.936,.936,.094,.094)),tint,'344e8a','MULTIPLY')
 refl=ramp(add(.5,mul(ny,.5)),[(0,'8aa4e4'),(.24,'497abf'),(.5,'3a67b0'),(1,'415d9d')])
 refl=mix(mul(.78,oval(nx,ny,0,-.17,.55,.51)),refl,'322b46','MULTIPLY')
 refl=mix(key,refl,(15.9,15.4,15.9,1),'ADD')
 refl=mix(oval(nx,ny,.43,.652,.035,.042),refl,(7.,7.7,8.4,1),'ADD')
 refl=mix(oval(rx,ry,-.89,.43,.084,.217),refl,(1.,1.58,2.2,1),'ADD')
 refl=mix(oval(rx,ry,.937,.294,.039,.258),refl,(1.5,2.3,2.4,1),'ADD')
 def crescent(rad,w,x,y,sx,sy):
  return mul(oval(r,r,rad,rad,w,w),oval(nx,ny,x,y,sx,sy))
 refl=mix(crescent(.83,.097,.36,-.82,.54,.23),refl,(1.63,2.29,3.57,1),'ADD')
 refl=mix(crescent(.898,.018,.48,-.84,.24,.18),refl,(2.2,3.,4.1,1),'ADD')
 refl=mix(crescent(.91,.038,-.846,.27,.29,.43),refl,(1.4,2.1,3.6,1),'ADD')
 refl=mix(crescent(.975,.021,.829,.45,.29,.48),refl,(.87,1.16,1.9,1),'ADD')
 refl=mix(crescent(.984,.025,-.47,-.84,.4,.31),refl,(.51,.76,1.21,1),'ADD')
 # Light scattered by the red inclusion just behind the front face.
 refl=mix(oval(nx,ny,0,-.166,.481,.425),refl,(.84,.075,.125,1),'ADD')
 geo=node('ShaderNodeNewGeometry')
 fres=node('ShaderNodeFresnel',1.47).outputs[0]
 # Micro-frost on the inner part of the transmitted field. The outer rim
 # and all front reflections stay optically polished.
 rough=ramp(r,[(0,'696969'),(.23,'717171'),(.33,'606060'),(.51,'000000')],'EASE')
 front=node('ShaderNodeBsdfRefraction',tint,rough,1.47).outputs[0]
 back=node('ShaderNodeBsdfRefraction','faf5ff',0,1.47).outputs[0]
 front=shader(mul(.83,fres),front,light(refl))
 front=shader(.056,front,glass(tint,.035,1.47))
 mat=done(shader(geo.outputs['Backfacing'],front,back))
 sphere('Floating sphere',(center,.206,0),1.074,mat)
 camera_configs(9,[(0,0,4.64)])

def beam():
 setup(5,90)
 sc.cycles.transparent_max_bounces=72
 sc.cycles.samples=6 if pct==100 else 3
 begin('Light core')
 x,y,z=worldxyz()
 r=mathn('SQRT',add(sq(x),sq(y)))
 colr=ramp(mul(r,.25),[(0,'fcffff'),(.019,'2381a1'),(.051,'07518d'),(.138,'024d9d'),(.29,'0d3959'),(.53,'102a3f'),(.9,'020f1a'),(1,'010714')])
 plane('Cyan vanishing point',done(light(colr)))
 def mkmat(name,rgb,power,edge):
  begin(name)
  u=node('ShaderNodeAttribute',attribute_name='Across').outputs['Fac']
  fac=mathn('MAXIMUM',0,mathn('SINE',mul(pi,u)))
  fac=mul(powr(fac,edge),node('ShaderNodeAttribute',attribute_name='Flux').outputs['Fac'])
  return done(node('ShaderNodeAddShader',light(rgb,mul(power,fac)),node('ShaderNodeBsdfTransparent','ffffff').outputs[0]).outputs[0])
 def glow(name,c,p):
  begin(name)
  x,y,z=node('ShaderNodeSeparateXYZ',node('ShaderNodeTexCoord').outputs['Generated']).outputs
  a=add(sq(sub(x,.5)),sq(sub(y,.5)))
  f=mul(p,mathn('MAXIMUM',0,sub(mathn('EXPONENT',mul(-9,a)),.1065)))
  return done(node('ShaderNodeAddShader',light(c,f),node('ShaderNodeBsdfTransparent','ffffff').outputs[0]).outputs[0])
 def beamset(name,m,count,wd,bias):
  verts=[];faces=[];val=[];strength=[]
  for i in range(count):
   a=random.random()*pi*2
   q=Vector((cos(a),sin(a),0));s=Vector((-sin(a),cos(a),0))
   st=10**random.uniform(-1.25,.38);end=st*(random.uniform(1.2,4.7) if bias else random.uniform(1.07,1.7))
   if i%5==0:end*=2.2
   w=random.uniform(.32,1.46)*wd
   for a1,b1,wide in [(st,0,.27),(st+(end-st)*.084,.75,.93),(st+(end-st)*.32,1,1),(st+(end-st)*.8,.71,1),(end,.0,1)]:
    base=len(verts)
    for a2 in [-1,1]:
     verts.append(q*a1+s*(w*min(a1,2.6)*a2*wide)+Vector((0,0,i/count*3+st*.45)))
     val.append((a2+1)/2);strength.append(b1*(.43+.43*min(1.,st/.43)))
    if a1!=st:faces.append((base-2,base,base+1,base-1))
  o=mesh(name,verts,faces,m,False)
  at=o.data.attributes.new('Across','FLOAT','POINT');at.data.foreach_set('value',val)
  o.data.attributes.new('Flux','FLOAT','POINT').data.foreach_set('value',strength)
 beamset('Particles  /  shafts',mkmat('Azure','369fed',.177,1.6),1180,.012,1)
 beamset('Particles  /  glints',mkmat('Ice','7dcaff',.44,2.2),590,.008,0)
 beamset('Particles  /  radial mist',mkmat('Haze','379bf7',.061,2.1),431,.059,1)
 beamset('Particles  /  luminous trails',mkmat('Sapphire','48bfff',.29,2),285,.032,1)
 for j,c in enumerate(['4c97ff','7bc6ff','31cfff']):
  m=glow('Orb '+str(j),c,[.15,.15,.24][j])
  for i in range(77):
   a=random.uniform(0,pi*2);d=10**random.uniform(-1.44,.57);w=random.uniform(.035,.14)*min(1.4,d+.245)
   h=w*random.uniform(1.,1.9);x=d*cos(a);y=d*sin(a)
   mesh('Pulse',[(x+cos(a)*h*u-sin(a)*w*v,y+sin(a)*h*u+cos(a)*w*v,5+i*.001+j*.11) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(0,1,2,3)],m,False)
 # Aligned glints, measured row by row on a 6x enlargement of 128x160.
 # Radius is measured separately from the size of the light on the rim.
 guides=[
 [(115,46,25),(268,37,25),(431,26,24),(589,13,23)],
 [(59,202,28),(207,207,24),(358,193,34),(502,182,30),(653,165,27)],
 [(26,347,26),(164,344,33),(313,320,29),(448,315,31),(578,312,24),(719,301,24)],
 [(124,453,35),(260,442,22),(498,429,24),(628,427,32)],
 [(73,567,27),(209,553,25),(334,531,28),(425,535,29),(554,542,27),(687,528,25)],
 [(32,657,21),(154,655,25),(267,639,23),(382,624,26),(493,625,24),(612,622,23),(731,617,24)],
 [(112,747,22),(225,736,23),(336,724,27),(445,721,23),(558,719,24),(677,714,21)],
 [(68,827,18),(177,821,21),(287,814,22),(392,807,24),(501,802,23),(605,802,22),(718,793,22)],
 [(31,906,17),(138,906,18),(238,893,20),(347,893,20),(452,884,20),(551,880,18),(660,872,20),(756,872,19)]]
 sets=[[] for j in range(4)]
 for row,guide in enumerate(guides):
  for xx,yy,rr in guide:
   a=Vector((xx-366,444-yy))
   a+=a.normalized()*(rr*.854)
   group=2 if rr>=28 else 0 if row in [7,8] else 1
   sets[group].append((a.x*.004756,a.y*.004756,rr*.004756))
 # Maintain the stagger and perspective above, below, and beside the crop.
 rnd=random.Random(562)
 for row in range(-4,15):
  y=(28+row*172 if row<0 else (900+(row-8)*74 if row>8 else sum(p[1] for p in guides[row])/len(guides[row])))
  step=157 if row<0 else max(97,155-row*7)
  for column in range(-9,10):
   x=366+(column+.42*(row%2))*step
   if -50<x<811 and -61<y<953:continue
   if -549<x<1320 and -438<y<1398:
    sets[0].append(((x-366)*.004756,(444-y+.062*(x-366))*.004756,rnd.uniform(.073,.12)))
 # The smaller beads surround the optical centre in a repeating lattice.
 for family,(dist,rad,count) in enumerate([(.113,.024,10),(.218,.039,13),(.357,.047,16),(.506,.056,18),(.686,.068,21)]):
  for k in range(count):
   theta=(k+.17+family*.45)*2*pi/count
   x,y=dist*cos(theta)*1.14-.043,dist*sin(theta)+.026
   if any(math.hypot(x-a,y-b)<rad+c+.015 for batch in sets for a,b,c in batch):continue
   sets[3 if family<3 else 2].append((x,y,rad*rnd.uniform(.89,1.13)))
 # Broad luminous rays meet at the same centre, behind the refracting glass.
 def shaft(a,angle,w,d,m):
  q=Vector((cos(angle),sin(angle),0));s=Vector((-sin(angle),cos(angle),0))
  v=[];f=[];e=[]
  for n,(scale,amp) in enumerate([(.04,.14),(.25,.86),(.72,1),(.91,.82),(1.,0)]):
   pos=q*(scale*d)+Vector((0,0,4+a*.003))
   for sign in (-1,1):
    v.append(pos+sign*s*w*(.29+.71*scale));e.append(amp)
   if n:f.append((2*n-2,2*n,2*n+1,2*n-1))
  o=mesh('Particles  /  light fan',v,f,m,False)
  o.data.attributes.new('Across','FLOAT','POINT').data.foreach_set('value',[0,1]*5)
  o.data.attributes.new('Flux','FLOAT','POINT').data.foreach_set('value',e)
 rods=[mkmat('Stray light   /   '+str(j),c,p,edge) for j,(c,p,edge) in enumerate([('4da0ff',.46,1.6),('64d7ff',.71,1.85),('57ffff',1.06,2.3)])]
 for k,(a,d,w) in enumerate([(2.4,1.45,.148),(1.75,1.26,.071),(1.99,2.89,.066),(1.188,2.1,.092),(.646,2.02,.055),(.065,.983,.071),(3.167,1.87,.095),(3.44,1.35,.067),(4.26,2.5,.092),(5.29,2.06,.089),(5.67,2.74,.079),(4.97,1.33,.037)]):
  shaft(k,a,w,d,rods[2 if k in (5,6) else k%2])
 for j in range(4):
  begin('Crystal   /   layer '+str(j+1))
  nx,ny,nz=normal()
  x,y,z=worldxyz()
  cx,cy,cz=node('ShaderNodeSeparateXYZ',node('ShaderNodeObjectInfo').outputs['Location']).outputs
  radius=mathn('SQRT',add(.000001,add(sq(cx),sq(cy))))
  dot=mathn('DIVIDE',add(mul(cx,nx),mul(cy,ny)),radius)
  across=mathn('DIVIDE',sub(mul(cy,nx),mul(cx,ny)),radius)
  c=ramp(add(.5,mul(dot,.5)),[(0,'e6ffff'),(.082,'a0eaff'),(.24,'78caff'),(.55,'5289c4'),(.91,'415582'),(1,'68e4ff')],'EASE')
  strength=[.098,.146,.246,.54][j]
  intensity=mul(strength,add(.63,mul(.37,nz)))
  arc=mathn('MAXIMUM',0,sub(0,dot))
  rim=mul(arc,oval(nz,across,.436,.0,.172,.46))
  pin=mul(arc,oval(nz,across,.387,-.128,.092,.235))
  counter=mul(mathn('MAXIMUM',0,dot),oval(nz,across,.28,.2,.099,.548))
  gleam=add(mul(rim,[.61,.83,.99,.77][j]),add(mul(pin,[1.14,1.29,1.47,.56][j]),mul(.24,counter)))
  # Refract across both sphere interfaces. Unscattered light preserves
  # the direction of the rays that pass through the field of particles.
  trans=node('ShaderNodeBsdfTransparent','e8f5ff').outputs[0]
  tint=node('ShaderNodeBsdfRefraction','d1eeff',0,1.458).outputs[0]
  optic=shader([.154,.184,.219,.31][j],trans,tint)
  reflected=node('ShaderNodeAddShader',light(c,intensity),light('adf9ff',gleam)).outputs[0]
  front=node('ShaderNodeAddShader',reflected,optic).outputs[0]
  back=shader(.129,node('ShaderNodeBsdfTransparent','ffffff').outputs[0],tint)
  mat=done(shader(node('ShaderNodeNewGeometry').outputs['Backfacing'],front,back))
  items=sets[j]
  for k,(x,y,r) in enumerate(items):
   bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=r,location=(x,y,6+j*.92+k*.002+(k%5)*.152))
   o=bpy.context.object;o.name='Crystal   /   flare %d.%02d'%(j,k);o.data.materials.append(mat)
   for p in o.data.polygons:p.use_smooth=True
 # Diffraction and diffuse flare centred on the same point as all rays.
 def spot(x,y,r,material,depth):
  mesh('Pulse  /  flare',[(x+r*u,y+r*v,depth) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(0,1,2,3)],material,False)
 spot(-.1,.076,1.29,glow('Blue scatter','0083ff',.51),11.45)
 spot(-.06,.145,.99,glow('Cyan scatter','22eaff',.37),11.47)
 spot(.014,-.002,.336,glow('Luminous centre','36fff8',.44),11.51)
 spot(.043,.031,.123,glow('Hot core','fff9c9',.81),11.63)
 spark=glow('Star points','fffde9',1.18)
 for i,(x,y,s) in enumerate([(0,0,.067),(.069,-.031,.038),(-.16,-.066,.037),(.114,-.13,.033),(-.08,.127,.032),(-.03,-.16,.044),(-.044,.062,.048)]):
  spot(x,y,s,spark,12+i*.02)

 # Soft flare recorded by the camera just beyond the brightest arcs.
 edgeglow=glow('Backlit rims','a6f8ff',.182)
 for j,batch in enumerate(sets):
  for k,(x,y,r) in enumerate(batch):
   d=math.hypot(x,y)
   spot(x*(1-.883*r/d),y*(1-.883*r/d),r*.55,edgeglow,12.17+j*.021+.0001*k)
 # Diffuse light returned from the inner row of beads.
 bloom=glow('Bead halos','70edff',.555)
 for i,(dx,dy,r) in enumerate([(-.237,-.535,.202),(.385,-.454,.19),(-.23,.61,.152),(.426,.67,.23),(-.82,.146,.146),(.813,.067,.159)]):
  spot(dx,dy,r,bloom,12.3+i*.002)
 glint=glow('Reflected sparks','76c5ff',.746)
 for j in range(43):
  theta=random.uniform(0,pi*2);r=random.uniform(.06,.42)
  spot(cos(theta)*r,sin(theta)*r,random.uniform(.026,.068),glint,12.46+.001*j)
 camera_configs(5,[(.088,-.171,4.87),(-.012,.48,6.71),(-.22,.14,4.82)])
if __name__=='__main__' and '4' in args[2]:blue()
if __name__=='__main__' and '1' in args[2]:life()
if __name__=='__main__' and '2' in args[2]:pink()
if __name__=='__main__' and '3' in args[2]:ribbon()
if __name__=='__main__' and '9' in args[2]:heart()
if __name__=='__main__' and '5' in args[2]:beam()
