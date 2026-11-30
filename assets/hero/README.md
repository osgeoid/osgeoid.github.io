# Home page hero image

`hero.jpg` is the background of the home page hero (`$hero-photo` in
`assets/css/custom.scss`). The credit on the page is the `.hero-credit` block in
`en/index.qmd` and `id/index.qmd`.

## Source and licence

Gunung Gede-Pangrango, West Java: a cloud-free true-colour composite of
Copernicus Sentinel-2 Level-2A imagery, 2023 dry season (12 scenes from
13 July to 26 October 2023, tile 48MYT), 10 m resolution, 18 x 9.5 km
(UTM 48S, EPSG:32748, bounds 712048, 9245366, 730048, 9254866).

Data: Copernicus Sentinel-2, accessed through the Earth Search STAC catalogue
(https://earth-search.aws.element84.com/v1, collection `sentinel-2-l2a`),
Registry of Open Data on AWS. The credit used on the page is:

> Contains modified Copernicus Sentinel data 2023

## How it was made

`source/` holds the scripts, run with Python, rasterio, pystac-client, numpy
and Pillow:

1. `search.py` finds dry-season scenes (May to October, 2022 to 2025) and
   scores how much of the window is clear, from each scene's scene
   classification (SCL) band. It writes `scenes.json`.
2. `composite.py` takes the 2023 scenes that are at least 60% clear, masks
   cloud, cloud shadow and cirrus with SCL (grown by 3 pixels), drops
   observations whose blue band is more than 120 DN above the darkest valid
   one (haze and thin cloud that SCL misses), takes the per-pixel median, and
   applies a percentile stretch (0.5 to 99.7) with gamma 0.8 and a small
   saturation lift.
3. `hero.jpg` is that image saved as JPEG (quality 80).

`winutil.py` replaces `rasterio.windows.from_bounds`, which crashed in the
build environment (`numpy.linalg.solve` missing a LAPACK symbol).
