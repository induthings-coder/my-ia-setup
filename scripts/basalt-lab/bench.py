"""Offline evaluator for synthetic SQL runs. No network or service controls."""
import argparse
import json
import math
from pathlib import Path
import random
import sqlite3
from statistics import median

PROMPT = """Devuelve exclusivamente una consulta SQLite SELECT, sin Markdown.
Tabla event(id INTEGER PRIMARY KEY, device INTEGER NOT NULL, ts INTEGER NOT NULL,
value INTEGER, ok INTEGER NOT NULL). Para cada device con al menos un evento
válido (ok=1 y value no nulo), devuelve device e id de su último evento válido.
Desempata ts iguales por el mayor id. Ordena por device ascendente.
Puedes usar CTE, MAX y ROW_NUMBER. No uses otras funciones."""
METRICS = ('wall_s','ttft_s','tps','vram_mib','ram_mib','swap_mib')


def check(sql):
    if not isinstance(sql, str) or len(sql) > 4096:
        return False

    def authorize(action, a, b, db, source):
        if (action == sqlite3.SQLITE_SELECT or
                (action == sqlite3.SQLITE_READ and a == 'event') or
                (action == sqlite3.SQLITE_FUNCTION and b in ('max','row_number'))):
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    conn = sqlite3.connect(':memory:', cached_statements=0)
    conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 65536)
    conn.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 40)
    conn.execute("pragma temp_store=memory")
    conn.execute("create table event(id integer primary key, device integer not null,"
                 "ts integer not null,value integer,ok integer not null)")
    rng = random.Random(1729)
    try:
        for i in range(32):
            rows = [(j, rng.randrange(-2,6), rng.randrange(-2,3),
                     rng.choice([None,0,1,-1]), rng.randrange(2)) for j in range(i*2)]
            best = {}
            for ident, dev, ts, value, ok in rows:
                if ok and value is not None:
                    best[dev] = max((ts, ident), best.get(dev, (ts, ident)))
            expected = sorted((dev, pair[1]) for dev, pair in best.items())
            conn.execute("delete from event")
            conn.executemany("insert into event values (?,?,?,?,?)", rows)
            budget = iter(range(200))
            conn.set_progress_handler(lambda: next(budget, None) is None, 1000)
            conn.set_authorizer(authorize)
            result = conn.execute(sql).fetchmany(len(expected)+1)
            conn.set_authorizer(None)
            conn.set_progress_handler(None, 0)
            if result != expected:
                return False
        return True
    except (sqlite3.Error, ValueError, UnicodeError):
        return False
    finally:
        conn.close()


def report(path):
    runs = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        key = r['variant'], r['cache'], r['rep']
        if (key in runs or key[0] not in ('A','B') or key[1] not in ('cold','warm')
                or type(key[2]) != int or key[2] < 1 or
                any(type(r[m]) not in (int,float) or not math.isfinite(r[m])
                    or r[m] < 0 for m in METRICS) or r['ttft_s'] > r['wall_s']):
            raise ValueError("registro inválido o duplicado")
        r['pass'] = check(r.pop('sql'))
        runs[key] = r
    reps = {k[2] for k in runs}
    if len(reps) < 3 or len(runs) != 4*len(reps):
        raise ValueError("faltan repeticiones emparejadas")
    for cache in ('cold','warm'):
        for variant in ('A','B'):
            group = [runs[variant,cache,i] for i in reps]
            print(cache, variant, sum(r['pass'] for r in group), '/', len(group))
            for m in METRICS:
                v = [r[m] for r in group]
                print(m, min(v), median(v), max(v))
        if all(runs[v,cache,i]['pass'] for v in 'AB' for i in reps):
            print("Mediana de segundos B menos A", median(
                runs['B',cache,i]['wall_s'] - runs['A',cache,i]['wall_s'] for i in reps))
        else:
            print("Comparación sin validar por fallo funcional")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('results', nargs='?', type=Path)
    args = parser.parse_args()
    if args.results:
        report(args.results)
    else:
        print(PROMPT)
