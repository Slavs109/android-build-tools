# Shared humanoid export

Run Node 22+ from this repository with a clean staging directory of compatible GLBs.

    node scripts/pack-humanoid.cjs staging shared-humanoid.glb

Use a fresh output outside staging. The script refuses to overwrite different output. Preserve sources. This tool targets the Blender Knight Classes layout only (41 joints, one skinned mesh per file, three embedded atlas maps, inverse bind accessor 6). Keep existing fused meshes for migration tests only.

Export clips once on one full body. For other bodies and separate weighted parts select the mesh and matching armature, with animations disabled. Use Name.glb and optional Name-lod1.glb. Stage optional parts as part-helmet.glb, part-boots.glb etc. Each part becomes a separate named mesh sharing the same skin in every scene. Stage only mutually compatible parts. Keep texture and mesh sources separate for independent editing. Use scene names to choose a body or LOD and toggle part nodes for equipment. Importers exposing only the default scene require explicit scene selection or an importer adapter. Test the actual game importer before shipping.

The packer checks skeleton, bind and motion compatibility, then checks each output mesh, skin attributes and texture bytes against its input. It rejects one body, duplicate-only geometry, orphan LODs and mismatched rigs. It cannot establish artistic fit, distinguish all variants or check licenses. Require the two-character visual review in the studio instructions. Never use a complete legacy character as wearable equipment.
