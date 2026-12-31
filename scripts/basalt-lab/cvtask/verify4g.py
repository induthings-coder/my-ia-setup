"""Post-review checks. Run only on an isolated CPU copy."""
import json
import numpy as np
from vsx import segment
from vsx.tiling import TileOrigin

def check():
    params = dict(maps=np.full((1,2,2),1e308),tiles=[TileOrigin(-7,0,0)],
                  canvas_size=(2,2),threshold=0,tile_size=2)
    with np.errstate(over='ignore'):
        region, = segment.segment_view(**params)
    assert region.area_px == 4 and region.peak_score == 1e308
    checks = dict(mean_correct=region.mean_score==1e308, mean_inf=bool(np.isinf(region.mean_score)),
                  export=getattr(segment,'TileOrigin',None) is TileOrigin)
    params['maps'] = np.ones((1,2,2))
    for name in ('sigma','gsd_mm'):
        try:
            segment.segment_view(**params,**{name:-(10**400)})
        except (ValueError, OverflowError) as error:
            checks[name] = type(error).__name__
        else:
            checks[name] = 'accepted'
    print(json.dumps(checks))

if __name__ == '__main__':
    check()
