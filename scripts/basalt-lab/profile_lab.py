"""Mistral 5 Nano v1 full profiles and single-card verification traces."""
import argparse
from collections import Counter, OrderedDict
import hashlib
import json
from pathlib import Path
import struct

L, E = 29, 512
N = L * E
HEADER = struct.pack("<5I", 1, L, E, N, N)
FACTORY = Path.home() / "strata-poc/basalt/v0.12.0/data/profiles/mistral5-72x512.prof"


def encode(pairs):
    if len(pairs) != N:
        raise ValueError("perfil incompleto")
    inverse = [-1] * N
    raw = bytearray(HEADER)
    for i, (l, e) in enumerate(pairs):
        if not (0 <= l < L and 0 <= e < E) or inverse[l * E + e] != -1:
            raise ValueError("par inválido o repetido")
        inverse[l * E + e] = i
        raw.extend(struct.pack("<HH", l, e))
    return bytes(raw) + struct.pack(f"<{N}i", *inverse)


def read(path):
    raw = path.read_bytes()
    if len(raw) != 20 + 8 * N or raw[:20] != HEADER:
        raise ValueError("longitud o cabecera v1 incorrecta")
    pairs = list(struct.iter_unpack("<HH", raw[20:20 + 4*N]))
    if encode(pairs) != raw:
        raise ValueError("tabla inversa incorrecta")
    return pairs


def windows(path):
    with path.open() as f:
        for i, line in enumerate(f, 1):
            flag, rows, k, *data = map(int, line.split())
            if (flag not in (0, 1) or not 1 <= rows <= 1024 or not 1 <= k <= 16
                    or len(data) != rows * (1 + 28*k) or not line.endswith("\n")
                    or any(v not in (0, 1) for v in data[:rows])
                    or any(e < -1 or e >= E for e in data[rows:])):
                raise ValueError(f"ventana incorrecta {i}")
            if flag:
                for l in range(28):
                    start = rows + l * rows * k
                    yield l, [(e, data[j//k]) for j, e in enumerate(
                        data[start:start + rows*k]) if e >= 0]


def rank(base, score):
    # Keep factory interleaving and break ties with factory order.
    queues = [iter(sorted([p for p in base if p[0] == l], key=lambda p: -score(*p)))
              for l in range(L)]
    return [next(queues[l]) for l, _ in base]


def train(base, path):
    kept, other, unique = Counter(), Counter(), Counter()
    for l, events in windows(path):
        unique.update({(l, e) for e, _ in events})
        for e, keep in events:
            (kept if keep else other)[l, e] += 1
    if any(not sum(kept[l, e] for e in range(E)) for l in range(28)):
        raise ValueError("faltan filas conservadas")
    return rank(base, lambda l,e: kept[l,e]), {
        key: [[counts[l, e] for e in range(E)] for l in range(28)]
        for key, counts in [('kept', kept), ('unmarked', other), ('unique', unique)]}


def simulate(pairs, path, slots):
    if len(slots) != 28 or not all(0 < n <= E for n in slots):
        raise ValueError("se requieren 28 capacidades")
    fixed = [[e for layer, e in pairs if layer == l][:n] for l, n in enumerate(slots)]
    cache = [OrderedDict.fromkeys(reversed(es)) for es in fixed]
    fixed = list(map(set, fixed))
    stats = [Counter(), Counter()]
    window = 0
    for l, events in windows(path):
        stat = stats[int(window >= 64)]
        ids = dict.fromkeys(e for e, _ in events)
        c = cache[l]
        stat.update(total=len(ids), static=sum(e in fixed[l] for e in ids),
                    lru=sum(e in c for e in ids))
        for e in ids:
            c[e] = None
            c.move_to_end(e)
            if len(c) > slots[l]:
                c.popitem(last=False)
        window += l == 27
    if not sum(s['total'] for s in stats):
        raise ValueError("traza vacía")
    return dict(first64=stats[0], later=stats[1])


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base", type=Path, default=FACTORY)
    p.add_argument("--train", type=Path)
    p.add_argument("--holdout", type=Path)
    p.add_argument("--slots", help="28 capacidades separadas por coma")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    base = read(a.base)
    print("v1", len(base), digest(a.base))
    if not a.train:
        if a.holdout or a.out or a.slots:
            p.error("falta --train")
        return
    if not a.out:
        p.error("falta --out (directorio nuevo)")
    candidate, hist = train(base, a.train)
    report = dict(train=digest(a.train), base=digest(a.base))
    if a.holdout:
        report['holdout'] = digest(a.holdout)
        if report['holdout'] == report['train'] or not a.slots:
            p.error("trazas idénticas o faltan capacidades")
        slots = list(map(int, a.slots.split(',')))
        report.update(slots=slots, A=simulate(base, a.holdout, slots),
                      B=simulate(candidate, a.holdout, slots))
    a.out.mkdir(mode=0o700)
    profile = a.out / "coder.prof"
    profile.write_bytes(encode(candidate))
    read(profile)
    report['profile'] = digest(profile)
    for name, data in [('hist', hist), ('report', report)]:
        (a.out / (name + '.json')).write_text(json.dumps(data))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
