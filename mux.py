import os
import socket
import threading
from socketserver import BaseRequestHandler, ThreadingTCPServer

LISTEN_PORT = int(os.environ.get("PORT", "8080"))
WS_PATH = os.environ.get("XRAY_PATH", "/ws")
XRAY_ADDR = ("127.0.0.1", 10000)
HOME_PAGE = (
    b"<!doctype html><html><head><meta charset=\"utf-8\">"
    b"<title>Welcome</title></head><body><h1>Welcome</h1>"
    b"<p>Service is running.</p></body></html>"
)


def relay(src, dst, first=b""):
    try:
        if first:
            dst.sendall(first)
        while True:
            chunk = src.recv(65536)
            if not chunk:
                break
            dst.sendall(chunk)
    except OSError:
        pass
    try:
        dst.shutdown(socket.SHUT_WR)
    except OSError:
        pass


class Handler(BaseRequestHandler):
    def handle(self):
        self.request.settimeout(30)
        buf = b""
        try:
            while b"\r\n\r\n" not in buf:
                chunk = self.request.recv(65536)
                if not chunk:
                    return
                buf += chunk
                if len(buf) > 262144:
                    return
        except OSError:
            return
        head, _, rest = buf.partition(b"\r\n\r\n")
        lines = head.split(b"\r\n")
        try:
            method, target, _version = lines[0].decode("latin1").split(" ", 2)
        except ValueError:
            return
        headers = {}
        for line in lines[1:]:
            if b":" in line:
                k, v = line.decode("latin1").split(":", 1)
                headers[k.strip().lower()] = v.strip()
        path = target.split("?", 1)[0]
        is_ws = (
            method == "GET"
            and path == WS_PATH
            and "websocket" in headers.get("upgrade", "").lower()
        )
        if is_ws:
            self.tunnel(head + b"\r\n\r\n", rest)
        else:
            body = HOME_PAGE
            resp = (
                b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
                + b"Content-Length: "
                + str(len(body)).encode()
                + b"\r\nConnection: close\r\n\r\n"
                + body
            )
            try:
                self.request.sendall(resp)
            except OSError:
                pass

    def tunnel(self, head_bytes, rest):
        try:
            upstream = socket.create_connection(XRAY_ADDR, timeout=10)
        except OSError:
            try:
                self.request.sendall(
                    b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n"
                )
            except OSError:
                pass
            return
        upstream.sendall(head_bytes)
        t = threading.Thread(
            target=relay, args=(self.request, upstream, rest), daemon=True
        )
        t.start()
        relay(upstream, self.request)
        try:
            upstream.close()
        except OSError:
            pass


if __name__ == "__main__":
    ThreadingTCPServer.allow_reuse_address = True
    with ThreadingTCPServer(("0.0.0.0", LISTEN_PORT), Handler) as srv:
        srv.serve_forever()
