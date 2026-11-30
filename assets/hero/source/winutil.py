"""Read window from map bounds without rasterio.windows.from_bounds, which
calls numpy.linalg.solve; that crashes in this environment (missing LAPACK
symbol, Windows code 0xc06d007f). Valid for north-up grids only."""
import math
from rasterio.windows import Window

def window_from_bounds(bounds, transform):
    left, bottom, right, top = bounds
    a, _, c, _, e, f = transform.a, transform.b, transform.c, transform.d, transform.e, transform.f
    col0 = (left - c) / a
    row0 = (top - f) / e
    col1 = (right - c) / a
    row1 = (bottom - f) / e
    return Window(math.floor(col0), math.floor(row0), round(col1 - col0), round(row1 - row0))
