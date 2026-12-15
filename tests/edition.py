from pathlib import Path
import json
import bpy

root = Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root / 'outputs/Takao-1930.blend')
s=bpy.context.scene
assert '考證修訂' in s['edition'] and '推想復原' in s['edition']
def names(prefix):
    return [o for o in s.objects if o.get('source_name','').startswith(prefix)]
assert len(names('岸壁上屋 '))==11
boats=names('小船 ')
assert len(boats)==12
for boat in boats:
    assert boat.animation_data.action
assert all('臨港線' not in o.name for o in s.objects)
assert '碼頭鐵道・抬運' in bpy.data.collections
assert any(mat.name=='湊町市役所・粗面壁' and mat.users==1 for mat in bpy.data.materials)
signs=json.loads((root / 'work/signs.json').read_text())
assert len(signs) == 61
text=[(a[0] if a[3] else a[0][::-1],a[3]) for a in signs]
assert ('金物店',False) in text and ('細工製造',True) in text
assert all('日新' not in word and '臺灣肥料' not in word for word,_ in text)
print(s['edition'],len(text),'sign entries, 12 animated small boats, 11 transit-shed modules')
print('Right-to-left hardware board and vertical craft board confirmed, no branch or factory proper name')
print('PASS')
