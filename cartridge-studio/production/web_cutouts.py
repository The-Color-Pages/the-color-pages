"""Render transparent 960 px cartridge portraits from the final product studio.

Run with the same Blender/Pillow Python environment as render.py. Pass --cpu
and an optional thread count when a separate final render is using the GPU.
"""
import argparse
import sys
import tempfile
from pathlib import Path

import bpy
from PIL import Image

from editions import EDITION_SLUGS, edition
from render import ROOT, place, settings, shot, studio


WEB_WIDTH = 960


def cutouts(slug, temporary, cpu=False, threads=None):
    for style in (('clear', 'opaque') if edition(slug)['hardware'] else ('default',)):
        render_variant(slug, style, temporary, cpu, threads)


def render_variant(slug, style, temporary, cpu, threads):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root, pieces = place(slug, opaque=style != 'clear')
    scene = bpy.context.scene
    camera = studio(scene)
    settings(scene, draft=False, cpu=cpu)
    if threads is not None:
        scene.render.threads_mode = 'FIXED'
        scene.render.threads = threads
    scale = WEB_WIDTH / scene.render.resolution_x
    scene.render.resolution_y = round(scene.render.resolution_y * scale)
    scene.render.resolution_x = WEB_WIDTH
    scene.render.film_transparent = True
    scene.cycles.film_transparent_glass = True
    scene.render.image_settings.color_mode = 'RGBA'
    bpy.data.objects['Warm paper cyclorama'].visible_camera = False
    views = ('clear', 'boards') if style == 'clear' else (style,)
    for view in views:
        if view == 'boards':
            for piece in pieces:
                piece.hide_render = piece.get('cpPart') != 'board'
        shot(scene, camera, root, pieces, slug, 'front', temporary)
        directory = ROOT / 'web' if view in ('clear','default') else ROOT / 'web' / view
        directory.mkdir(parents=True, exist_ok=True)
        output = directory / (slug + '.webp')
        with Image.open(temporary / (slug + '-front.png')) as im:
            if im.mode != 'RGBA' or im.getchannel('A').getextrema() != (0, 255):
                raise ValueError(f'{slug}/{view} did not render with a transparent background')
            im.save(output, 'WEBP', quality=94, method=6, alpha_quality=100, exact=True)
        print(f'Wrote {output}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', action='append', choices=EDITION_SLUGS)
    parser.add_argument('--cpu', action='store_true')
    parser.add_argument('--threads', type=int)
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    options = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix='colorpages-cutout-') as tmp:
        for game in options.game or EDITION_SLUGS:
            cutouts(game, Path(tmp), cpu=options.cpu, threads=options.threads)
