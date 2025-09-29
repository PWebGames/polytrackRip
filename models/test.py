#!/usr/bin/env python3
"""
Rename geometries in a GLB so the exported GLB has geometries named:
  Body, Body_1, Body_2, ...
Usage:
  python rename_glb.py /path/to/car.glb /path/to/out.glb
If output path is omitted, an output file with suffix "_body.glb" will be created
next to the input file.
"""
import sys
from pathlib import Path
import trimesh


def rename_glb(input_path, output_path):
    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    scene = trimesh.load(input_path, force="scene")
    print(f"Loaded: {input_path}")
    print("Original geometry keys:")
    for k in list(scene.geometry.keys()):
        print(" -", k)

    for i, name in enumerate(list(scene.geometry.keys())):
        new_name = "Body" if i == 0 else f"Body_{i}"
        geom = scene.geometry.pop(name)
        scene.geometry[new_name] = geom
        print(f"Renamed {name} -> {new_name}")

    scene.export(output_path, file_type="glb")
    print(f"Saved renamed GLB to: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python rename_glb.py <input.glb> [output.glb]")
        sys.exit(1)

    inp = sys.argv[1]
    out = (
        sys.argv[2]
        if len(sys.argv) > 2
        else str(Path(inp).with_name(Path(inp).stem + "_body.glb"))
    )
    rename_glb(inp, out)
