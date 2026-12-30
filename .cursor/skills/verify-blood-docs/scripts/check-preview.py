"""Drives `blood-docs preview` with raw requests: check-preview.py BLOOD_DOCS. Works in a new folder that it removes again."""
import os, re, signal, socket, subprocess, sys, tempfile, time

BIN = os.path.abspath(sys.argv[1])
SECRET = b"never serve this"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text if isinstance(text, bytes) else text.encode())


class Preview:
    """A running server. Leaving the block kills it, whatever happened."""

    def __init__(self, *args, cwd):
        self.process = subprocess.Popen([BIN, "preview", *args], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.line = self.process.stdout.readline()
        found = re.fullmatch(r"Serving (\S+) at http://127\.0\.0\.1:(\d+)(/\S*) \(Ctrl-C stops it\)\n", self.line)
        if not found:
            self.process.kill()
            raise SystemExit(f"FAIL no address: {self.line!r} {self.process.stderr.read()!r}")
        self.folder, self.port, self.base = found[1], int(found[2]), found[3]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.process.kill()
        self.process.wait()

    def connect(self):
        return socket.create_connection(("127.0.0.1", self.port), timeout=25)

    def send(self, data):
        """Everything the server answers until it closes the connection."""
        with self.connect() as s:
            try:
                s.sendall(data)
                s.shutdown(socket.SHUT_WR)
            except OSError:
                pass  # It may refuse a request before all of it was sent.
            return read_all(s)

    def get(self, path, method="GET", host=None, extra=""):
        raw = self.send(f"{method} {path} HTTP/1.1\r\nHost: {host or f'127.0.0.1:{self.port}'}\r\n{extra}Connection: close\r\n\r\n".encode())
        head, _, body = raw.partition(b"\r\n\r\n")
        lines = head.decode("latin1").split("\r\n")
        return int(lines[0].split()[1]), {k.lower(): v.strip() for k, v in (l.split(":", 1) for l in lines[1:])}, body

    def stop(self, how):
        begin = time.monotonic()
        self.process.send_signal(how)
        code = self.process.wait(timeout=10)
        return code, time.monotonic() - begin


def read_all(s):
    out = b""
    try:
        while part := s.recv(65536):
            out += part
    except ConnectionResetError:
        pass
    return out


def check(ok, what):
    if not ok:
        raise SystemExit(f"FAIL {what}")
    print("ok", what)


def run(*args, cwd):
    return subprocess.run([BIN, *args], cwd=cwd, capture_output=True, text=True, timeout=60)


def main(root):
    project = root + "/site"
    write(project + "/blood-docs.toml", 'title = "Kestrel"\nbase_path = "/kestrel"\n')
    write(project + "/docs/index.md", "# Home\n\n[install](guides/install.md)\n")
    write(project + "/docs/guides/install.md", "# Install\n")
    write(project + "/docs/logo.svg", '<svg xmlns="http://www.w3.org/2000/svg"/>')
    write(project + "/docs/big.bin", os.urandom(3_000_000))
    write(root + "/secret.txt", SECRET)

    early = run("preview", "site", cwd=root)
    check(early.returncode == 1 and "blood-docs build" in early.stderr and early.stdout == "", "a folder without a site names the command to run")
    check(run("preview", "--port", "x", cwd=root).returncode == 2, "a wrong port is a usage error")
    check(run("build", "site", cwd=root).returncode == 0, "the site builds")
    os.symlink(root + "/secret.txt", project + "/dist/link.txt")
    os.symlink(root, project + "/dist/up")

    with Preview("site", "--port", "0", cwd=root) as p:
        check(p.base == "/kestrel/" and p.folder == "site/dist", "one line says what is served and where")
        # Choosing a route for UDP sends nothing, but tells this machine's address in its network.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            try:
                s.connect(("192.0.2.1", 9))
                others = ["127.0.0.2", s.getsockname()[0]]
            except OSError:
                others = ["127.0.0.2"]
        for address in others:
            try:
                socket.create_connection((address, p.port), timeout=3).close()
                check(False, f"{address} must not be served")
            except OSError:
                pass
        check(True, f"no other address of this machine is served ({len(others)} tried)")

        # It sends one byte a second and never finishes. The other checks run in the meantime.
        slow, began = p.connect(), time.monotonic()
        slow.sendall(b"GET / HT")

        status, head, body = p.get("/kestrel/guides/install/")
        with open(project + "/dist/guides/install/index.html", "rb") as f:
            page = f.read()
        check(status == 200 and body == page and head["content-type"] == "text/html; charset=utf-8", "a page has the bytes of its file")
        check(head["cache-control"] == "no-cache" and int(head["content-length"]) == len(page), "its length and caching are right")
        again = p.get("/kestrel/guides/install/", extra=f"If-None-Match: {head['etag']}\r\n")
        check(again[0] == 304 and again[2] == b"", "a page the browser has is not sent again")
        same = p.get("/kestrel/guides/install/", method="HEAD")
        check(same[0] == 200 and same[2] == b"" and same[1]["content-length"] == head["content-length"], "HEAD has the headers alone")
        with open(project + "/docs/big.bin", "rb") as f:
            check(p.get("/kestrel/big.bin")[2] == f.read(), "a file of 3 MB arrives whole")
        check(p.get("/kestrel/logo.svg")[1]["content-type"] == "image/svg+xml", "an image has its type")
        check(p.get("/kestrel/assets/bdocs-search/search.bin")[0] == 200, "the search index is served")
        for path, to in [("/", "/kestrel/"), ("/kestrel", "/kestrel/"), ("/kestrel/guides/install?a=1", "/kestrel/guides/install/?a=1")]:
            status, head, _ = p.get(path)
            check(status == 302 and head["location"] == to, f"{path} leads to {to}")
        check(p.get("/kestrel/none/")[0] == 404 and p.get("/guides/install/")[0] == 404, "unknown addresses are 404")
        write(project + "/dist/404.html", "<h1>Lost</h1>")
        status, head, body = p.get("/kestrel/none/")
        check(status == 404 and body == b"<h1>Lost</h1>" and head["content-type"].startswith("text/html"), "the site's own 404 page is used")

        for path in [
            "/../secret.txt", "/kestrel/../../secret.txt", "/kestrel/%2e%2e/%2e%2e/%2e%2e/secret.txt", "/kestrel/..%2f..%2f..%2fsecret.txt", "/kestrel/..\\..\\..\\secret.txt",
            "/kestrel/..%5c..%5csecret.txt", "/kestrel/%252e%252e/%252e%252e/secret.txt", "/kestrel/" + root + "/secret.txt", "/kestrel/%2f" + root[1:].replace("/", "%2f") + "%2fsecret.txt",
            "/kestrel/link.txt", "/kestrel/up/secret.txt", "/kestrel/.blood-docs-files", "/kestrel/%2eblood-docs-files", "/kestrel/index.html%00.txt",
        ]:
            status, _, body = p.get(path)
            check(status in (400, 404) and SECRET not in body and b"blake3" not in body, f"refused: {path.replace(root, 'ROOT')}")
        for host in ["evil.example", f"evil.example:{p.port}", "localhost.evil.example", "0.0.0.0", "127.0.0.2"]:
            check(p.get("/kestrel/", host=host)[0] == 403, f"refused: Host {host}")
        check(p.get("/kestrel/", host="localhost")[0] == 200 and p.get("/kestrel/", host="[::1]:1")[0] == 200, "names of this machine are fine")
        check(b"Home" not in p.send(f"GET http://evil.example/kestrel/ HTTP/1.1\r\nHost: evil.example\r\n\r\n".encode()), "a foreign name in the first line is refused")

        host = b"Host: localhost\r\n"
        for what, data, allowed in [
            ("noise", os.urandom(4096), (b"400",)), ("an empty line", b"\r\n\r\n", (b"400",)), ("TLS", b"\x16\x03\x01\x02\x00\x01\x00\x01\xfc\x03\x03" + bytes(500), (b"400",)),
            ("no Host", b"GET / HTTP/1.1\r\n\r\n", (b"400", b"403")), ("two Hosts", b"GET / HTTP/1.1\r\nHost: localhost\r\nHost: evil.example\r\n\r\n", (b"400",)),
            ("NUL in the path", b"GET /kestrel/index.html\x00 HTTP/1.1\r\n" + host + b"\r\n", (b"400",)), ("an unknown method", b"BREW / HTTP/1.1\r\n" + host + b"\r\n", (b"501", b"405", b"400")),
            ("a long first line", b"GET /" + b"a" * 100_000 + b" HTTP/1.1\r\n" + host + b"\r\n", (b"414", b"431", b"400")), ("a long header", b"GET / HTTP/1.1\r\n" + host + b"X: " + b"a" * 100_000 + b"\r\n\r\n", (b"431", b"400")),
            ("many headers", b"GET / HTTP/1.1\r\n" + host + b"X: a\r\n" * 5000 + b"\r\n", (b"431", b"400")), ("a large body", b"POST / HTTP/1.1\r\n" + host + b"Content-Length: 99999999999\r\n\r\n", (b"413", b"400")),
            ("two lengths", b"POST / HTTP/1.1\r\n" + host + b"Content-Length: 1\r\nContent-Length: 2\r\n\r\nab", (b"400",)), ("a broken escape", b"GET /kestrel/%zz HTTP/1.1\r\n" + host + b"\r\n", (b"400", b"404")),
        ]:
            got = p.send(data)
            # A connection that is closed without an answer is fine too, as long as the server goes on.
            code = got.split(b" ", 2)[1] if got.startswith(b"HTTP/1.") else b""
            check(not got or code in allowed, f"broken request: {what} ({code.decode() or 'closed'})")
            check(p.get("/kestrel/")[0] == 200, "  and the server goes on")

        with p.connect() as s:
            s.sendall((f"GET /kestrel/ HTTP/1.1\r\nHost: localhost\r\n\r\n" * 2 + "GET /kestrel/none HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n").encode())
            check(re.findall(rb"HTTP/1\.1 (\d+)", read_all(s)) == [b"200", b"200", b"404"], "several requests on one connection are answered in order")

        many = []
        for _ in range(300):
            try:
                many.append(p.connect())
            except OSError:
                break
        for s in many:
            s.close()
        time.sleep(0.5)
        check(p.get("/kestrel/")[0] == 200, f"{len(many)} connections at once do no harm")

        slow.settimeout(1)
        ended = False
        while time.monotonic() - began < 25 and not ended:
            try:
                slow.sendall(b"P")
                ended = slow.recv(1000) in (b"",) or True
            except socket.timeout:
                pass
            except OSError:
                ended = True
        took = time.monotonic() - began
        check(ended and 10 < took < 20, f"a client that never finishes is cut off after {took:.0f} s")
        slow.close()

        idle = p.connect()
        idle.sendall(b"GET /kestrel/ HTTP/1.1\r\nHost: localhost\r\n\r\n")
        idle.recv(100)
        code, took = p.stop(signal.SIGINT)
        check(code == 0 and took < 3, f"Ctrl-C ends it with code 0, also with an open connection ({took:.1f} s)")
        check(p.process.stderr.read() == "" and p.process.stdout.read() == "", "it printed nothing else")
        idle.close()

    with Preview("site", cwd=root) as first, Preview("site", cwd=root) as second:
        check(4000 <= first.port < second.port < 4010, f"a second preview takes the next port ({first.port}, {second.port})")
        taken = run("preview", "site", "--port", str(first.port), cwd=root)
        check(taken.returncode == 1 and f"cannot use port {first.port}" in taken.stderr, "a taken port that was asked for is an error")
        check(second.stop(signal.SIGTERM)[0] == 0, "SIGTERM ends it with code 0")
        check(f"Port 4000 is taken" in second.process.stderr.read(), "the change of the port is said")

    write(project + "/blood-docs.toml", "clean_urls = false\n")
    check(run("build", "site", "--out", "flat", cwd=root).returncode == 0, "the site builds without clean URLs")
    with Preview("site", "--out", "flat", "--port", "0", cwd=root) as p:
        check(p.base == "/" and p.get("/guides/install.html")[0] == 200 and p.get("/")[0] == 200, "pages without clean URLs are served")

    write(project + "/blood-docs.toml", 'base_path = "/döcs"\n')
    check(run("build", "site", "--out", "odd", cwd=root).returncode == 0, "the site builds for a base path with other letters")
    with Preview("site", "--out", "odd", "--port", "0", cwd=root) as p:
        check(p.base == "/d%C3%B6cs/" and p.get("/")[1]["location"] == p.base, "its address is encoded")
        check(p.get(p.base)[0] == 200 and p.get(p.base + "guides/install/")[0] == 200, "its pages are served")
        check(p.get(p.base + ".blood-docs-files")[0] == 404, "its hidden files are not")
    print("PASS")


with tempfile.TemporaryDirectory(prefix="blood-docs-preview-") as folder:
    main(os.path.realpath(folder))
