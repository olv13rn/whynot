#!/bin/sh
# Build whynot for this kind of computer and pack it: whynot-macos.tar.gz on a Mac, whynot-windows.zip on Windows.
set -e
cd "$(dirname "$0")"
rm -rf out
# Build for any computer of this kind, not just this one.
case "$(uname -s)" in
    Darwin)
        mkdir -p out/arm64 out/x64 out/whynot-macos
        BLOOD_CPU=generic blood build --release --target macos-arm64 -o out/arm64/whynot
        BLOOD_CPU=x86-64 blood build --release --target macos-x64 -o out/x64/whynot
        lipo -create out/arm64/whynot out/x64/whynot -output out/whynot-macos/whynot
        cp LICENSE THIRD-PARTY-LICENCES.txt out/whynot-macos
        # Leave out who built it.
        COPYFILE_DISABLE=1 tar czf out/whynot-macos.tar.gz --uid 0 --gid 0 --uname "" --gname "" -C out whynot-macos
        ;;
    MINGW* | MSYS*)
        mkdir -p out/whynot-windows
        BLOOD_CPU=x86-64 blood build --release -o out/whynot-windows/whynot.exe
        cp LICENSE THIRD-PARTY-LICENCES.txt out/whynot-windows
        (cd out && 7z a -tzip -bso0 whynot-windows.zip whynot-windows)
        ;;
    *) echo "whynot builds on macOS and Windows" >&2; exit 1 ;;
esac
