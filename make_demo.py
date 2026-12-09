"""Generate disposable exports for the README reproduction using Blender."""
import json
from pathlib import Path
import sys

import bpy

folder = Path(sys.argv[sys.argv.index("--") + 1])
folder.mkdir(parents=True, exist_ok=False)
maps = json.loads(Path(__file__).with_name("tiles.example.json").read_text())["maps"]
for i, (pattern, tiles) in enumerate(maps.items()):
    for number in tiles:
        image = bpy.data.images.new(f"tile-{i}-{number}", width=16, height=16)
        image.generated_color = (0.2 + 0.15 * i, 0.1, 0.3, 1)
        image.filepath_raw = str(folder.resolve() / pattern.replace("<UDIM>", str(number)))
        image.file_format = "PNG"
        image.save()
        bpy.data.images.remove(image)
