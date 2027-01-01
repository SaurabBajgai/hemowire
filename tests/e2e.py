#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""End-to-end checks against the built program, using only the Python standard library.

The sender and the receivers here share no code with Hemowire, so a framing or
acknowledgement mistake cannot cancel itself out.

    python3 tests/e2e.py build/hemowire [--messages 10000]
"""
import argparse
import http.server
import json
import os
import pathlib
import signal
import socket
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def frame(text):
    data = text if isinstance(text, bytes) else text.encode()
    return b"\x0b" + data + b"\x1c\r"


def message(control_id, kind="ORU^R01", family="ZZTEST"):
    return (f"MSH|^~\\&|LAB|DEMO|X|DEMO|20270101120000||{kind}|{control_id}|T|2.5.1\r"
            f"PID|1||TEST-{control_id}^^^DEMO^MR||{family}^ALPHA||19700101|F\r")


def field(raw, segment, number):
    for line in raw.decode().split("\r"):
        if line.startswith(segment):
            parts = line.split("|")
            return parts[number - 1] if segment == "MSH" else parts[number]
    return None


class Sender:
    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port), 10)
        self.sock.settimeout(15)
        self.buffer = b""

    def reply(self):
        while b"\x1c\r" not in self.buffer:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("closed")
            self.buffer += chunk
        one, self.buffer = self.buffer.split(b"\x1c\r", 1)
        assert one[:1] == b"\x0b", one
        return one[1:]

    def send(self, text):
        self.sock.sendall(frame(text))
        return self.reply()


class Receiver:
    """An MLLP system that answers with whatever code `decide(control_id, nth_try)` returns."""

    def __init__(self, decide=lambda cid, n: "AA"):
        self.decide, self.seen, self.tries = decide, [], {}
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            conn, _ = self.server.accept()
            threading.Thread(target=self.talk, args=(conn,), daemon=True).start()

    def talk(self, conn):
        buffer = b""
        with conn:
            while True:
                try:
                    chunk = conn.recv(65536)
                except OSError:
                    return
                if not chunk:
                    return
                buffer += chunk
                while b"\x1c\r" in buffer:
                    one, buffer = buffer.split(b"\x1c\r", 1)
                    cid = field(one[1:], "MSH", 10)
                    self.tries[cid] = self.tries.get(cid, 0) + 1
                    code = self.decide(cid, self.tries[cid])
                    if code == "DROP":
                        return
                    if code == "AA":
                        self.seen.append((cid, one[1:]))
                    try:
                        conn.sendall(frame(f"MSH|^~\\&|R||||2027||ACK|R{cid}|T|2.5.1\rMSA|{code}|{cid}\r"))
                    except OSError:
                        return


class Engine:
    def __init__(self, program, folder, config):
        self.program, self.folder = program, folder
        self.file = folder / "hemowire.toml"
        self.file.write_text(config)
        self.start()

    def start(self):
        self.log = open(self.folder / "log.txt", "ab")
        self.process = subprocess.Popen([self.program, "run", str(self.file)], stderr=self.log, cwd=self.folder)
        for _ in range(100):
            try:
                self.get("/api/channels")
                return
            except (urllib.error.URLError, ConnectionError):
                if self.process.poll() is not None:
                    raise SystemExit("engine stopped: " + (self.folder / "log.txt").read_text())
                time.sleep(0.1)
        raise SystemExit("engine did not start")

    @property
    def base(self):
        return f"http://127.0.0.1:{WEB}"

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=10) as r:
            return json.load(r)

    def status(self, path, method="GET", headers=None):
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base + path, method=method, headers=headers or {}), timeout=10) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def counts(self, name):
        return next(c for c in self.get("/api/channels") if c["channel"] == name)

    def wait(self, name, done, seconds=60):
        until = time.time() + seconds
        while time.time() < until:
            c = self.counts(name)
            if done(c):
                return c
            time.sleep(0.1)
        raise AssertionError(f"timed out: {self.counts(name)}")

    def stop(self):
        self.process.send_signal(signal.SIGTERM)
        return self.process.wait(15)

    def kill(self):
        self.process.kill()
        self.process.wait()


WEB = free_port()


def channel(name, port, kind, where, extra=""):
    key = {"file": "path", "http": "url", "mllp": "address"}[kind]
    return (f'[[channel]]\nname = "{name}"\nlisten = "127.0.0.1:{port}"\n{extra}\n'
            f'[[channel.destination]]\nname = "out"\ntype = "{kind}"\n{key} = "{where}"\n')


def top():
    return f'database = "data/h.db"\nweb_port = {WEB}\n'


def check_protocol(program, folder):
    port = free_port()
    steps = ('accept = ["ORU^R01"]\n[[channel.transform]]\naction = "set"\npath = "MSH-5"\nvalue = "EHR"\n')
    engine = Engine(program, folder, top() + channel("labs", port, "file", "out", steps))
    s = Sender(port)
    assert field(s.send(message("P1")), "MSA", 1) == "AA"
    assert field(s.send(message("P2", "ADT^A01")), "MSA", 1) == "AA", "filtered messages are still acknowledged"
    bad = s.send(b"hello")
    assert field(bad, "MSA", 1) == "AR", bad
    assert field(s.send(message("P3").encode().replace(b"ALPHA", b"M\xfcLLER")), "MSA", 1) == "AR", "not UTF-8"
    assert field(s.send(message("")), "MSA", 1) == "AR", "no control id"

    whole = frame(message("P4"))
    for i in range(0, len(whole), 7):
        s.sock.sendall(whole[i:i + 7])
    assert field(s.reply(), "MSA", 2) == "P4", "a message split into many packets"
    s.sock.sendall(frame(message("P5")) + b"\r\n" + frame(message("P6")))
    assert [field(s.reply(), "MSA", 2) for _ in range(2)] == ["P5", "P6"], "two messages in one packet"
    big = message("P7") + "OBX|1|ED|DOC||" + "A" * 3_000_000 + "\r"
    assert field(s.send(big), "MSA", 2) == "P7", "a 3 MB message"

    web = Sender(port)
    web.sock.sendall(b"GET / HTTP/1.1\r\n\r\n")
    assert web.sock.recv(10) == b"", "a connection that is not MLLP is closed"

    c = engine.wait("labs", lambda c: c["pending"] == 0)
    assert (c["received"], c["filtered"], c["rejected"], c["delivered"]) == (9, 1, 3, 5), c
    files = sorted((folder / "out").iterdir())
    assert len(files) == 5, files
    assert all(field(f.read_bytes(), "MSH", 5) == "EHR" for f in files)
    assert (folder / "data").stat().st_mode & 0o077 == 0, "the data folder is private"

    assert engine.status("/api/messages", headers={"Host": "evil.example"}) == 403, "DNS rebinding"
    assert engine.status("/api/deliveries/1/retry", "POST") == 403, "cross-site request"
    assert engine.status("/api/messages/999999") == 404
    log = (folder / "log.txt").read_text()
    assert "ZZTEST" not in log and "TEST-P" not in log, "the log must not hold patient details"
    second = subprocess.run([program, "run", str(engine.file)], capture_output=True, text=True, cwd=folder)
    assert second.returncode == 1 and "already using" in second.stderr, second.stderr
    assert engine.stop() == 0, "a clean stop"
    with socket.create_server(("", port)):
        taken = subprocess.run([program, "run", str(engine.file)], capture_output=True, text=True, cwd=folder, timeout=10)
        assert taken.returncode == 1 and "already used" in taken.stderr, "a port held on all addresses: " + taken.stderr


def check_retries(program, folder):
    def decide(cid, n):
        if cid == "R2" and n < 3:
            return "AE" if n == 1 else "DROP"
        return "AR" if cid == "R4" else "AA"

    receiver, port = Receiver(decide), free_port()
    engine = Engine(program, folder, top() + channel("adt", port, "mllp", f"127.0.0.1:{receiver.port}"))
    s = Sender(port)
    for i in range(1, 7):
        s.send(message(f"R{i}"))
    c = engine.wait("adt", lambda c: c["pending"] == 0)
    assert [cid for cid, _ in receiver.seen] == ["R1", "R2", "R3", "R5", "R6"], receiver.seen
    assert receiver.seen[0][1].decode() == message("R1"), "without steps the bytes are untouched"
    assert c["failed"] == 1, c
    row = next(m for m in engine.get("/api/messages") if m["control_id"] == "R4")
    delivery = engine.get(f"/api/messages/{row['id']}")["deliveries"][0]
    assert delivery["state"] == "failed" and "rejected" in delivery["last_error"]
    receiver.decide = lambda cid, n: "AA"
    assert engine.status(f"/api/deliveries/{delivery['id']}/retry", "POST", {"X-Hemowire": "1"}) == 204
    engine.wait("adt", lambda c: c["failed"] == 0 and c["pending"] == 0)
    assert receiver.seen[-1][0] == "R4"
    assert engine.stop() == 0


def check_http(program, folder):
    got, answers = [], {"H2": [503, 200], "H3": [400]}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            cid = field(body, "MSH", 10)
            code = answers[cid].pop(0) if answers.get(cid) else 200
            got.append((cid, code, self.headers["Content-Type"], self.headers["Idempotency-Key"]))
            self.send_response(code)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = free_port()
    engine = Engine(program, folder, top() + channel("api", port, "http", f"http://127.0.0.1:{server.server_port}/hl7"))
    s = Sender(port)
    for i in range(1, 5):
        s.send(message(f"H{i}"))
    c = engine.wait("api", lambda c: c["pending"] == 0)
    assert [(g[0], g[1]) for g in got] == [("H1", 200), ("H2", 503), ("H2", 200), ("H3", 400), ("H4", 200)], got
    assert got[1][3] == got[2][3] != got[0][3], "a retry repeats its idempotency key"
    assert got[0][2].startswith("application/hl7-v2") and c["failed"] == 1
    server.shutdown()
    server.server_close()
    s.send(message("H5"))
    engine.wait("api", lambda c: c["pending"] == 1)
    until, error = time.time() + 10, ""
    while not error and time.time() < until:
        newest = engine.get("/api/messages")[0]["id"]
        error = engine.get(f"/api/messages/{newest}")["deliveries"][0]["last_error"]
        time.sleep(0.1)
    assert error.startswith("could not reach the receiver"), error
    assert engine.stop() == 0


def check_no_loss(program, folder, total):
    """Kills the engine without warning twice while messages flow in and out."""
    receiver, port = Receiver(), free_port()
    engine = Engine(program, folder, top() + channel("bulk", port, "mllp", f"127.0.0.1:{receiver.port}"))
    accepted, again, started, downtime = [], 0, time.time(), 0.0
    kills = {total // 3, 2 * total // 3}
    s, i = Sender(port), 0
    while i < total:
        cid = f"B{i:06d}"
        if i in kills:
            kills.discard(i)
            # Kill between sending and reading the reply: the hardest moment for a promise.
            s.sock.sendall(frame(message(cid)))
            engine.kill()
            t = time.time()
            engine.start()
            downtime += time.time() - t
            s, again = Sender(port), again + 1
        assert field(s.send(message(cid)), "MSA", 1) == "AA"
        accepted.append(cid)
        i += 1
    took = time.time() - started - downtime
    engine.wait("bulk", lambda c: c["pending"] == 0, 300)
    drained = time.time() - started - downtime
    order = [cid for cid, _ in receiver.seen]
    missing = set(accepted) - set(order)
    assert not missing, f"lost {len(missing)}: {sorted(missing)[:5]}"
    first = list(dict.fromkeys(order))
    assert first == accepted, "first deliveries are in arrival order"
    rss = int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(engine.process.pid)]))
    print(f"  {total} accepted, 0 lost, {len(order) - len(first)} delivered twice, {again} forced kills")
    print(f"  {total / took:.0f} messages/s in, {total / drained:.0f} messages/s end to end, {rss / 1024:.0f} MB memory")
    assert engine.stop() == 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("program")
    parser.add_argument("--messages", type=int, default=10_000)
    args = parser.parse_args()
    program = os.path.abspath(args.program)
    checks = [("protocol and console", check_protocol), ("retries and order", check_retries), ("http", check_http),
              ("no loss", lambda p, f: check_no_loss(p, f, args.messages))]
    for name, run in checks:
        print(name, flush=True)
        with tempfile.TemporaryDirectory() as folder:
            run(program, pathlib.Path(folder))
        print("  ok", flush=True)


if __name__ == "__main__":
    main()
