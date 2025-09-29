import sys
import trimesh
import numpy as np


def transform_glb(
    input_file,
    output_file,
    scale_factor=None,
    rotation_axis=None,
    rotation_degrees=None,
    translate=None,
):
    """
    Transform a GLB file by scaling, rotating, and/or translating it.

    Parameters:
        input_file (str): Path to input GLB.
        output_file (str): Path to save transformed GLB.
        scale_factor (float): Scale factor (optional).
        rotation_axis (str): 'x', 'y', or 'z' (optional).
        rotation_degrees (float): Degrees to rotate (optional).
        translate (list or tuple of 3 floats): Translation [x, y, z] (optional).
    """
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

    # Apply translation if provided
    if translate is not None:
        translation_matrix = trimesh.transformations.translation_matrix(translate)
        for geometry_name, geometry in scene.geometry.items():
            geometry.apply_transform(translation_matrix)
        print(f"Applied translation: {translate}")

    # Export the transformed GLB
    scene.export(output_file)
    print(f"Saved transformed GLB to {output_file}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(
            "Usage: python transform_glb.py input.glb output.glb [scale_factor] [rotation_axis rotation_degrees] [translate_x translate_y translate_z]"
        )
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]

    scale_factor = (
        float(sys.argv[3])
        if len(sys.argv) > 3 and sys.argv[3].lower() != "none"
        else None
    )
    rotation_axis = (
        sys.argv[4] if len(sys.argv) > 4 and sys.argv[4].lower() != "none" else None
    )
    rotation_degrees = (
        float(sys.argv[5])
        if len(sys.argv) > 5 and sys.argv[5].lower() != "none"
        else None
    )

    translate = None
    if len(sys.argv) > 8:
        translate = [float(sys.argv[6]), float(sys.argv[7]), float(sys.argv[8])]

    transform_glb(
        input_file,
        output_file,
        scale_factor,
        rotation_axis,
        rotation_degrees,
        translate,
    )
