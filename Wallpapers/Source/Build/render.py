"""Render directly from packed K320i Blender files, without changing them."""
import sys
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index('--') + 1:]
target = Path(args[0]).resolve()
scale = int(args[1])
if not 1 <= scale <= 100:
    raise ValueError("Expected scale from 1 to 100")
source = Path(__file__).resolve().parents[1] / "Blender"
target.mkdir(exist_ok=True, parents=True)
formats = {(3600,4800):'3x4', (2640,5736):'iPhone', (5120,2880):'macOS'}
for key in args[2:]:
    number = str(int(key)).zfill(2)
    file, = source.glob(number + ' *.blend')
    bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False)
    for scene in bpy.data.scenes:
        r = scene.render
        fmt = formats[r.resolution_x, r.resolution_y]
        r.resolution_percentage = scale
        # The heart mask and its blur use distances in final render pixels.
        if number == "09" and scale != 100 and scene.compositing_node_group:
            for node in scene.compositing_node_group.nodes:
                if node.bl_idname == "CompositorNodeBlur":
                    socket = node.inputs["Size"]
                    socket.default_value = tuple(x * scale / 100 for x in socket.default_value)
        r.image_settings.file_format = 'PNG'
        r.filepath = str(target / (number + '-' + fmt + '.png'))
        scene.cycles.device = 'CPU'
        bpy.ops.render.render(scene=scene.name, write_still=True)
