"""Copy stdin to <out> line by line and write the arrival time of each line to <out>.ts (one float per line)."""
import sys
import time

with open(sys.argv[1], "x") as out, open(sys.argv[1] + ".ts", "x") as ts:
    for line in sys.stdin:
        ts.write(f"{time.time():.3f}\n")
        out.write(line)
        out.flush()
        ts.flush()
