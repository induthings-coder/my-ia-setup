"""One isolated process per mutation. Return pytest's status."""
from dataclasses import replace
import sys
import numpy as np
import pytest
import vsx.segment as api

mode = sys.argv[1]
segment = api.segment_view
fuse = api.fuse_tiles


def faulty_fuse(*args, **kwargs):
    if mode == 'smoothing' and kwargs.get('sigma', 0) > 0:
        kwargs['sigma'] = 0.
    return fuse(*args, **kwargs)


def faulty_segment(*args, **kwargs):
    tiles = args[1] if len(args) > 1 else kwargs['tiles']
    if mode == 'signed' and any(t.tile_idx < 0 for t in tiles):
        raise ValueError('negative ID')
    regions = segment(*args, **kwargs)
    if mode == 'precision':
        return [replace(r, mean_score=float(np.float32(r.mean_score))) for r in regions]
    if mode == 'ordering':
        regions = sorted(regions, key=lambda r: (r.tiles[0],r.bbox[0],r.bbox[1]))
        return [replace(r, region_id=i) for i,r in enumerate(regions)]
    return regions


if mode == 'smoothing':
    api.fuse_tiles = faulty_fuse
elif mode != 'baseline':
    api.segment_view = faulty_segment
raise SystemExit(pytest.main(['-q', '-x', '-p', 'no:cacheprovider', 'test_segment.py']))
