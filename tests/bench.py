import bpy,time,json
s=bpy.context.scene
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='METAL'
p.refresh_devices()
for d in p.devices:
    d.use=d.type=='METAL'
    print(d.name,d.type,d.use)
assert any(d.use for d in p.devices)
s.cycles.device='GPU'
s.render.use_persistent_data=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.compression=0
s.cycles.use_denoising=True
s.cycles.max_bounces=3
s.cycles.diffuse_bounces=2
s.cycles.glossy_bounces=2
s.cycles.transmission_bounces=2
s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
s.cycles.denoising_use_gpu=True
s.cycles.use_adaptive_sampling=False
print('settings',s.render.resolution_x,s.render.resolution_y,s.cycles.denoiser,s.cycles.use_denoising,flush=True)
for f,n in [(273,4),(274,4),(275,8),(276,12),(479,12),(1056,8),(1390,12)]:
    t=time.time()
    s.frame_set(f);s.cycles.samples=n
    s.render.filepath=bpy.path.abspath('//../previews/B%d-%d.png'%(f,n))
    bpy.ops.render.render(write_still=True)
    print('bench',f,n,time.time()-t,flush=True)
