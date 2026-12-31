# whynot

Tells you why a project won't run, in plain English. For Node and Python projects.

```
$ whynot
✗ 1 package isn't installed: cors
    → npm install
! Port 48211 is already used by Python
    → If that isn't this project already running, close it: lsof -ti tcp:48211 -sTCP:LISTEN | xargs kill

1 problem to fix, 1 thing to check.
```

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

- Tested on a Mac only.
- The advice for nvm, pnpm, yarn, bun, uv, Poetry and Pipenv hasn't been tried with the real tools.
- `whynot run` explains errors a program writes to stderr, which is where nearly all of them go. It can't explain one written to stdout.
- It doesn't follow `-r other.txt` lines in `requirements.txt`.

## Build it

Written in [Blood](https://github.com/anomalyco/blood) 0.0.28.

```
git clone https://github.com/olv13rn/whynot
cd whynot
blood test
blood build
```

That makes a `whynot` program in the folder. Copy it somewhere on your PATH to use it anywhere.

## Licence

[MIT](LICENSE)
