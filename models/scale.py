import sys
import trimesh


def scale_glb(input_file, output_file, scale_factor):
    # Load the GLB file
    scene = trimesh.load(input_file)

    # Apply scaling to all geometry in the scene
    for geometry_name, geometry in scene.geometry.items():
        geometry.apply_scale(scale_factor)

    # Export the scaled scene as a new GLB
    scene.export(output_file)
    print(f"Scaled {input_file} by {scale_factor} and saved to {output_file}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python scale_glb.py input.glb output.glb scale_factor")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]
    scale_factor = float(sys.argv[3])

    scale_glb(input_file, output_file, scale_factor)
