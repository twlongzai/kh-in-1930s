import bpy
from mathutils import Vector
s=bpy.context.scene
for ob in s.objects:
 n=ob.get('source_name','')
 if n in ['堀江町・北 05','山下町・商店 5','湊町・市役所','原打狗公館・高雄州廳','煉瓦倉庫 5','碼頭・貨棧 0','市街・遠景'] and '.0' not in ob.name:print(n,ob.name,ob.location[:],ob.dimensions[:],[m.name for m in ob.data.materials])
for m in bpy.data.materials:
 print(m.name, '->', [(n.bl_idname,n.label,n.image.name if n.type=='TEX_IMAGE' else '') for n in m.node_tree.nodes if n.type in {'TEX_IMAGE','MATH'}]) if m.node_tree else None
print('Sun',s.world.name)
