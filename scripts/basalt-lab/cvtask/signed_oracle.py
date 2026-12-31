"""Independent exact expectations for signed-ID ordering and provenance, series 4D."""
from itertools import permutations
import numpy as np
from vsx.segment import segment_view
from vsx.tiling import TileOrigin

# Distinct pixels separated by gaps, with overlapping contributors at x=0.
cases = 0
for ids in [(-7, 0, 5, -12), (100, -2, -500, 33), (-8, -9, -1, -3)]:
    for order in permutations(range(4)):
        positions = [0, 2, 4, 0]
        scores = [2, 4, 7, 3]
        origins = [TileOrigin(ids[i], positions[i], 0) for i in order]
        values = np.array([scores[i] for i in order], dtype=np.int64).reshape(4, 1, 1)
        for threshold in (1, 2):
            left = tuple(sorted([ids[3]] + ([ids[0]] if threshold < 2 else [])))
            expected = [(left, (0, 0), 3.), ((ids[1],), (2, 0), 4.), ((ids[2],), (4, 0), 7.)]
            expected.sort(key=lambda v: v[0][0])
            regions = segment_view(values, origins, (5, 1), threshold, tile_size=1)
            assert [(r.tiles, r.peak_xy, r.peak_score) for r in regions] == expected
            assert [r.region_id for r in regions] == [0, 1, 2]
            cases += 1
assert cases == 144
