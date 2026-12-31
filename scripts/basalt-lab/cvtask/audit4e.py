"""Small independent CPU oracle for 4D. Scalar interpolation and flood fill."""
import math
import random

import numpy as np
from scipy.ndimage import gaussian_filter
import vsx.segment as api
from vsx.tiling import TileOrigin


def reference(maps, tiles, width, height, size, sigma, threshold, minimum):
    canvas = np.full((height, width), -np.inf)
    owners = {}
    grid = maps.shape[1]

    def weights(p):
        s = min(grid - 1, max(0, (p + .5) / (size // grid) - .5))
        i = int(s)
        return [(i, 1 - (s-i)), (min(grid-1, i+1), s-i)]

    for matrix, tile in zip(maps, tiles):
        image = np.array([[sum(float(matrix[i,j])*a*b for i,a in weights(y)
                               for j,b in weights(x)) for x in range(size)] for y in range(size)])
        if sigma:
            image = gaussian_filter(image, sigma, mode='nearest', truncate=4.)
        for (y,x), value in np.ndenumerate(image):
            p = (y + tile.y0, x + tile.x0)
            canvas[p] = max(canvas[p], value)
            if value > threshold:
                owners.setdefault(p, set()).add(tile.tile_idx)

    remaining = set(owners)
    groups = []
    while remaining:
        todo = [remaining.pop()]
        region = set(todo)
        while todo:
            y,x = todo.pop()
            for u in range(y-1,y+2):
                for v in range(x-1,x+2):
                    if (u,v) in remaining:
                        remaining.remove((u,v))
                        region.add((u,v))
                        todo.append((u,v))
        if len(region) < minimum:
            continue
        ids = tuple(sorted(set.union(*(owners[p] for p in region))))
        peak = min(region, key=lambda p: (-canvas[p], p))
        ys,xs = zip(*region)
        box = (min(xs),min(ys),max(xs)+1,max(ys)+1)
        key = (ids[0], min(ys), min(xs), min(region)[1])
        groups.append((key, box, ids, peak[::-1], len(region), canvas[peak],
                       math.fsum(canvas[p] for p in region)/len(region)))
    return canvas, sorted(groups)


def trial(rng):
    grid = rng.randint(1,5)
    size = grid * rng.choice([1,2,4])
    w,h = size+rng.randint(0,12), size+rng.randint(0,12)
    ids = rng.sample(range(-24,25), rng.randint(1,6))
    origins = [TileOrigin(k,rng.randint(0,w-size),rng.randint(0,h-size)) for k in ids]
    maps = np.array([rng.randint(-5,9) for _ in range(len(ids)*grid**2)],
                    dtype=rng.choice([np.int64,np.float32,np.float64])).reshape(len(ids),grid,grid)
    saved = maps.copy()
    sigma = rng.choice([0., .6, 1.25])
    cut = rng.choice([-.317, 2.317, 4.317])
    minimum = rng.randint(1,6)
    expected, groups = reference(maps,origins,w,h,size,sigma,cut,minimum)
    params = dict(sigma=sigma,tile_size=size)
    canvas = api.fuse_tiles(maps,origins,(w,h),**params)
    assert canvas.dtype == np.float64 and np.allclose(canvas,expected,rtol=1e-12,atol=1e-12)
    params.update(threshold=cut,min_area_px=minimum,gsd_mm=.25)
    actual = api.segment_view(maps,origins,(w,h),**params)
    assert actual == api.segment_view(maps[::-1],origins[::-1],(w,h),**params)
    assert np.array_equal(saved,maps) and len(actual) == len(groups)
    for i,(r,(_,box,ids,peak,n,value,mean)) in enumerate(zip(actual,groups)):
        assert (r.region_id,r.bbox,r.tiles,r.peak_xy,r.area_px) == (i,box,ids,peak,n)
        assert all(type(v) is int for v in (*r.bbox,*r.tiles,*r.peak_xy,r.area_px,r.region_id))
        assert all(type(v) is float for v in (r.mean_score,r.peak_score,r.area_mm2))
        assert np.allclose([r.peak_score,r.mean_score,r.area_mm2],[value,mean,n/16],
                           rtol=1e-12,atol=1e-12)


if __name__ == '__main__':
    rng = random.Random(41027)
    for _ in range(500):
        trial(rng)
