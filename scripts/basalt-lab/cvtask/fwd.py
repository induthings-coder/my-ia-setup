"""Byte relay between a TCP port on 127.0.0.1 and a Unix socket. No HTTP parsing, no logging of payloads.

fwd.py unix-to-tcp <socket path> <tcp port>   host side: accept on the socket, connect to 127.0.0.1:<port>
fwd.py tcp-to-unix <tcp port> <socket path>   sandbox side: listen on 127.0.0.1:<port>, connect to the socket

The sandbox has no network of its own, so this relay is its only way out, and it only reaches the lab server.
"""
import os
import socket
import sys
import threading


def pipe(a, b):
    try:
        while True:
            data = a.recv(65536)
            if not data:
                break
            b.sendall(data)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def serve(listener, connect):
    while True:
        client, _ = listener.accept()
        try:
            upstream = connect()
        except OSError:
            client.close()
            continue
        for x, y in ((client, upstream), (upstream, client)):
            threading.Thread(target=pipe, args=(x, y), daemon=True).start()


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

        serve(listener, connect_lab)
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
