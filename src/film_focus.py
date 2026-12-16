"""Locate an inspection camera's subject on the actual UHD film frame."""
from mathutils import Vector


def film_point(camera, world):
    # The packed camera uses a horizontal 36 mm gate with square pixels.
    # Technical close-ups change render.resolution, not the film's 16:9 gate.
    film = camera.data
    if film.type != 'PERSP' or film.sensor_fit != 'HORIZONTAL' or film.shift_x or film.shift_y:
        return None
    x, y, z = camera.matrix_world.normalized().inverted() @ Vector(world)
    if not film.clip_start <= -z <= film.clip_end:
        return None
    k = film.lens / (film.sensor_width * -z)
    u, v = .5 + x*k, .5 - y*k*16/9
    if 0 <= u <= 1 and 0 <= v <= 1:
        return [round(u, 7), round(v, 7)]
    return None
