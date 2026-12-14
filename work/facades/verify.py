"""Run in a fresh background Blender process to isolate the architecture pass."""
import bpy,sys,collections,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
import blend, facades
assert bpy.app.background, 'This test resets the Blender scene. Run with -b.'
s=blend.base_scene()
untouched={o:tuple(o.data.materials) for o in s.objects if o.type=='MESH' and not o.get('source_name','').startswith(facades.TARGET)}
old={o:len(o.data.loop_triangles) for o in s.objects if o.type=='MESH'}
facades.apply(s)
assert all(tuple(o.data.materials)==m for o,m in untouched.items())
assert all(n.image.packed_file for m in bpy.data.materials if m.name.startswith('港街・') for n in m.node_tree.nodes if n.type=='TEX_IMAGE')
print('Unrelated meshes untouched',len(untouched))
print('Trees planted',len([o for o in s.objects if o.name.startswith('後院・榕樹')]))
deps=bpy.context.evaluated_depsgraph_get()
acc=collections.Counter()
for o in list(s.objects):
 if o.type!='MESH':continue
 if o not in old and o.name.startswith('附屬・'):
  acc['Added meshes']+=1
  acc['Added triangles']+=len(o.data.loop_triangles)
  assert all(math.isfinite(v) for v in o.dimensions)
 elif o in old and o not in untouched:
  acc['Touched lots']+=1
  acc['Bevel additions']+=len(o.evaluated_get(deps).data.loop_triangles)-old[o]
print(acc)
