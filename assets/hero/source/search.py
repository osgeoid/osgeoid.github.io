"""Step 1: find Sentinel-2 L2A scenes over Gunung Gede-Pangrango and score how
clear each is inside the hero window, using the scene classification (SCL)."""
import json, os, sys, faulthandler
faulthandler.enable()
import numpy as np, rasterio
from winutil import window_from_bounds
from pyproj import Transformer
from pystac_client import Client

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
OUT = os.path.dirname(os.path.abspath(__file__))
# Hero window: 18 x 9.5 km (about 1.9:1 like the hero), centred east of
# Gede's crater so both summits and the Cianjur farmland are in frame.
LON, LAT, W, H = 107.00, -6.78, 18000, 9500
to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32748", always_xy=True)
cx, cy = to_utm.transform(LON, LAT)
bounds = (cx - W / 2, cy - H / 2, cx + W / 2, cy + H / 2)
to_ll = Transformer.from_crs("EPSG:32748", "EPSG:4326", always_xy=True)
ll = to_ll.transform_bounds(*bounds)

cat = Client.open("https://earth-search.aws.element84.com/v1")
items = list(cat.search(collections=["sentinel-2-l2a"], bbox=ll,
                        datetime="2022-05-01/2025-10-31",
                        query={"eo:cloud_cover": {"lt": 60}}, max_items=400).items())
items = [i for i in items if i.datetime.month in (5, 6, 7, 8, 9, 10)]
print("candidate scenes:", len(items), file=sys.stderr)

CLEAR = (4, 5, 6)  # vegetation, bare soil, water
rows = []
with rasterio.Env():
    for it in items:
        try:
            with rasterio.open(it.assets["scl"].href) as src:
                if src.crs.to_epsg() != 32748:
                    continue
                scl = src.read(1, window=window_from_bounds(bounds, src.transform), boundless=True, fill_value=0)
        except Exception as e:
            print("skip", it.id, e, file=sys.stderr); continue
        clear = float(np.isin(scl, CLEAR).mean())
        rows.append({"id": it.id, "date": it.datetime.date().isoformat(), "clear": round(clear, 3),
                     "baseline": it.properties.get("s2:processing_baseline"),
                     "red": it.assets["red"].href, "green": it.assets["green"].href,
                     "blue": it.assets["blue"].href, "scl": it.assets["scl"].href})
        print(f"{it.id} clear={clear:.3f}", file=sys.stderr, flush=True)
rows.sort(key=lambda r: -r["clear"])
json.dump({"bounds": bounds, "ll": ll, "scenes": rows}, open(os.path.join(OUT, "scenes.json"), "w"), indent=1)
print("bounds utm", [round(b) for b in bounds], "ll", [round(x, 4) for x in ll])
for r in rows[:15]:
    print(r["date"], r["clear"], r["id"])

sys.stdout.flush(); sys.stderr.flush()
os._exit(0)  # GDAL network threads can hang interpreter exit on Windows
