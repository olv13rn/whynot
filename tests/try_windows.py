"""Try whynot on real projects on a Windows PC, and follow its advice in both of the terminals that Windows has.

    python tests/try_windows.py whynot.exe [CASE ...]

Needs Node, Python and the internet. Everything happens in a new temporary folder.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WHYNOT = str(Path(sys.argv[1]).resolve())
ROOT = Path(tempfile.mkdtemp(prefix="why not "))  # a space in every path
TERMINALS = {"PowerShell": ["powershell", "-NoProfile", "-Command"], "cmd": ["cmd", "/d", "/c"]}
CASES = []


def case(run):
    CASES.append(run)
    return run


def stop(program):
    """End `program` and everything it started."""
    if program.poll() is None:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(program.pid)], capture_output=True)


class Project:
    """A small project in its own folder, and a record of what whynot said about it."""

    def __init__(self, name):
        self.dir, self.log, self.wrong, self.started = ROOT / name, [], [], []
        self.dir.mkdir(parents=True)

    def put(self, **files):
        for name, text in files.items():
            name = {"package": "package.json", "env": ".env", "example": ".env.example", "requirements": "requirements.txt"}.get(name, name)
            name = re.sub(r"_(js|mjs|py|txt)$", r".\1", name)
            (self.dir / name).write_text(text, encoding="utf-8")

    def command(self, command, env=None, cwd=None, seconds=120):
        run = subprocess.Popen(command, cwd=cwd or self.dir, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            out, errors = run.communicate(timeout=seconds)
        except subprocess.TimeoutExpired:
            stop(run)
            out, errors = run.communicate(timeout=20)
            self.fault(f"it was still running after {seconds} s: {' '.join(command)}")
        text = (out + errors).decode("utf-8", "replace").replace("\r\n", "\n")
        self.log.append(f"$ {' '.join(command)}\n{text}[exit {run.returncode}]")
        return run.returncode, text

    def whynot(self, *args, code, env=None, cwd=None):
        got, text = self.command([WHYNOT, *args], env, cwd)
        if got != code:
            self.fault(f"exit {got}, not {code}")
        return text

    def fault(self, why):
        self.wrong.append(why)
        self.log.append(f"!! {why}")

    def expect(self, text, *pieces):
        for piece in pieces:
            if piece not in text:
                self.fault(f"it didn't say: {piece}")

    def crash(self, command, *pieces, env=None):
        self.expect(self.whynot("run", "--", *command, code=1, env=env), *pieces)

    def follow(self, text, terminal):
        """Do what the first fix in `text` says, in `terminal`."""
        found = re.search("→ (.*)", text)
        if not found:
            return self.fault("it gave no fix")
        fix = found.group(1).split("   (")[0]
        for command in (fix.split(": ")[-1] if "close it" in fix else fix).split("   then   "):
            code, _ = self.command([*TERMINALS[terminal], command])
            if code != 0:
                self.fault(f"the fix failed in {terminal}: {command}")

    def hold(self, port):
        """Keep `port` busy with a Python web server."""
        return self.start([sys.executable, "-u", "-m", "http.server", str(port), "--bind", "127.0.0.1"])

    def start(self, command):
        """Start a program that keeps running, and wait for its first line."""
        program = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.started.append(program)
        self.log.append(f"(started a program, which said: {program.stdout.readline().decode('utf-8', 'replace').strip()})")
        return program

    def close(self):
        for program in self.started:
            stop(program)


SERVER = "require('http').createServer((q, r) => r.end('hi')).listen(process.env.PORT, '127.0.0.1', () => console.log('listening'))\n"


@case
def node_packages(p):
    p.put(package='{"dependencies": {"is-odd": "3.0.1"}, "scripts": {"start": "node index.js"}}', index_js="console.log('odd:', require('is-odd')(3))\n")
    before = sorted(str(f) for f in p.dir.rglob("*"))
    said = p.whynot(code=1)
    p.expect(said, "✗ The packages aren't installed yet", "→ npm install")
    if sorted(str(f) for f in p.dir.rglob("*")) != before:
        p.fault("checking changed the project")
    p.expect(p.whynot("run", code=1), "Running npm run start", "The package is-odd isn't installed", "→ npm install")
    p.follow(said, "PowerShell")
    p.expect(p.whynot(code=0), "✓ Packages are installed")
    p.expect(p.whynot("run", code=0), "odd: true")
    p.expect(p.whynot("run", "--", "npm", "run", "start", code=0), "odd: true")


def python_packages(p, terminal):
    p.put(requirements="iniconfig==2.0.0\n", main_py="import iniconfig\nprint('started')\n")
    said = p.whynot(code=1)
    p.expect(said, "there is no virtual environment", "python -m venv .venv   then   .venv\\Scripts\\pip install -r requirements.txt")
    p.follow(said, terminal)
    p.expect(p.whynot(code=0), "✓ Packages are installed")
    p.expect(p.whynot("run", code=0), "Running .venv\\Scripts\\python main.py", "started")
    settings = p.dir / ".venv" / "pyvenv.cfg"
    settings.write_text(re.sub("(?m)^home = .*", lambda _: "home = C:\\\\gone", settings.read_text()))
    said = p.whynot(code=1)
    p.expect(said, "✗ The virtual environment in .venv is broken: its Python is gone")
    p.whynot("run", code=1)
    p.follow(said, terminal)
    p.expect(p.whynot(code=0), "✓ Packages are installed")


@case
def python_packages_in_powershell(p):
    python_packages(p, "PowerShell")


@case
def python_packages_in_cmd(p):
    python_packages(p, "cmd")


@case
def settings(p):
    for terminal in TERMINALS:
        p.put(package="{}", example="KEY=\nNAME=x\n")
        said = p.whynot(code=1)
        p.expect(said, "→ copy .env.example .env")
        p.follow(said, terminal)
        p.expect(p.whynot(code=0), "✓ All the settings in .env.example are set")
        (p.dir / ".env").unlink()


@case
def files_from_powershell(p):
    p.put(package="{}", example="KEY=1\n")
    p.command([*TERMINALS["PowerShell"], "'KEY=1' > .env; 'whynot-has-no-such-package' > requirements.txt"])
    p.expect(p.whynot(code=1), ".env is saved as UTF-16", "The packages aren't installed yet: there is no virtual environment")


@case
def busy_port(p):
    for terminal, port in zip(TERMINALS, (48311, 48312)):
        p.put(package='{"scripts": {"start": "node --env-file=.env server.js"}}', env=f"PORT={port}\n", server_js=SERVER)
        holder = p.hold(port)
        said = p.whynot(code=0)
        p.expect(said, f"! Port {port} is already used by python", f"taskkill /F /PID {holder.pid}")
        crash = p.whynot("run", code=1)
        p.expect(crash, f"Port {port} is already in use", f"netstat -ano | findstr :{port}   then   taskkill /F /PID NUMBER")
        _, listed = p.command([*TERMINALS[terminal], f"netstat -ano | findstr :{port}"])
        if not re.search(rf"LISTENING\s+{holder.pid}\b", listed):
            p.fault("netstat didn't show the program's number")
        p.follow(said, terminal)
        holder.wait(10)
        if "already used" in p.whynot(code=0):
            p.fault("the port is still busy")


@case
def port_that_windows_has(p):
    # Windows's own web server has this port, as it does with IIS.
    web = "$l = New-Object Net.HttpListener; $l.Prefixes.Add('http://+:48320/'); $l.Start(); 'ready'; Start-Sleep 600"
    p.start([*TERMINALS["PowerShell"], web])
    p.put(package='{"scripts": {"start": "node --env-file=.env server.js"}}', env="PORT=48320\n", server_js=SERVER.replace("'127.0.0.1', ", ""))
    p.expect(p.whynot(code=0), "! Port 48320 is already used by Windows itself", "→ Use another port")
    p.expect(p.whynot("run", code=1), "ort 48320")


@case
def port_that_is_not_allowed(p):
    # The first program won't share the port and the others ask to, which Windows answers with "not allowed".
    p.put(
        keep_py="import socket, time\ns = socket.socket()\ns.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)\ns.bind(('127.0.0.1', 48321))\ns.listen()\nprint('ready', flush=True)\ntime.sleep(600)\n",
        server_py="import asyncio\nasyncio.run(asyncio.start_server(print, '127.0.0.1', 48321, reuse_address=True))\n",
        plain_py="import socket\ns = socket.socket()\ns.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\ns.bind(('127.0.0.1', 48321))\n",
    )
    p.start([sys.executable, str(p.dir / "keep.py")])
    p.crash(["python", "server.py"], "Windows won't let the project use port 48321")
    p.crash(["python", "plain.py"], "Windows won't let the project use the port it wants")


@case
def scripts_from_a_mac(p):
    for script, said in {
        "NODE_ENV=production node index.js": "The script sets NODE_ENV in front of a command, which only works on a Mac or Linux",
        "rm -rf dist && node index.js": "The project runs rm, a Mac and Linux command that Windows doesn't have",
        "./build.sh": "The project starts a script with ./ in front, which only works on a Mac or Linux",
        "vite": "The command vite isn't installed",
    }.items():
        p.put(package='{"scripts": {"start": "%s"}}' % script, index_js="")
        env = {k: v for k, v in os.environ.items() if k.upper() != "PATH"}
        env["PATH"] = os.pathsep.join(f for f in os.environ["PATH"].split(os.pathsep) if "git" not in f.lower() and "msys" not in f.lower() and "usr\\bin" not in f.lower())
        p.expect(p.whynot("run", code=1, env=env), said)


@case
def node_errors(p):
    p.put(
        npm_js="require('child_process').spawn('npm', ['-v'])\n",
        cmd_js="require('child_process').spawn('npm.cmd', ['-v'])\n",
        full_mjs="await import(String.raw`%s`)\n" % (p.dir / "x.mjs"),
        read_js="require('fs').readFileSync(require('path').resolve('data', 'a.csv'))\n",
        gone_js="require(require('path').resolve('lib', 'a'))\n",
        lock_js="require('fs').unlinkSync(require('path').resolve('open.txt'))\n",
        open_txt="",
    )
    p.crash(["node", "npm.js"], "The code starts npm in a way that only works on a Mac or Linux", "add shell: true")
    p.crash(["node", "cmd.js"], "Node won't start one of the project's programs", "add shell: true")
    p.crash(["node", "full.mjs"], "The code imports a file by its full path, which doesn't work on Windows")
    p.crash(["node", "read.js"], "The code uses a file or folder that isn't there: data/a.csv")
    p.crash(["node", "gone.js"], "The code loads a file that isn't there: lib/a")
    p.crash(["node", "nope.js"], "There is no file called nope.js")
    with open(p.dir / "open.txt"):
        p.crash(["node", "lock.js"], "Windows won't let the project change open.txt")


@case
def python_errors(p):
    p.put(
        bind_py="import socket\nsocket.socket().bind(('127.0.0.1', 48313))\n",
        serve_py="import asyncio\nasyncio.run(asyncio.start_server(print, '127.0.0.1', 48313))\n",
        read_py="open(__import__('os').path.abspath('data/a.csv'))\n",
        list_py="import os\nos.listdir('photos')\n",
        npm_py="import subprocess\nsubprocess.run(['npm', '-v'])\n",
        path_py='open("C:\\Users\\me")\n',
        tick_py="print('\\u2713')\n",
        text_py="open('quote.txt').read()\n",
        quote_txt="\u201d",
        key_py="import os\nos.environ['WHYNOT_NOT_SET']\n",
        lock_py="import os\nos.remove('open.txt')\n",
        open_txt="",
        mistake_py="def f(:\n",
    )
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    p.hold(48313)
    p.crash(["python", "bind.py"], "The port this project wants is already in use")
    p.crash(["python", "serve.py"], "Port 48313 is already in use")
    p.crash(["python", "read.py"], "The code uses a file or folder that isn't there: data/a.csv")
    p.crash(["python", "list.py"], "The code uses a file or folder that isn't there: photos")
    p.crash(["python", "npm.py"], "The code runs a program that isn't installed, and Windows doesn't say which one")
    p.crash(["python", "path.py"], "Python misreads a Windows path in the code, in path.py on line 1")
    p.crash(["python", "tick.py"], "Python is using an older Windows text setting", env=env)
    p.crash(["python", "text.py"], "Python is using an older Windows text setting", env=env)
    p.crash(["python", "key.py"], "The setting WHYNOT_NOT_SET is missing")
    p.crash(["python", "mistake.py"], "There is a mistake in the code, in mistake.py on line 1")
    p.crash(["python", "nope.py"], "There is no file called nope.py")
    p.crash(["python", "-m", "whynot_no_such"], "The code uses whynot_no_such, which isn't installed")
    with open(p.dir / "open.txt"):
        p.crash(["python", "lock.py"], "Windows won't let the project change open.txt")


@case
def database_that_is_off(p):
    p.put(db_py="import sys\nsys.path.insert(0, 'deps')\nimport psycopg2\npsycopg2.connect('host=localhost port=48399 user=a dbname=b')\n")
    p.command([sys.executable, "-m", "pip", "install", "-q", "--only-binary=:all:", "--target", "deps", "psycopg2-binary"])
    p.crash(["python", "db.py"], "Nothing is answering on port 48399")


@case
def missing_programs(p):
    windows = os.environ["SystemRoot"]
    bare = {**{k: v for k, v in os.environ.items() if k.upper() != "PATH"}, "PATH": f"{windows}\\System32"}
    p.put(package="{}")
    p.expect(p.whynot(code=1, env=bare), "✗ Node isn't installed")
    (p.dir / "package.json").unlink()
    p.put(requirements="iniconfig==2.0.0\n")
    p.expect(p.whynot(code=1, env=bare), "✗ Python isn't installed")
    p.expect(p.whynot("run", "--", "nothing-here", code=1, env=bare), "I can't find the program nothing-here")
    launcher = shutil.which("py")
    if not launcher:
        return p.log.append("(this PC has no py, so that wasn't tried)")
    with_py = {**bare, "PATH": f"{windows}\\System32;{Path(launcher).parent}"}
    if shutil.which("python", path=with_py["PATH"]):
        return p.log.append("(py and python are in the same folder, so py alone wasn't tried)")
    p.expect(p.whynot(code=1, env=with_py), "py -m venv .venv   then   .venv\\Scripts\\pip install -r requirements.txt")


@case
def odd_folders(p):
    inside = p.dir / "café 日本" / "web"
    inside.mkdir(parents=True)
    (inside / "package.json").write_text('{"dependencies": {"left": "1"}}')
    (p.dir / "node_modules" / "left").mkdir(parents=True)
    for given in ("café 日本\\web", "café 日本/web", str(inside), "café 日本\\web\\"):
        p.expect(p.whynot(given, code=0), "✓ Packages are installed")
    p.expect(p.whynot("..", cwd=inside, code=2), ".. doesn't look like a Node or Python project")
    p.expect(p.whynot("nope", code=2), "There is no folder called nope")
    p.expect(p.whynot("café 日本\\web\\package.json", code=2), "is a file. Give me the project's folder instead")
    p.expect(p.whynot("C:\\", code=2), "doesn't look like a Node or Python project")
    (p.dir / ".env").mkdir()
    (p.dir / "package.json").write_text("{}")
    p.expect(p.whynot(code=0), "No problems found")


def attempt(run):
    p = Project(run.__name__)
    try:
        run(p)
    except Exception as error:  # a broken test counts as a fault, and the others still run
        p.fault(f"{type(error).__name__}: {error}")
    finally:
        p.close()
    return p


def main():
    start = time.time()
    chosen = [run for run in CASES if not sys.argv[2:] or run.__name__ in sys.argv[2:]]
    with ThreadPoolExecutor(4) as pool:
        projects = list(pool.map(attempt, chosen))
    for run, p in zip(chosen, projects):
        print(f"\n######## {run.__name__}: {'WRONG' if p.wrong else 'fine'}\n" + "\n".join(p.log))
    wrong = [(run.__name__, why) for run, p in zip(chosen, projects) for why in p.wrong]
    print(f"\n{len(chosen)} cases in {time.time() - start:.0f} s, {len(wrong)} faults")
    for name, why in wrong:
        print(f"  {name}: {why}")
    shutil.rmtree(ROOT, ignore_errors=True)
    return 1 if wrong or not chosen else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
