"""Download unmodified CC0 maps for material channels and the sky light."""
import json, subprocess, pathlib, concurrent.futures
P=pathlib.Path("assets")
P.mkdir(exist_ok=True)
names="grey_plaster_02 worn_plaster_wall brick_wall_001 japanese_cedar_planks clay_roof_tiles_02 japanese_stone_wall rusty_metal_02 denim_fabric grass_ground gravel_road asphalt_02 concrete_wall_004 sandy_gravel weathered_planks brown_mud_dry".split()
sky='kloofendal_38d_partly_cloudy_puresky'
def get(name):
    root="https://dl.polyhaven.org/file/ph-assets/"
    for attr in (['hdr'] if name==sky else ['diff','nor_gl','rough']):
        fp=P/(name+'.hdr' if name==sky else name+'_'+attr+'.jpg')
        if fp.exists():continue
        url=root+(f'HDRIs/hdr/4k/{name}_4k.hdr' if name==sky else f'Textures/jpg/2k/{name}/{name}_{attr}_2k.jpg')
        url=url.replace("brick_wall_001_diff_", "brick_wall_001_diffuse_")
        if subprocess.call(['curl','-fLsS','--max-time','75','--retry','2',url,'-o',str(fp)+'.part'])==0:
            pathlib.Path(str(fp)+'.part').rename(fp)
        else:print('failed',url,flush=True)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(7) as pool:list(pool.map(get,[sky]+names))
