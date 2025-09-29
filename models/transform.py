import sys
import trimesh
import numpy as np


def transform_glb(
    input_file,
    output_file,
    scale_factor=None,
    rotation_axis=None,
    rotation_degrees=None,
):
    # Load the GLB file
    scene = trimesh.load(input_file)

    # Apply scaling if provided
    if scale_factor is not None:
        for geometry_name, geometry in scene.geometry.items():
            geometry.apply_scale(scale_factor)
        print(f"Applied scale factor: {scale_factor}")

    # Apply rotation if provided
    if rotation_axis is not None and rotation_degrees is not None:
        radians = np.radians(rotation_degrees)
        axis = rotation_axis.lower()
        if axis == "x":
            rotation_matrix = trimesh.transformations.rotation_matrix(
                radians, [1, 0, 0]
            )
        elif axis == "y":
            rotation_matrix = trimesh.transformations.rotation_matrix(
                radians, [0, 1, 0]
            )
        elif axis == "z":
            rotation_matrix = trimesh.transformations.rotation_matrix(
                radians, [0, 0, 1]
            )
        else:
            raise ValueError("Rotation axis must be 'x', 'y', or 'z'")

        for geometry_name, geometry in scene.geometry.items():
            geometry.apply_transform(rotation_matrix)
        print(f"Applied rotation: {rotation_degrees}° around {rotation_axis}-axis")

    # Export the transformed GLB
    scene.export(output_file)
    print(f"Saved transformed GLB to {output_file}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(
            "Usage: python transform_glb.py input.glb output.glb [scale_factor] [rotation_axis rotation_degrees]"
        )
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]

    scale_factor = float(sys.argv[3]) if len(sys.argv) > 3 else None
    rotation_axis = sys.argv[4] if len(sys.argv) > 4 else None
    rotation_degrees = float(sys.argv[5]) if len(sys.argv) > 5 else None

    transform_glb(
        input_file, output_file, scale_factor, rotation_axis, rotation_degrees
    )
