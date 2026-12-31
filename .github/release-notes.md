`whynot` now works on Windows as well as Mac.

**To install it,** follow the [steps in the README](https://github.com/olv13rn/whynot#install-it) for your system.

**New on Windows:** it knows the errors that only Windows gives, and the ones you get from a project that was made on a Mac or Linux, such as a script that starts with `NODE_ENV=production`. Its fixes work in both PowerShell and cmd.

**New everywhere:** it spots a `.env` file that was saved in a format Node and Python can't read (UTF-16).

**Fixed:** with Python 3.15, one damaged package made `whynot` lose the whole list of installed packages.

**Needs** a Mac with macOS 15 or later, or a 64-bit Windows 10 or 11 PC with an Intel or AMD processor.

**Tested on** a Mac with Apple silicon and a GitHub PC with Windows Server 2025. It hasn't been tried on a home Windows 10 or 11 PC, or a real Intel Mac, yet.
