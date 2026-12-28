"""Read-only validation and optional neutral material renders for all K320i files."""
import bpy, json, sys
from mathutils import Vector
from pathlib import Path
project=Path(__file__).resolve().parents[2]
files=sorted((project/'Source'/'Blender').glob('*.blend'))
check=project/'Previews'/'Review'
check.mkdir(parents=True,exist_ok=True)
formats={3600:4800,2640:5736,5120:2880}
report=[]
def clay_render(s,k):
    # Material changes live for one test render only. Opening the next file discards them.
    bpy.context.window.scene=s
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=6
    s.cycles.max_bounces=2
    s.cycles.transparent_max_bounces=8
    s.cycles.use_adaptive_sampling=False
    s.cycles.use_denoising=False
    s.render.resolution_percentage=100
    s.render.resolution_x=390
    s.render.resolution_y=520
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_depth='8'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=50
    s.render.filepath=str(check/('Clay-'+k+'.png'))
    s.render.film_transparent=False
    s.render.use_compositing=False
    w=bpy.data.worlds.new('Review • white studio')
    w.color=(.19,.21,.25)
    s.world=w
    def clay(name,tint,transparency=0):
        m=bpy.data.materials.new(name)
        m.use_nodes=True
        t=m.node_tree
        t.nodes.clear()
        g=t.nodes.new('ShaderNodeNewGeometry')
        def dot(vec):
            d=t.nodes.new('ShaderNodeVectorMath')
            d.operation='DOT_PRODUCT'
            t.links.new(g.outputs['Normal'],d.inputs[0])
            d.inputs[1].default_value=vec
            return d.outputs['Value']
        key=t.nodes.new('ShaderNodeMath'); key.operation='MULTIPLY_ADD'
        t.links.new(dot((-.55,-.125,.80) if k=='01' else (-.55,.51,.655)),key.inputs[0])
        key.inputs[1].default_value=.62
        key.inputs[2].default_value=.42
        ao=t.nodes.new('ShaderNodeAmbientOcclusion')
        ao.samples=4
        ao.inputs['Distance'].default_value=.28
        ao.inputs['Color'].default_value=(*tint,1.)
        em=t.nodes.new('ShaderNodeEmission')
        t.links.new(ao.outputs[0],em.inputs[0])
        t.links.new(key.outputs[0],em.inputs[1])
        endpoint=em.outputs[0]
        if transparency:
            mix=t.nodes.new('ShaderNodeMixShader')
            mix.inputs[0].default_value=transparency
            tr=t.nodes.new('ShaderNodeBsdfTransparent')
            t.links.new(em.outputs[0],mix.inputs[1])
            t.links.new(tr.outputs[0],mix.inputs[2])
            endpoint=mix.outputs[0]
        t.links.new(endpoint,t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
        return m
    neutral=clay('Porcelain',(.74,.77,.80))
    dark=clay('Graphite',(.21,.24,.29))
    translucent=clay('Shell',(.77,.81,.87),.52)
    gray=clay('Ink',(.36,.39,.43))
    for ob in list(s.objects):
        if ob.type not in ['MESH','CURVE','SURFACE']:continue
        name=ob.name
        mat=neutral
        if name.startswith(('Ground','Horizon','Warm sweep','Colour sweep','Фон','Cyan vanishing')):mat=dark
        elif name.startswith(('Crystal','Floating sphere')):mat=translucent
        elif name.startswith(('Trace','PCB','Main bus','Contact','Heart','Embedded','Core')):mat=gray
        elif name.startswith(('Pulse','Particles')):mat=translucent
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    bpy.ops.render.render(scene=s.name,write_still=True)
def inspect_ribbons():
    from mathutils.bvhtree import BVHTree
    scene=next(s for s in bpy.data.scenes if s.render.resolution_x==3600)
    bpy.context.window.scene=scene
    deps=bpy.context.evaluated_depsgraph_get()
    parts=[]
    contacts=[]
    for ob in scene.objects:
        if ob.type!='MESH' or not ob.name[:2].isdigit(): continue
        # All surfaces are built in world coordinates. Use the evaluated mesh,
        # including the thickness, bevel and weld modifiers.
        obj=ob.evaluated_get(deps)
        surface=obj.to_mesh()
        try:
            verts=[obj.matrix_world @ v.co for v in surface.vertices]
            faces=[tuple(p.vertices) for p in surface.polygons]
            tree=BVHTree.FromPolygons(verts,faces)
        finally:
            obj.to_mesh_clear()
        for name,prior in parts:
            if tree.overlap(prior):contacts.append((name,ob.name))
        parts.append((ob.name,tree))
    assert len(parts)==13, len(parts)
    assert not contacts,contacts
    pairs=len(parts)*(len(parts)-1)//2
    print('Ribbon Threads:',pairs,'pairs, no intersections between different ribbons',flush=True)
    return dict(parts=len(parts),pairs=pairs,intersections=contacts)
def inspect_heart(scene):
    obj=next(o for o in scene.objects if o.name.startswith('Heart'))
    orb=next(o for o in scene.objects if o.name.startswith('Floating sphere'))
    xx=[(obj.matrix_world @ v.co).x for v in obj.data.vertices]
    x=(max(xx)+min(xx))*.5
    error=abs(x-orb.matrix_world.translation.x)
    assert error<1e-6,error
    return dict(centreX=round(x,6),sphereCentreX=round(orb.matrix_world.translation.x,6),
                width=round(max(xx)-min(xx),6))
def inspect_life(scene):
    import math
    items=scene.objects
    front,back=items['Crystal 01'],items['Crystal 03']
    fold=[obj for obj in items if obj.name.startswith('Rear inlay')]
    assert len(fold)==9
    clearance=back.dimensions.x/2-max((o.matrix_world @ v.co-back.location).length for o in fold for v in o.data.vertices)
    assert clearance>0
    # Invert Snell's law to measure the visible copper widths in the
    # camera plane instead of comparing their lengths on the curving leaf.
    R=front.dimensions.x/2
    px=4800/scene.camera.data.ortho_scale/(3600/128)
    view=scene.camera.matrix_world.to_3x3().transposed()
    def project(o,i):
        x,y,q=view @ (o.matrix_world @ o.data.vertices[i].co-front.location)/R
        m=math.hypot(x,y)
        lo,hi=0.,1.
        for step in range(25):
            r=(lo+hi)*.5
            z=math.sqrt(1-r*r)
            a=z-math.sqrt(1.485**2-r*r)
            if r*(1-a*q)/(1-a*z)<m:lo=r
            else:hi=r
        return Vector((x,y))*(R*px*(lo+hi)/2/m)
    bus=items['Main bus  /  raised ridge']
    start=project(bus,1)
    axis=(project(bus,-2)-start).normalized()
    offsets=[];widths=[];angles=[];pads=[]
    traces=[o for o in items if o.name.startswith('PCB  /  trace ')]
    assert len(traces)==42==len([o for o in items if o.name.startswith('Contact  /  ')])
    for o in traces:
        pad=items['Contact  /  '+o.name[-3:]]
        assert pad.data.materials[0]==o.data.materials[0]
        root=project(o,1)
        v=project(o,13)-root
        angles.append(math.degrees(v.angle(-axis)))
        offsets.append(abs((root-start).cross(axis)))
        tip=project(o,-2)
        assert (project(pad,0)-tip).length<.001
        pads.extend((project(pad,k)-tip).length for k in range(5,len(pad.data.vertices),6))
        widths.extend((project(o,k+2)-project(o,k)).length for k in range(0,len(o.data.vertices),3))
    print('Digital Life',len(traces),min(widths),max(widths),min(angles),max(angles),max(offsets),min(pads),max(pads),clearance,flush=True)
    assert max(offsets)<.001 and max(abs(a-45) for a in angles)<.005
    assert max(abs(v-.707) for v in widths)<.001 and max(abs(v-.682) for v in pads)<.001
    return dict(traces=len(traces),contacts=len(traces),angleDegrees=45,widthPx=.707,
                padRadiusPx=.682,stemDeviationPx=round(max(offsets),5),
                rearFilaments=len(fold),rearClearance=round(clearance,5))
def inspect_blue(scene):
    bed=[o for o in scene.objects if o.name.startswith('Pressed foil')]
    caps=[o for o in scene.objects if o.name.startswith('Glass lens')]
    assert len(caps)==len(bed)>50
    # The foil borders meet in space. Compare every vertex on each shared seam.
    byindex={tuple(int(i) for i in o.name.split('/')[-1].split('·')):o for o in bed}
    pairs=0
    for (j,i),o in byindex.items():
        n=round(len(o.data.vertices)**.5)
        for coord,last,step in [((j+1,i),n-1,n),((j,i+1),n*(n-1),1)]:
            adj=byindex.get(coord)
            if adj is None:continue
            for k in range(n):
                a=o.data.vertices[last+k*step].co
                b=adj.data.vertices[k*step].co
                assert (a-b).length<1e-5
            pairs+=1
    return dict(lenses=len(caps),tiles=len(bed),matchedBorders=pairs)
assert len(files)==7
for f in files:
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False)
    key=f.stem[:2]
    sc=list(bpy.data.scenes)
    assert len(sc)==3
    assert {s.render.resolution_x:s.render.resolution_y for s in sc}==formats
    assert all(s.cycles.device=='CPU' and s.render.resolution_percentage==100 and s.render.engine=='CYCLES' for s in sc)
    assert len({s.camera.name for s in sc if s.camera and s.camera.name in s.objects})==3
    assert not any('Projection mix' in group.name for group in bpy.data.node_groups)
    images=[img for img in bpy.data.images if img.type=='IMAGE' and img.source=='FILE']
    assert all(img.packed_file and img.size[0] for img in images)
    assert key=='15' or not images
    assert not any('K320i   /   restored' in img.name for img in images)
    s=next(sc for sc in sc if sc.render.resolution_x==3600)
    obj=[o for o in s.objects if o.type in ('MESH','CURVE') and not o.hide_render]
    assert obj
    report.append(dict(file=f.name,scenes=[dict(name=v.name,device=v.cycles.device,width=v.render.resolution_x,height=v.render.resolution_y,samples=v.cycles.samples) for v in sc],objects=len(obj),polygons=sum(len(o.data.polygons) for o in obj if o.type=='MESH'),materials=len(bpy.data.materials),packed=[i.name for i in images]))
    print('Verified',f.name,len(sc),'views,',len(obj),'objects,',len(images),'packed images',flush=True)
    if key=='01' and '--geometry' in sys.argv:report[-1]['lifeCheck']=inspect_life(s)
    if key=='04' and '--geometry' in sys.argv:report[-1]['blueCheck']=inspect_blue(s)
    if key=='03' and '--geometry' in sys.argv:report[-1]['ribbonCheck']=inspect_ribbons()
    if key=='09' and '--geometry' in sys.argv:report[-1]['heartCheck']=inspect_heart(s)
    if '--clay' in sys.argv:clay_render(s,key)
(check/'Scenes.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('Checked 7 files and 21 scenes')
