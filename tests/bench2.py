import os
from pathlib import Path

import bpy

s=bpy.context.scene
pr=bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type='METAL'
pr.refresh_devices()
for d in pr.devices:d.use=d.type=='METAL'
s.render.use_persistent_data=True
s.render.image_settings.file_format='PNG';s.render.image_settings.compression=0
index = int(os.environ['I'])
output = Path(__file__).resolve().parents[1] / 'work' / f'speed{index}'
output.mkdir(parents=True, exist_ok=True)
s.render.filepath = str(output) + os.sep
s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=2;s.cycles.transmission_bounces=2;s.cycles.use_light_tree=False
s.cycles.denoising_use_gpu=True;s.cycles.use_adaptive_sampling=False
s.cycles.samples=10
s.frame_start=305+index*8
s.frame_end=s.frame_start+7
bpy.ops.render.render(animation=True)
