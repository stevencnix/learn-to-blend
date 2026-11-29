"""CC0 assets from Poly Haven (https://polyhaven.com), downloaded on demand and cached on disk.

Poly Haven publishes its textures, HDRIs and models under CC0: free for any use, no attribution required.
Learn to Blender still credits every asset it uses (see CREDITS.md and credits()). Downloads only happen
when Blender's "Allow Online Access" preference is on (or LTB_ALLOW_ONLINE=1 for headless tests).
"""

import json
import os
import urllib.request

import bpy

from . import engine
from . import helpers as H

API = "https://api.polyhaven.com"
_HEADERS = {"User-Agent": "learn-to-blender (Blender extension; CC0 asset download)"}


class OfflineError(RuntimeError):
    pass


def online_ok():
    return bool(getattr(bpy.app, "online_access", False) or os.environ.get("LTB_ALLOW_ONLINE"))


def cache_dir(*parts):
    d = os.path.join(os.path.dirname(engine._progress_path()), "polyhaven", *parts)
    os.makedirs(d, exist_ok=True)
    return d


def _fetch(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    if not online_ok():
        raise OfflineError("Turn on Edit > Preferences > System > Network > Allow Online Access to download "
                           "Poly Haven assets.")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers=_HEADERS), timeout=60) as r, open(tmp, "wb") as f:
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
    os.replace(tmp, path)
    return path


def _json(endpoint, asset_id):
    path = os.path.join(cache_dir("_api"), f"{endpoint}_{asset_id}.json")
    _fetch(f"{API}/{endpoint}/{asset_id}", path)
    with open(path) as f:
        return json.load(f)


def info(asset_id):
    return _json("info", asset_id)


def credits(asset_id):
    """'Name by Author(s), CC0, polyhaven.com/a/<id>'."""
    try:
        i = info(asset_id)
        authors = ", ".join(i.get("authors", {}))
        return f"{i.get('name', asset_id)} by {authors} (CC0) - https://polyhaven.com/a/{asset_id}"
    except Exception:
        return f"{asset_id} (CC0) - https://polyhaven.com/a/{asset_id}"


# ---------------------------------------------------------------------------
# Textures
# ---------------------------------------------------------------------------

MAPS = {"diff": "Diffuse", "rough": "Rough", "nor": "nor_gl", "disp": "Displacement"}


def texture_files(asset_id, res="1k"):
    """{'diff': path, 'rough': path, 'nor': path, 'disp': path} for a Poly Haven texture."""
    files = _json("files", asset_id)
    out = {}
    for key, name in MAPS.items():
        entry = files.get(name, {}).get(res, {})
        f = entry.get("jpg") or entry.get("png")
        if f:
            out[key] = _fetch(f["url"], os.path.join(cache_dir(asset_id, res), os.path.basename(f["url"])))
    return out


def _image(path, non_color):
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    return img


def pbr_material(name, asset_id, res="1k", scale=1.0, tint=None, rough_mult=1.0, box=True):
    """A Principled material from a Poly Haven texture set, mapped by object coordinates.

    box=True uses Box projection, so walls, floors and props need no UVs. `scale` is the texture's
    real-world size in metres (Poly Haven textures are mostly 1-4 m across)."""
    m = bpy.data.materials.get(name)
    if m is not None and m.get("ph_id") == asset_id:
        return m
    files = texture_files(asset_id, res)
    m = H.new_material(name)
    m["ph_id"] = asset_id
    t = m.node_tree
    p = H.principled(m)
    tc = H.node(t, 'ShaderNodeTexCoord', (-1300, 0))
    mp = H.node(t, 'ShaderNodeMapping', (-1100, 0))
    mp.inputs["Scale"].default_value = (1 / scale,) * 3
    t.links.new(tc.outputs["Object" if box else "UV"], mp.inputs["Vector"])

    def tex(key, loc, non_color):
        if key not in files:
            return None
        n = H.node(t, 'ShaderNodeTexImage', loc, key)
        n.image = _image(files[key], non_color)
        if box:
            n.projection, n.projection_blend = 'BOX', 0.25
        t.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    diff = tex("diff", (-800, 300), False)
    rough = tex("rough", (-800, 0), True)
    nor = tex("nor", (-800, -300), True)
    if diff:
        if tint:
            mix = H.node(t, 'ShaderNodeMix', (-450, 300), "tint")
            mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
            H.sock_in(mix, "Factor").default_value = 1.0
            H.sock_in(mix, "B").default_value = (*tint, 1)
            t.links.new(diff.outputs["Color"], H.sock_in(mix, "A"))
            t.links.new(H.sock_out(mix), p.inputs["Base Color"])
        else:
            t.links.new(diff.outputs["Color"], p.inputs["Base Color"])
    if rough:
        if rough_mult != 1.0:
            mul = H.node(t, 'ShaderNodeMath', (-450, 0), "rough mult")
            mul.operation = 'MULTIPLY'
            mul.inputs[1].default_value = rough_mult
            t.links.new(rough.outputs["Color"], mul.inputs[0])
            t.links.new(mul.outputs[0], p.inputs["Roughness"])
        else:
            t.links.new(rough.outputs["Color"], p.inputs["Roughness"])
    if nor:
        nm = H.node(t, 'ShaderNodeNormalMap', (-450, -300))
        t.links.new(nor.outputs["Color"], nm.inputs["Color"])
        t.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    return m


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

def model_file(asset_id, res="1k"):
    """Download a model's .blend and its textures; returns the .blend path."""
    files = _json("files", asset_id)
    entry = files["blend"][res]["blend"]
    folder = cache_dir(asset_id, res)
    for rel, inc in entry.get("include", {}).items():
        _fetch(inc["url"], os.path.join(folder, rel))
    return _fetch(entry["url"], os.path.join(folder, os.path.basename(entry["url"])))


def model(asset_id, coll, res="1k"):
    """Append a Poly Haven model's objects into `coll`. Re-uses meshes already imported in this file.

    Returns the list of new objects (meshes first). Image paths are made absolute and packed, so the
    asset keeps working wherever the .blend is saved."""
    existing = [o for o in bpy.data.objects if o.get("ph_id") == asset_id and o.type == 'MESH']
    if existing:
        out = []
        for src in existing:
            if src.parent is not None and src.parent.get("ph_id") == asset_id:
                continue
            o = src.copy()
            coll.objects.link(o)
            out.append(o)
        return out
    path = model_file(asset_id, res)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    folder = os.path.dirname(path)
    out = []
    for o in dst.objects:
        if o is None:
            continue
        o["ph_id"] = asset_id
        coll.objects.link(o)
        out.append(o)
    for img in bpy.data.images:
        fp = img.filepath
        if fp and not img.packed_file and not os.path.exists(bpy.path.abspath(fp)):
            cand = os.path.join(folder, "textures", os.path.basename(fp))
            if os.path.exists(cand):
                img.filepath = cand
        if img.filepath and folder in bpy.path.abspath(img.filepath) and not img.packed_file:
            try:
                img.pack()
            except RuntimeError:
                pass
    out.sort(key=lambda o: o.type != 'MESH')
    return out


# ---------------------------------------------------------------------------
# MakeHuman community asset packs (CC0) for MPFB
# ---------------------------------------------------------------------------

MH_PACKS = ["makehuman_system_assets", "shirts01", "pants01", "suits01", "hair01"]
_MH_URLS = ("https://files.makehumancommunity.org/asset_packs/{0}/{0}_cc0.zip",
            "https://files2.makehumancommunity.org/asset_packs/{0}/{0}_cc0.zip")


def makehuman_pack(name):
    """Download one CC0 MakeHuman asset pack zip (main site, then the official mirror)."""
    path = os.path.join(cache_dir("makehuman"), f"{name}_cc0.zip")
    if os.path.exists(path) and os.path.getsize(path) > 100000:
        return path
    last = None
    for url in _MH_URLS:
        try:
            if os.path.exists(path):
                os.remove(path)
            return _fetch(url.format(name), path)
        except OfflineError:
            raise
        except Exception as e:          # e.g. 429 Too Many Requests: try the mirror
            last = e
    raise RuntimeError(f"Could not download {name}: {last}")


def makehuman_packs():
    return [makehuman_pack(n) for n in MH_PACKS]


def mpfb_data_dir():
    """Where MPFB keeps user assets (its preference, or the default config folder)."""
    try:
        p = bpy.context.preferences.addons["bl_ext.user_default.mpfb"].preferences.mpfb_user_data
        if p:
            return os.path.join(p, "data")
    except Exception:
        pass
    return os.path.join(bpy.utils.user_resource('CONFIG'), "mpfb", "data")


def install_makehuman_packs():
    """Download the packs and unpack them into MPFB's data folder (what 'Load pack from zip file' does)."""
    import zipfile
    dest = mpfb_data_dir()
    os.makedirs(dest, exist_ok=True)
    for z in makehuman_packs():
        with zipfile.ZipFile(z) as f:
            f.extractall(dest)
    return dest


# ---------------------------------------------------------------------------
# HDRIs
# ---------------------------------------------------------------------------

def hdri_file(asset_id, res="1k"):
    """Download a Poly Haven HDRI (.hdr) and return its path."""
    files = _json("files", asset_id)
    f = files["hdri"][res]["hdr"]
    return _fetch(f["url"], os.path.join(cache_dir(asset_id, res), os.path.basename(f["url"])))
