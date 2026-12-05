"""Render the cartridge product shots and export correctly scaled glTF models.

Requires Blender's bpy 4.5 (Python module or Blender --background --python).
The model builder works in millimetres on an XY front plane; the placement below
converts to metres, with the cartridge upright on a Blender Z-up stage.
"""
import argparse
import math
import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from cartridge_model import build_cartridge
from editions import FINISHES, EDITION_SLUGS, HONEY_RELEASE, edition, label_slug


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def place(slug, opaque=False):
    spec = edition(slug, opaque=opaque)
    base = label_slug(slug)
    pieces = list(build_cartridge(base, spec, ROOT / "labels" / f"{base}.png"))
    root = bpy.data.objects.new(spec["title"], None)
    bpy.context.collection.objects.link(root)
    for piece in pieces:
        if not piece.parent:
            piece.parent = root
    root.scale = (.001,) * 3
    root.rotation_euler.x = math.pi / 2
    bpy.context.view_layer.update()
    return root, pieces


def export_glb(slug, root, pieces):
    target = ROOT / "models" / (slug + ".glb")
    target.parent.mkdir(exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [root, *pieces]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB",
                              use_selection=True, export_apply=True,
                              export_yup=True, export_animations=False, export_extras=True)


def area(name, position, watts, width, height, tint):
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = watts
    data.shape = "RECTANGLE"
    data.size, data.size_y = width, height
    data.color = tint
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    point_at(obj, (0, 0, 0))
    return obj


def studio(scene):
    world = bpy.data.worlds.new("Neutral studio fill")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.8, .86, 1, 1)
    bg.inputs["Strength"].default_value = .23
    area("Key · large silk", (-.09, -.10, .14), .96, .11, .15, (1, .96, .90))
    area("Vertical highlight · right", (.085, -.035, .052), .43, .021, .145, (.91, .96, 1))
    area("Overhead edge", (.04, .06, .115), 1.12, .095, .08, (1, .96, .89))
    area("Reverse key and transmission", (-.055, .10, .065), .78, .10, .10, (.90, .95, 1))
    bpy.ops.mesh.primitive_plane_add(size=2.5, location=(0, 0, -.0326))
    floor = bpy.context.object
    floor.name = "Warm paper cyclorama"
    paper = bpy.data.materials.new("Uncoated studio paper")
    paper.use_nodes = True
    bs = paper.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (.66, .625, .56, 1)
    bs.inputs["Roughness"].default_value = .87
    floor.data.materials.append(paper)
    camera_data = bpy.data.cameras.new("Product lens")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = .081
    camera_data.clip_start = .001
    camera = bpy.data.objects.new("Product camera", camera_data)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    return camera


def settings(scene, draft, cpu):
    scene.render.engine = "CYCLES"
    if not cpu:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        types = {item[0] for item in prefs.get_device_types(bpy.context)}
        for device_type in ["METAL", "OPTIX", "CUDA", "HIP"]:
            if device_type in types:
                prefs.compute_device_type = device_type
                prefs.refresh_devices()
                active = [d for d in prefs.devices if d.type == device_type]
                if active:
                    for device in prefs.devices:
                        device.use = device.type == device_type
                    scene.cycles.device = "GPU"
                    break
    scene.cycles.samples = 10 if draft else 40
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 10
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.transmission_bounces = 8
    scene.render.resolution_x, scene.render.resolution_y = (568, 650) if draft else (1440, 1640)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.exposure = -1.45


def shot(scene, camera, root, pieces, slug, view, folder):
    root.location = (0, 0, 0)
    root.rotation_euler.x = math.pi / 2
    if view == "front":
        camera.location = (.068, -.193, .058)
    else:
        # Rake the light across the molded text on the uninterrupted back panel.
        reverse = bpy.data.objects['Reverse key and transmission']
        reverse.location = (-.11, .075, .08)
        point_at(reverse, (0, 0, 0))
        reverse.data.energy = .24
        reverse.data.size, reverse.data.size_y = .058, .104
        bpy.data.lights['Overhead edge'].energy = .38
        scene.view_settings.exposure = -1.6
        root.rotation_euler.x += math.radians(28)
        bpy.context.view_layer.update()
        bottom = min((obj.matrix_world @ Vector(c)).z for obj in pieces
                     if obj.type == "MESH" for c in obj.bound_box)
        root.location.z = -.0325 - bottom
        camera.location = (-.075, .189, .034)
    point_at(camera, (0, 0, -.001))
    folder.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(folder / f"{slug}-{view}.png")
    bpy.ops.render.render(write_still=True)


def pack_studio_images():
    """Use the same relative path for locating, packing and unpacking each texture."""
    for image in bpy.data.images:
        if image.source != "FILE":
            continue
        if not image.packed_file:
            image.pack()
        if (ROOT / "labels" / image.name).is_file():
            path = "//../labels/" + image.name
        else:
            filename = re.sub(r"[^a-z0-9]+", "-", image.name.lower()).strip("-")
            path = f"//textures/{filename}.png"
        image.filepath_raw = path
        for packed in image.packed_files:
            packed.filepath = path

    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"//"


def editable_collection():
    """Keep the editable game assemblies, shaders and textures in one native file."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    for i, slug in enumerate(EDITION_SLUGS):
        root, pieces = place(slug)
        title = FINISHES[label_slug(slug)]["title"]
        collection = bpy.data.collections.new(title + (" · v1.0.0" if slug == HONEY_RELEASE else ""))
        scene.collection.children.link(collection)
        for obj in [root, *pieces]:
            for previous in list(obj.users_collection):
                previous.objects.unlink(obj)
            collection.objects.link(obj)
        root.location = ((i % 3 - 1) * .073, 0, (.5 - i // 3) * .083)
    pack_studio_images()
    bpy.context.preferences.filepaths.save_version = 0
    target = ROOT / "models" / "the-color-pages-cartridges.blend"
    target.parent.mkdir(exist_ok=True)
    for screen in bpy.data.screens:
        for area_view in screen.areas:
            if area_view.type == "VIEW_3D":
                space = area_view.spaces.active
                space.region_3d.view_distance = .27
                space.region_3d.view_perspective = "ORTHO"
                space.region_3d.view_rotation = Vector((0, 1, -.12)).to_track_quat("-Z", "Y")
                space.clip_start = .0001
                space.shading.color_type = "TEXTURE"
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)


def main(args):
    parser = argparse.ArgumentParser()
    parser.add_argument("--game", choices=EDITION_SLUGS, action="append")
    parser.add_argument("--draft", type=Path, help="Write temporary small proofs here")
    parser.add_argument("--only", choices=("models", "stills"), help="Build only the GLBs or only the images")
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--editable", action="store_true", help="Also build the editable cartridge collection")
    options = parser.parse_args(args)
    for slug in options.game or EDITION_SLUGS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root, pieces = place(slug)
        if not options.draft and options.only != "stills":
            export_glb(slug, root, pieces)
        if options.only == "models":
            continue
        scene = bpy.context.scene
        camera = studio(scene)
        settings(scene, options.draft, options.cpu)
        for view in ["front", "back"]:
            shot(scene, camera, root, pieces, slug, view, options.draft or ROOT / "renders")
    if options.editable:
        editable_collection()


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
