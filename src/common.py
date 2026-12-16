import bpy
from production import SAMPLES
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def gpu(s):
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='METAL'
    p.refresh_devices()
    for d in p.devices:
        d.use=d.type=='METAL'
        print('DEVICE',d.name,d.type,d.use,flush=True)
    assert any(d.use for d in p.devices) and not any(d.use and d.type!='METAL' for d in p.devices)
    s.render.engine='CYCLES';s.cycles.device='GPU'
    s.render.use_persistent_data=True
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu=True
    s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    s.cycles.use_adaptive_sampling=False
    s.cycles.samples=SAMPLES
    s.cycles.max_bounces=4
    s.cycles.diffuse_bounces=2
    s.cycles.glossy_bounces=2
    s.cycles.transmission_bounces=3
    s.cycles.sample_clamp_indirect=4.
    s.cycles.use_animated_seed=False
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.compression=1
    s.render.use_motion_blur=True
    s.render.motion_blur_shutter=.20
    s.render.film_transparent=False
    assert (s.render.resolution_x,s.render.resolution_y,s.render.fps,s.render.fps_base)==(3840,2160,24,1.)
    print('Cycles',s.cycles.device,s.render.resolution_x,s.render.resolution_y,'SPP',s.cycles.samples,'motion',s.render.motion_blur_shutter,flush=True)
