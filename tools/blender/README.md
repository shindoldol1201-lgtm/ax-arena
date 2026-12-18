# Mech models (Blender)

The mech meshes in `mechs.bin` are built in Blender from the shape lists in `index.html`.

1. `node dump.js` writes `shapes.json` (needs `three@0.147`).
2. `python build.py --` builds every mech in Blender (`pip install bpy`) and writes `mechs.bin`. Pass ids to build only those, plus `--blend` to also save `.blend` files.
3. Optional preview: `python render.py -- deer.blend deer.png`.
4. Wrap it for the page: `python3 -c "import base64;b=open('mechs.bin','rb').read();open('../../mechs.js','w').write('window.AX_MECHS=\"'+base64.b64encode(b).decode()+'\";\n')"`
