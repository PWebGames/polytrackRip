import sys
from pygltflib import GLTF2, Material


def replace_body_mesh_and_materials(source_file, replacement_file, output_file):
    source = GLTF2().load(source_file)
    replacement = GLTF2().load(replacement_file)

    # Use first mesh as "Body" in replacement
    if not replacement.meshes:
        raise RuntimeError("Replacement GLB has no meshes.")
    replacement_body_mesh = replacement.meshes[0]

    # Find Body mesh in source (by name or first mesh)
    body_mesh_index = None
    for i, mesh in enumerate(source.meshes):
        if mesh.name and "Body" in mesh.name:
            body_mesh_index = i
            break
    if body_mesh_index is None:
        # fallback to first mesh
        body_mesh_index = 2
    body_mesh = source.meshes[body_mesh_index]

    # Replace primitives (geometry) from replacement mesh
    body_mesh.primitives = replacement_body_mesh.primitives

    # Copy materials from replacement
    for prim_index, prim in enumerate(body_mesh.primitives):
        if prim_index < len(replacement.materials):
            rep_mat = replacement.materials[prim_index]
            source.materials.append(rep_mat)
            prim.material = len(source.materials) - 1

    # Copy textures and images
    for img in replacement.images:
        source.images.append(img)
    for tex in replacement.textures:
        source.textures.append(tex)

    # Save updated GLB
    source.save(output_file)
    print(f"Saved updated GLB to {output_file}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(
            "Usage: python3 replace_body_safe.py source.glb replacement.glb output.glb"
        )
    else:
        replace_body_mesh_and_materials(sys.argv[1], sys.argv[2], sys.argv[3])
