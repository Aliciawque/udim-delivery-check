# UDIM Delivery Check

A dependency-free, read-only preflight for a folder of UDIM exports. List the
tiles each texture map must contain before handing the folder to another artist
or importer. Sparse sets and different coverage per map are intentional.

```sh
python3 udim_check.py tiles.example.json /path/to/textures
python3 -m unittest -v
```

Requires Python 3.8 or newer. The manifest pairs a filename pattern containing
exactly one `<UDIM>` placeholder with a list of expected four-digit tile IDs.
Use the final spelling, including the extension and case. The example expects
base color and normal at 1001 and 1011, and a decal only at 1011. Files must be
direct children of the selected folder. Other filename families are ignored.

The JSON result includes missing and extra tiles, duplicate/case variants,
ambiguous matches, zero-byte files, and non-files (including symlinks).
Exit 0 means the folder matches; exit 1 means the delivery needs attention;
exit 2 means the manifest or input could not be read. This tool checks delivery
layout, not image decoding, resolution, color space, UV coordinates, or whether
an application recognizes the material. Keep the manifest independent of the
export to detect a tile missing from every map.

## Reproduce with Blender

```sh
blender --background --factory-startup --python-exit-code 1 --python make_demo.py -- /tmp/udim-textures
python3 udim_check.py tiles.example.json /tmp/udim-textures
rm /tmp/udim-textures/Armor_Normal.1011.png  # remove one disposable demo export
python3 udim_check.py tiles.example.json /tmp/udim-textures
```

The second check reports one `missing_tile`. The generator is optional and
writes tiny synthetic PNGs. The checker itself does not depend on Blender.

Workflow reference: [Blender's UDIM manual](https://docs.blender.org/manual/en/latest/modeling/meshes/uv/workflows/udims.html).
