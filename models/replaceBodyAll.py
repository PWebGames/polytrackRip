#!/usr/bin/env python3
"""
replace_body_glb.py

Replaces the mesh used by the node named "Body" in original_glb
with the first mesh from replacement_glb, writing a merged GLB.

Usage:
    python3 replace_body_glb.py carog.glb carTest.glb PythonOutput.glb

Requires:
    pip install pygltflib
"""

import sys
import struct
import base64
from copy import deepcopy

from pygltflib import GLTF2, BufferView, Accessor, Buffer, Mesh


# ---------- Helpers to read binary BIN chunk from a .glb ----------
def read_glb_bin_chunk_bytes(filepath):
    """
    Return the BIN chunk bytes from a .glb file.
    Minimal GLB parser: read header (12 bytes) then loop chunks.
    """
    with open(filepath, "rb") as f:
        header = f.read(12)
        if len(header) < 12:
            raise RuntimeError(f"{filepath} is not a valid GLB (too short).")
        magic, version, length = struct.unpack("<4sII", header)
        if magic != b"glTF":
            raise RuntimeError(f"{filepath} is not a glb (bad magic: {magic!r}).")
        # read chunks until we find BIN chunk (type b'BIN\x00')
        bytes_read = 12
        bin_data = None
        while bytes_read < length:
            chunk_hdr = f.read(8)
            if len(chunk_hdr) < 8:
                break
            chunk_length, chunk_type = struct.unpack("<I4s", chunk_hdr)
            chunk_data = f.read(chunk_length)
            bytes_read += 8 + chunk_length
            if chunk_type == b"BIN\x00":
                bin_data = chunk_data
                break
        if bin_data is None:
            return b""
        return bin_data


# ---------- Helpers to load a gltf/glb buffer blob (support data: URIs too) ----------
def get_primary_buffer_bytes(gltf: GLTF2, filepath: str):
    """
    Return raw bytes for the first buffer (buffers[0]) of the glTF/GLB.
    Supports:
      - GLB files (extract BIN chunk)
      - .gltf with data: URI in buffers[0].uri
      - .gltf referencing external binary file (not implemented here)
    """
    # If this GLTF was read from a .glb, pygltflib may not populate buffer.uri.
    # So try reading the file as GLB if buffers[0].uri is None or missing.
    if len(gltf.buffers) == 0:
        return b""
    buf0 = gltf.buffers[0]
    if buf0.uri:
        uri = buf0.uri
        if uri.startswith("data:"):
            # data uri: data:application/octet-stream;base64,...
            b64 = uri.split(",", 1)[1]
            return base64.b64decode(b64)
        else:
            # external file reference (not supported in this script)
            # Try to read file relative to gltf filepath
            import os

            base = os.path.dirname(filepath)
            external_path = os.path.join(base, uri)
            with open(external_path, "rb") as ef:
                return ef.read()
    else:
        # assume GLB: parse from file
        return read_glb_bin_chunk_bytes(filepath)


# ---------- Core merge logic ----------
def replace_body_mesh_in_glb(original_path, replacement_path, out_path):
    # Load both
    orig = GLTF2().load(original_path)
    repl = GLTF2().load(replacement_path)

    # Find Body node index in original
    body_node_index = None
    for i, node in enumerate(orig.nodes or []):
        if node and getattr(node, "name", None) == "Body":
            body_node_index = i
            break
    if body_node_index is None:
        raise RuntimeError("No node named 'Body' found in the original GLB.")

    if orig.nodes[body_node_index].mesh is None:
        raise RuntimeError(
            "The 'Body' node does not reference a mesh in the original GLB."
        )

    body_mesh_index_in_original = orig.nodes[body_node_index].mesh

    # Combine all meshes in replacement into a single new mesh
    if not repl.meshes:
        raise RuntimeError("Replacement GLB contains no meshes.")

    new_mesh = Mesh(primitives=[])
    for mesh in repl.meshes:
        for prim in mesh.primitives or []:
            new_mesh.primitives.append(deepcopy(prim))

    # Read raw binary blobs for each file (primary buffer only)
    orig_bin = get_primary_buffer_bytes(orig, original_path) or b""
    repl_bin = get_primary_buffer_bytes(repl, replacement_path) or b""

    # If replacement has multiple buffers, this script only supports the first buffer.
    # We'll map replacement.bufferViews into the original buffer by appending repl_bin
    orig_buffer_len = len(orig_bin)
    # We'll append the entire replacement binary chunk to the original binary chunk.
    merged_bin = orig_bin + repl_bin
    merged_len = len(merged_bin)

    # Prepare offsets / counts
    orig_bufview_count = len(orig.bufferViews or [])
    orig_accessor_count = len(orig.accessors or [])
    orig_buffer_count = len(orig.buffers or [])

    # We'll copy replacement bufferViews / accessors but remap buffer and byteOffset to the merged buffer.
    new_bufferViews = []
    for bv in repl.bufferViews or []:
        bv2 = deepcopy(bv)
        # If replacement bufferViews reference buffers other than 0, currently unsupported.
        if bv2.buffer not in (None, 0):
            raise RuntimeError(
                "Replacement uses multiple buffers; this script expects a single primary buffer."
            )
        # buffer will be 0 (we keep single buffer)
        bv2.buffer = 0
        # byteOffset in the merged buffer is original_buffer_len + (bv.byteOffset or 0)
        bv_byte_offset = bv2.byteOffset or 0
        bv2.byteOffset = orig_buffer_len + bv_byte_offset
        new_bufferViews.append(bv2)

    # Copy accessors and remap bufferView indices
    new_accessors = []
    for acc in repl.accessors or []:
        acc2 = deepcopy(acc)
        if acc2.bufferView is not None:
            acc2.bufferView = acc2.bufferView + orig_bufview_count
        # accessor.byteOffset is relative to bufferView and should be left unchanged
        new_accessors.append(acc2)

    # Append new bufferViews and accessors into orig
    orig.bufferViews = list(orig.bufferViews or []) + new_bufferViews
    orig.accessors = list(orig.accessors or []) + new_accessors

    # Update meshes: the new_mesh's primitives reference accessors from replacement.
    # We must shift those accessor indices by orig_accessor_count.
    accessor_offset = orig_accessor_count
    # But note: primitives store attributes as a dict mapping attribute name -> accessor index
    for prim in new_mesh.primitives or []:
        # attributes: mapping object in pygltflib; convert keys
        attrs = prim.attributes
        # prim.attributes is an Attributes object with attributes like POSITION, NORMAL etc.
        # We iterate through known keys and shift them if present.
        for attr_name in [
            "POSITION",
            "NORMAL",
            "TANGENT",
            "TEXCOORD_0",
            "TEXCOORD_1",
            "COLOR_0",
            "JOINTS_0",
            "WEIGHTS_0",
        ]:
            val = getattr(attrs, attr_name, None)
            if val is not None:
                setattr(attrs, attr_name, val + accessor_offset)
        # indices accessor
        if prim.indices is not None:
            prim.indices = prim.indices + accessor_offset
        # If primitive has a material index, we keep it as-is (use original materials).
        # Optionally user may want to remap; keeping unchanged to preserve original materials.

    # Now replace the mesh entry in the original meshes array at the same index used by the Body node.
    # If original.meshes length <= index, that's unexpected
    if body_mesh_index_in_original < len(orig.meshes):
        # Replace existing mesh entry with our new mesh (note: we do NOT copy replacement.meshes array)
        orig.meshes[body_mesh_index_in_original] = new_mesh
    else:
        raise RuntimeError("Body mesh index out of range in original file.")

    # Update the primary buffer's byteLength to merged length and ensure buffers[0].uri is None (GLB)
    if not orig.buffers:
        # create buffer entry
        orig.buffers = [Buffer()]
    orig.buffers[0].byteLength = merged_len
    # remove any URI so pygltflib will write a GLB BIN chunk
    orig.buffers[0].uri = None

    # Save the merged BIN chunk into the output GLB.
    # pygltflib can write GLB when saving with .save() and buffer[0].uri == None and we provide binary blob.
    # However pygltflib doesn't automatically know our merged_bin bytes, so we use the low-level save approach:
    #  - temporarily attach merged binary to orig._load_data (private). pygltflib has .set_binary_blob in newer versions.
    try:
        # Try to set the binary blob using a public-ish method if available
        if hasattr(orig, "set_binary_blob"):
            orig.set_binary_blob(merged_bin)
            orig.save(out_path)
        else:
            # fallback: write GLB manually using pygltflib's json dump for JSON chunk + merged_bin for BIN chunk
            # Build JSON chunk
            json_str = orig.to_json()
            json_bytes = json_str.encode("utf-8")

            # pad to 4 bytes
            def pad4(b):
                while len(b) % 4 != 0:
                    b += b" "
                return b

            json_padded = pad4(json_bytes)
            bin_padded = merged_bin
            while len(bin_padded) % 4 != 0:
                bin_padded += b"\x00"
            total_length = 12 + 8 + len(json_padded) + 8 + len(bin_padded)
            with open(out_path, "wb") as out_f:
                # header
                out_f.write(struct.pack("<4sII", b"glTF", 2, total_length))
                # JSON chunk
                out_f.write(struct.pack("<I4s", len(json_padded), b"JSON"))
                out_f.write(json_padded)
                # BIN chunk
                out_f.write(struct.pack("<I4s", len(bin_padded), b"BIN\x00"))
                out_f.write(bin_padded)
    except Exception as e:
        raise RuntimeError(f"Saving output GLB failed: {e}")

    print("✅ Done — wrote:", out_path)


# ---------- CLI ----------
def main():
    if len(sys.argv) != 4:
        print(
            "Usage: python3 replace_body_glb.py original.glb replacement.glb output.glb"
        )
        sys.exit(1)

    original_path = sys.argv[1]
    replacement_path = sys.argv[2]
    out_path = sys.argv[3]

    replace_body_mesh_in_glb(original_path, replacement_path, out_path)


if __name__ == "__main__":
    main()
