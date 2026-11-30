"""Step 2: cloud-free true-colour composite of Gunung Gede-Pangrango from the
clearest 2023 dry-season Sentinel-2 L2A scenes (Earth Search, AWS open data).
Clouds, cloud shadows and cirrus are masked with each scene's SCL band (grown by
3 pixels); the per-pixel median of the remaining pixels is the composite."""
import json, os, sys, faulthandler
faulthandler.enable()
import numpy as np, rasterio
from PIL import Image
from winutil import window_from_bounds

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
HERE = os.path.dirname(os.path.abspath(__file__))
meta = json.load(open(os.path.join(HERE, "scenes.json")))
bounds = meta["bounds"]
scenes = [s for s in meta["scenes"] if s["date"].startswith("2023") and s["clear"] >= 0.6][:12]
print("using:", [(s["date"], s["clear"]) for s in scenes], flush=True)

def read(href, res):
    with rasterio.open(href) as src:
        return src.read(1, window=window_from_bounds(bounds, src.transform), boundless=True, fill_value=0)

def grow(mask, n):
    out = mask.copy()
    for _ in range(n):
        g = out.copy()
        g[1:, :] |= out[:-1, :]; g[:-1, :] |= out[1:, :]
        g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]
        out = g
    return out

stack, valid = [], []
for s in scenes:
    rgb = np.stack([read(s[b], 10) for b in ("red", "green", "blue")]).astype("float32")
    scl = read(s["scl"], 20)
    scl = np.repeat(np.repeat(scl, 2, axis=0), 2, axis=1)[: rgb.shape[1], : rgb.shape[2]]
    bad = np.isin(scl, (0, 1, 3, 8, 9, 10, 11))
    ok = ~grow(bad, 3) & (rgb.min(axis=0) > 0)
    print(s["date"], "usable", round(float(ok.mean()), 3), flush=True)
    stack.append(rgb); valid.append(ok)

stack = np.stack(stack)                      # scene, band, y, x
valid = np.stack(valid)                      # scene, y, x
# Haze and thin cloud that SCL misses raise the blue band. Keep, per pixel,
# only observations whose blue is within 120 DN of the darkest valid blue.
blue = np.where(valid, stack[:, 2], np.inf)
min_blue = blue.min(axis=0)
valid &= blue <= (min_blue + 120)
data = np.where(valid[:, None], stack, np.nan)
comp = np.nanmedian(data, axis=0)            # band, y, x
hole = np.isnan(comp[0])
print("pixels with no clear observation:", int(hole.sum()), flush=True)
comp = np.where(np.isnan(comp), stack[0], comp)   # fall back to the clearest scene

refl = comp / 10000.0                        # only used for a percentile stretch
np.save(os.path.join(HERE, "composite_refl.npy"), refl)
lo, hi = np.percentile(refl, 0.5), np.percentile(refl, 99.7)
img = np.clip((refl - lo) / (hi - lo), 0, 1) ** 0.8
# gentle saturation lift around the per-pixel grey
grey = img.mean(axis=0, keepdims=True)
img = np.clip(grey + (img - grey) * 1.15, 0, 1)
out = (img.transpose(1, 2, 0) * 255 + 0.5).astype("uint8")
Image.fromarray(out).save(os.path.join(HERE, "gede-pangrango-s2-2023.png"))
print("saved", out.shape, "stretch", round(float(lo), 4), round(float(hi), 4), flush=True)
sys.stdout.flush(); os._exit(0)
