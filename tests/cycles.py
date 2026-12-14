import bpy, pathlib, numpy as np,sys,os
print("Blender",bpy.app.version_string, flush=True)
s=bpy.context.scene
s.render.engine='CYCLES'
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='METAL'
p.refresh_devices()
for d in p.devices:
    d.use=d.type=="METAL"
    print("device",d.name,d.type, d.use, flush=True)
assert any(d.type=='METAL' and d.use for d in p.devices)
s.cycles.device='GPU'
s.render.resolution_percentage=100
s.render.resolution_x=480
s.render.resolution_y=270
s.cycles.samples=8
s.cycles.use_denoising=False
s.render.filepath=os.path.abspath("tests/cycles.png")
bpy.ops.render.render(write_still=True)
im=bpy.data.images.load(s.render.filepath)
pix=np.array(im.pixels[:]).reshape(-1,4)[:,:3]
print("luminance",pix.min(),pix.mean(),pix.max())
assert pix.std()>.02 and pix.max()>.35
print("PASS Cycles Metal GPU with CPU disabled, PNG checked", flush=True)
