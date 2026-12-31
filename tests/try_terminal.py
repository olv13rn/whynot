"""Try whynot in a real Windows terminal: its ticks, its colours and Ctrl-C.

    pip install pywinpty
    python tests/try_terminal.py whynot.exe
"""
import re
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

from winpty import PtyProcess

WHYNOT = str(Path(sys.argv[1]).resolve())
PORT = 48331
wrong = []


def expect(what, ok):
    print("ok   " if ok else "WRONG", what)
    if not ok:
        wrong.append(what)


class Terminal:
    """A program in a terminal of its own, with everything it has shown so far."""

    def __init__(self, folder, *args):
        self.program, self.shown = PtyProcess.spawn([WHYNOT, *args], cwd=folder, dimensions=(40, 120)), ""
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        try:
            while True:
                self.shown += self.program.read()
        except (EOFError, OSError):
            pass

    def wait(self, done, seconds):
        end = time.time() + seconds
        while time.time() < end and not done():
            time.sleep(0.1)
        return done()


def answers():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def main():
    with tempfile.TemporaryDirectory(prefix="why not ", ignore_cleanup_errors=True) as folder:
        project = Path(folder)
        (project / "package.json").write_text('{"engines": {"node": ">=1"}, "dependencies": {"nope": "1"}, "scripts": {"start": "node server.js"}}')
        (project / "server.js").write_text(f"require('http').createServer().listen({PORT}, '127.0.0.1', () => console.log('listening'))\n")

        check = Terminal(folder)
        ended = check.wait(lambda: not check.program.isalive(), 20)
        time.sleep(0.5)
        print(repr(check.shown))
        expect("a check ends by itself", ended)
        expect("a red cross", re.search("\x1b\\[31m✗", check.shown))
        expect("a green tick", re.search("\x1b\\[32m✓", check.shown))
        expect("an arrow", "→ npm install" in check.shown)

        for command in (["run"], ["run", "--", "npm", "run", "start"], ["run", "--", "node", "server.js"]):
            name = "whynot " + " ".join(command)
            run = Terminal(folder, *command)
            expect(f"{name}: the server starts", run.wait(answers, 20))
            run.program.sendintr()
            expect(f"{name}: Ctrl-C ends it", run.wait(lambda: not run.program.isalive(), 15))
            expect(f"{name}: nothing is left running", run.wait(lambda: not answers(), 5))
            time.sleep(0.5)
            print(repr(run.shown[-600:]))
            expect(f"{name}: stopping it isn't called a crash", "It failed" not in run.shown and "recognise" not in run.shown)
            expect(f"{name}: it ends with 0", run.program.exitstatus == 0)
            if run.program.isalive():
                run.program.terminate(force=True)
    print(f"{len(wrong)} faults")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
