"""Byte relay between a TCP port on 127.0.0.1 and a Unix socket. No HTTP parsing, no logging of payloads.

fwd.py unix-to-tcp <socket path> <tcp port>   host side: accept on the socket, connect to 127.0.0.1:<port>
fwd.py tcp-to-unix <tcp port> <socket path>   sandbox side: listen on 127.0.0.1:<port>, connect to the socket

The sandbox has no network of its own, so this relay is its only way out, and it only reaches the lab server.
"""
import json
import time
import os
import socket
import sys
import threading


def pipe(a, b, side, state, lock, log):
    operation = 'recv'
    error = 0
    try:
        while True:
            operation = 'recv'
            data = a.recv(65536)
            if not data:
                operation = 'eof'
                break
            if log and side == 'lab':
                now = time.monotonic()
                gap = round((now - state['last']) * 1000)
                if state['first_ms'] is None:
                    state['first_ms'] = gap
                else:
                    state['gap_ms'] = max(state['gap_ms'], gap)
                state['last'] = now
            operation = 'send'
            b.sendall(data)
    except OSError as exc:
        error = exc.errno or -1
    finally:
        # Count only the first close. shutdown wakes the opposite reader.
        with lock:
            if not state['closed']:
                state['closed'] = True
                if log:
                    record = dict(ts=time.time(), reader=side, operation=operation, errno=error,
                                  first_ms=state['first_ms'], gap_ms=state['gap_ms'])
                    try:
                        print(json.dumps(record), file=log, flush=True)
                    except OSError:
                        pass
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def serve(listener, connect, log=None):
    while True:
        client, _ = listener.accept()
        try:
            upstream = connect()
        except OSError as exc:
            client.close()
            if log:
                print(json.dumps(dict(ts=time.time(), reader='lab', operation='connect',
                                      errno=exc.errno or -1, first_ms=None, gap_ms=0)), file=log, flush=True)
            continue
        state = dict(last=time.monotonic(), first_ms=None, gap_ms=0, closed=False)
        lock = threading.Lock()
        for x, y, side in ((client, upstream, 'client'), (upstream, client, 'lab')):
            threading.Thread(target=pipe, args=(x, y, side, state, lock, log), daemon=True).start()


def main():
    mode = sys.argv[1]
    if mode == "unix-to-tcp":
        path, port = sys.argv[2], int(sys.argv[3])
        if os.path.exists(path):
            os.unlink(path)
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old = os.umask(0o077)
        listener.bind(path)
        os.umask(old)
        listener.listen(16)

        def connect_lab():
            upstream = socket.create_connection(("127.0.0.1", port), timeout=10)
            # Bound connection setup only. A long prefill or a pause between
            # chunks can exceed 10 s. The agent and window have outer deadlines.
            upstream.settimeout(None)
            return upstream

        serve(listener, connect_lab, open(sys.argv[4], 'a') if len(sys.argv) > 4 else None)
    elif mode == "tcp-to-unix":
        port, path = int(sys.argv[2]), sys.argv[3]
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", port))
        listener.listen(16)

        def connect():
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            s.connect(path)
            return s
        serve(listener, connect)
    else:
        sys.exit("unknown mode")


if __name__ == "__main__":
    main()
