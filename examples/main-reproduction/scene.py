"""Generate the editable Blender scene and its two CPU-rendered plates."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector


def aim(obj, target):
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


def box(location, size, rgb):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.scale = size
    material = bpy.data.materials.new("Fixture finish")
    material.diffuse_color = (*rgb, 1)
    obj.data.materials.append(material)
    return obj


def main(output):
    if bpy.app.version[:3] != (4, 4, 3):
        raise RuntimeError("Use Blender 4.4.3 for this fixture")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    scene.cycles.use_denoising = True
    scene.cycles.seed = 42
    scene.world.color = (0.24, 0.24, 0.24)
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    box((0, 0, -0.2), (200, 200, 0.2), (0.07, 0.10, 0.16))
    box((0, 0, 0.1), (5.4, 3.2, 0.25), (0.21, 0.26, 0.33))
    box((1.4, 0, 0.9), (1.4, 1.8, 1.6), (0.32, 0.42, 0.57))
    module = box((-1.7, 0, 0.67), (1.5, 1.6, 1), (0.04, 0.49, 0.68))
    for frame, x in ((1, -1.7), (2, 0.1)):
        module.location.x = x
        module.keyframe_insert("location", frame=frame)

    bpy.ops.object.light_add(type="AREA", location=(0, -3, 7))
    light = bpy.context.object
    light.data.energy = 1700
    light.data.size = 5
    aim(light, (0, 0, 0))
    bpy.ops.object.camera_add(location=(6, -8, 6.5))
    camera = bpy.context.object
    aim(camera, (0.45, 0, 0.75))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 10
    scene.camera = camera
    scene.frame_end = 2
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "fixture.blend"))
    for frame in (1, 2):
        scene.frame_set(frame)
        scene.render.filepath = str(output / f"plate-{frame}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
