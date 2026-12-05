"""Render the component side of each mapper in Blender 4.5, with alpha for reuse."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT.parent / "production"))
from mapper_boards import build_board
from render import settings


def light(name, pos, watts, width, height, tint):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.energy = watts
    data.size, data.size_y = width, height
    data.color = tint
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (-obj.location).to_track_quat("-Z", "Y").to_euler()


def board_root(slug):
    parts = build_board(slug)
    root = bpy.data.objects.new(slug + " board", None)
    bpy.context.collection.objects.link(root)
    for part in parts:
        if not part.parent:
            part.parent = root
    root.scale = (.001,) * 3
    return root


def export_model(slug, directory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = board_root(slug)
    # Turn the component side toward -Y in Blender, which exports as +Z in glTF.
    root.rotation_euler.x = math.pi / 2
    directory.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(directory / f"{slug}.glb"), export_format="GLB",
                              export_yup=True, export_apply=True, export_animations=False)


def render_one(slug, draft, cpu, output, rear=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    root = board_root(slug)
    if rear:
        root.rotation_euler.y = math.pi
    bpy.context.view_layer.update()

    world = bpy.data.worlds.new("Editorial tabletop · ambient fill")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.86, .91, 1, 1)
    bg.inputs["Strength"].default_value = .34
    scene.world = world
    light("Large upper left softbox", (-.056, .035, .098), .58, .10, .08, (1, .96, .90))
    light("Long right edge", (.083, .008, .066), .20, .028, .12, (.87, .94, 1))
    light("Pin and pad highlights", (-.026, -.073, .055), .22, .068, .022, (1, .94, .83))

    cam_data = bpy.data.cameras.new("Technical plate")
    cam_data.type, cam_data.ortho_scale, cam_data.clip_start = "ORTHO", .0705, .0002
    cam = bpy.data.objects.new(cam_data.name, cam_data)
    bpy.context.collection.objects.link(cam)
    center = Vector((0, -.001, .0006))
    cam.location = center + Vector((.020, -.035, .132))
    back = (cam.location - center).normalized()
    right = Vector((0, 1, 0)).cross(back).normalized()
    cam.rotation_euler = Matrix((right, back.cross(right), back)).transposed().to_euler()
    scene.camera = cam

    settings(scene, draft=draft, cpu=cpu)
    scene.render.resolution_x, scene.render.resolution_y = (480, 520) if draft else (1200, 1300)
    scene.cycles.samples = 8 if draft else 36
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.exposure = -2.15
    output.mkdir(parents=True, exist_ok=True)
    suffix = "-rear" if rear else ""
    scene.render.filepath = str(output / f"{slug}{suffix}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boards", nargs="+")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--rear", action="store_true", help="Render the reverse of selected boards")
    parser.add_argument("--models-only", action="store_true", help="Export self-contained, metre-scaled GLBs")
    parser.add_argument("--output", type=Path, help="Defaults to renders/ or models/")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    entries = json.loads((HERE / "plates.json").read_text())
    for slug in args.boards or [entry["slug"] for entry in entries]:
        if args.models_only:
            export_model(slug, args.output or ROOT / "models")
        else:
            folder = args.output or ROOT / "renders"
            render_one(slug, args.draft, args.cpu, folder, args.rear)
            if not args.boards and not args.rear and slug in ("huc3", "tama5"):
                render_one(slug, args.draft, args.cpu, folder, True)
