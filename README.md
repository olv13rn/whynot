# whynot

Tells you why a project won't run, in plain English. For Node and Python projects, on Mac and Windows.

```
$ whynot
✗ 1 package isn't installed: cors
    → npm install
! Port 48211 is already used by Python
    → If that isn't this project already running, close it: lsof -ti tcp:48211 -sTCP:LISTEN | xargs kill

1 problem to fix, 1 thing to check.
```

## Install it

### On a Mac

With macOS 15 or later (Apple silicon or Intel), paste these into Terminal:

```
curl -fLO https://github.com/olv13rn/whynot/releases/latest/download/whynot-macos.tar.gz
tar xzf whynot-macos.tar.gz
sudo mkdir -p /usr/local/bin
sudo mv whynot-macos/whynot /usr/local/bin/
```

The last two ask for your Mac password, because they put `whynot` where every folder can use it. To remove it, use `sudo rm /usr/local/bin/whynot`.

Use Terminal, not your browser, to download it. `whynot` isn't signed with an Apple developer account, so macOS blocks a copy that came from a browser. Each release lists a checksum, so you can check your download with `shasum -a 256 whynot-macos.tar.gz`.

### On Windows

On a 64-bit Windows 10 or 11 PC with an Intel or AMD processor, paste these into PowerShell:

```
curl.exe -fLO https://github.com/olv13rn/whynot/releases/latest/download/whynot-windows.zip
tar -xf whynot-windows.zip
Move-Item -Force whynot-windows\whynot.exe "$env:LOCALAPPDATA\Microsoft\WindowsApps"
```

It doesn't need an administrator: Windows already looks for commands in that last folder. To remove it, use `Remove-Item "$env:LOCALAPPDATA\Microsoft\WindowsApps\whynot.exe"`.

`whynot` isn't signed, so Windows can block a copy that came from a browser, and Smart App Control in Windows 11 can block any copy if you have it on. To check your download, use `certutil -hashfile whynot-windows.zip SHA256`.

## Use it

| Command | What it does |
|---|---|
| `whynot` | Check the project in this folder |
| `whynot FOLDER` | Check another folder |
| `whynot run` | Start the project, and explain the error if it crashes |
| `whynot run -- COMMAND` | The same, with a command you choose |

It exits with 0 if nothing is wrong, 1 if something is, and 2 if it couldn't look.

## What it checks

- Your Node or Python version against the one the project asks for
- Whether the packages are installed, and which are missing
- Settings that are in `.env.example` but not in your `.env`
- Whether another program already has the project's port
- Mistakes in `package.json`, `pyproject.toml` and `Pipfile`

`whynot run` also explains crashes that only show up when the project starts, such as a database that isn't running or a mistake in the code.

## What it won't do

- Checking never runs the project, changes a file or uses the internet.
- It never prints your settings. The one value it reads is `PORT`.
- It never tells you to install a package just because its name was in an error. That name could belong to someone else's package.

## Limits

- Tested on one Apple silicon Mac and on a GitHub PC with Windows Server 2025. It hasn't been tried on a home Windows 10 or 11 PC. The Intel Mac version was tested on the Apple silicon Mac, but not on a real Intel one. If you try it on any of those, please [say how it went](https://github.com/olv13rn/whynot/issues).
- Windows writes some errors in its own language. `whynot` explains the English ones, and some of the others.
- The advice for nvm, pnpm, yarn, bun, uv, Poetry and Pipenv hasn't been tried with the real tools.
- `whynot run` explains errors a program writes to stderr, which is where nearly all of them go. It can't explain one written to stdout.
- It doesn't follow `-r other.txt` lines in `requirements.txt`.

## Build it yourself

Written in [Blood](https://github.com/anomalyco/blood) 0.0.28.

```
git clone https://github.com/olv13rn/whynot
cd whynot
blood test
blood build
```

That makes a `whynot` program in the folder (`whynot.exe` on Windows). Copy it somewhere on your PATH to use it anywhere.

GitHub builds and tests both versions after every push. On Windows it also makes small real projects, follows the advice `whynot` gives in PowerShell and in cmd, and checks that the problem is gone. Pushing a tag like `v0.2.0` releases both.

## Licence

[MIT](LICENSE)
