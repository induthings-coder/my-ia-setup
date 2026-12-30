"""Produce a fresh laboratory /data directory, without contacting Docker."""
import argparse
import json
from pathlib import Path
from profile_lab import read, encode

p = argparse.ArgumentParser()
p.add_argument('directory', type=Path)
p.add_argument('--spec', type=int, choices=[0,2,3,4], default=4)
p.add_argument('--profile', type=Path)
a = p.parse_args()
model = dict(model='/models/Mistral-5-Nano-Preview-MXFP4.basalt',
             alias='mistral5-nano', gpu=0, spec=a.spec)
model.update({'max-context':262144, 'fit-max-tokens':True, 'max-running':1})
if a.profile:
    binary = encode(read(a.profile))
    model['expert-profile'] = '/data/coder.prof'
config = dict(version=2, models=[model], engine={'vram-reserve-mib':2048},
              server={'port':8080})
root = a.directory.resolve()
if root.is_relative_to((Path.home() / 'strata-poc').resolve()):
    p.error("El laboratorio debe estar fuera de strata-poc")
root.mkdir(mode=0o700)
if a.profile:
    (root / 'coder.prof').write_bytes(binary)
(root / 'basalt_config.json').write_text(json.dumps(config, indent=2)+'\n')
