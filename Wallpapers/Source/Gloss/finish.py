"""Create soft finishes from the unaltered 04 Blue Pattern base in Blender 5.2.
Usage: blender -b --factory-startup -P finish.py -- BASE.blend OUTDIR 40 EFG
"""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector
# sheen, fine edge, softbox, broad fill, width of the falloff
settings={'E':(.123,.07,.007,.009,.112),
          'F':(.01,.505,.009,.006,.059),
          'G':(.033,.121,.336,.023,.102)}
def coat(code):
 if any(s.get('K320i finish') for s in bpy.data.scenes):
  raise ValueError("Use the uncoated scene from Archive/Blue-before-F")
 mat=next(m for m in bpy.data.materials if m.name.startswith('Aqua glass'))
 host=mat.node_tree
 em=next(n for n in host.nodes if n.bl_idname=='ShaderNodeEmission')
 src=em.inputs[0].links[0].from_socket
 tree=bpy.data.node_groups.new('Satin finish   /   '+code,'ShaderNodeTree')
 tree.interface.new_socket(name='Base',in_out='INPUT',socket_type='NodeSocketColor')
 props=['Silk','Lobe','Softbox','Fill','Lobe width']
 for k,d in zip(props,settings[code]):
  sk=tree.interface.new_socket(name=k,in_out='INPUT',socket_type='NodeSocketFloat')
  sk.min_value=.001 if k=='Lobe width' else 0
  sk.max_value=.5 if k=='Lobe width' else 1
  sk.default_value=d
 tree.interface.new_socket(name='Coated',in_out='OUTPUT',socket_type='NodeSocketColor')
 def wire(a,b):
  if isinstance(b,bpy.types.NodeSocket):tree.links.new(b,a)
  else:a.default_value=b
 def op(t,*items,**kw):
  n=tree.nodes.new(t)
  for k,v in kw.items():setattr(n,k,v)
  for i,item in enumerate(items):
   if item is not None:wire(n.inputs[i],item)
  return n
 def mathn(m,x,y=None):return op('ShaderNodeMath',x,y,operation=m).outputs[0]
 def plus(a,b):return mathn('ADD',a,b)
 def sub(a,b):return mathn('SUBTRACT',a,b)
 def times(a,b):return mathn('MULTIPLY',a,b)
 def sq(a):return times(a,a)
 def gauss(x,mu,w):
  return mathn('EXPONENT',times(-1,sq(mathn('DIVIDE',sub(x,mu),w))))
 def addlight(c,gain,hue):return op('ShaderNodeMixRGB',gain,c,hue,blend_type='ADD').outputs[0]
 def att(key):return op('ShaderNodeAttribute',attribute_name=key).outputs['Fac']
 ins=op('NodeGroupInput').outputs
 basecolour,silk,lobe,box,fill,width=[ins[i] for i in range(6)]
 dx,dy,r=[att(i) for i in ['East','South','Across']]
 geom=op('ShaderNodeNewGeometry')
 x,v,w=op('ShaderNodeSeparateXYZ',geom.outputs['Position']).outputs
 angle=math.radians(43)
 y=plus(times(v,math.sin(angle)),times(w,math.cos(angle)))
 fx=sub(x,times(.327,y))
 # Align the highlight with the long diagonal source in the original.
 stripe=gauss(fx,-.086,1.19)
 left=times(gauss(fx,-.87,.46),gauss(y,.21,2.9))
 right=times(gauss(fx,1.20,.54),gauss(y,-.67,2.69))
 exposure=plus(.18,plus(times(.45,stripe),plus(times(.89,left),times(.62,right))))
 slope=plus(dy,times(dx,.405))
 ortho=sub(dx,times(dy,.405))
 # The polished face catches a soft, curved reflection. Its width varies
 # with the local surface slope as the dome rolls away from the camera.
 rim=gauss(r,plus(.556,times(.026,dx)),width)
 lip=times(gauss(slope,.784,.46),gauss(ortho,.16,.84))
 rim=times(times(rim,lip),exposure)
 edge=times(times(gauss(dx,-.788,.144),gauss(dy,.089,.558)),right)
 edge=plus(edge,times(times(gauss(dx,.69,.195),gauss(dy,.412,.438)),left))
 gloss=times(lobe,plus(times(1.04,rim),times(.53,edge)))
 # Broad light at grazing incidence, with a subtle cool pearlescent return.
 broad=times(gauss(r,.51,.208),gauss(slope,.612,.62))
 satin=times(silk,times(broad,plus(.22,times(.71,exposure))))
 side=times(times(gauss(fx,.53,1.27),gauss(y,-.47,2.68)),gauss(r,.34,.359))
 lift=times(fill,plus(side,times(.47,stripe)))
 # A rectangular studio strip reflected by the curved surface normals.
 # Normals are shared across the three cameras, preserving the same highlight.
 ref=op('ShaderNodeTexCoord').outputs['Reflection']
 def proj(direction):
  return op('ShaderNodeVectorMath',ref,direction,operation='DOT_PRODUCT').outputs['Value']
 east=Vector((1,0,0))
 up=Vector((0,math.sin(angle),math.cos(angle)))
 eye=Vector((0,-math.cos(angle),math.sin(angle)))
 tangent=(east+.34*up).normalized()

 horiz=plus(proj(tangent),times(.086,x))
 vert=plus(proj(eye),times(.052,y))
 softbox=times(gauss(horiz,-.12,.37),gauss(vert,-.091,.097))
 softbox=times(softbox,times(gauss(r,.294,.45),plus(.22,times(.82,exposure))))
 sheen=times(box,softbox)
 c=addlight(basecolour,lift,(.42,.94,1.0,1))
 c=addlight(c,plus(satin,sheen),(.66,.965,.94,1))
 c=addlight(c,gloss,(1.,1.,.98,1))
 final=op('NodeGroupOutput',c)
 # Keep the mixing controls accessible in the outer material graph.
 depth={};occupied={}
 def place(n,d):
  if d<=depth.get(n,-1):return
  depth[n]=d
  for pin in n.inputs:
   for link in pin.links:place(link.from_node,d+1)
 place(final,0)
 for n,d in depth.items():
  n.location=(350-d*245,-occupied.get(d,0))
  occupied[d]=occupied.get(d,0)+(470 if n.type in ('GROUP_INPUT','NEW_GEOMETRY','TEX_COORD') else 310)
 coat=host.nodes.new('ShaderNodeGroup')
 coat.node_tree=tree
 coat.label='Soft gloss   /   '+code;coat.width=215
 origin=em.location.x
 for n in host.nodes:
  if n!=coat and n.location.x>=origin:n.location.x+=345
 coat.location=(origin,em.location.y)
 host.links.new(src,coat.inputs[0]);host.links.new(coat.outputs[0],em.inputs[0])
 for n in host.nodes:n.select=n==coat
 host.nodes.active=coat
 for s in bpy.data.scenes:s['K320i finish']=code
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 base=Path(args[0]).resolve()
 out=Path(args[1]).resolve()
 pct=int(args[2])
 for code in args[3]:
  bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False)
  bpy.context.preferences.filepaths.save_version=0
  coat(code)
  target=out/code
  target.mkdir(exist_ok=True,parents=True)
  portrait=next(s for s in bpy.data.scenes if s.render.resolution_x==3600)
  if pct>=40 or pct==0:bpy.ops.wm.save_as_mainfile(filepath=str(target/f'04-{code} Blue Pattern.blend'),compress=True)
  if pct==0:continue
  portrait.render.resolution_percentage=pct
  if pct<30:portrait.cycles.samples=7
  portrait.render.filepath=str(target/'04-3x4.png')
  bpy.ops.render.render(scene=portrait.name,write_still=True)
  print('READY',code,flush=True)
