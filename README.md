# Claytype

Turn a letter, symbol, or short monogram into a 3D-printable pottery stamp using the fonts installed on your computer. Rotate the mirrored stamp, preview the impression in clay, and export a single solid STL with a flat back or a tapered handle.

**[Download Claytype for Windows x64](https://github.com/havengames-br/Claytype/raw/refs/heads/main/release/Claytype.exe)** (47.4 MiB) ? [Run from source](#run-from-source) ? [Build the Windows executable](#build-the-windows-executable)

## Screenshots

![Claytype showing a mirrored Georgia Bold R on a round stamp, with font and dimension controls](docs/screenshots/round-stamp.png)

| Clay impression | Optional handle |
| --- | --- |
| ![The same R facing the right way in the clay preview](docs/screenshots/clay-impression.png) | ![Square stamp with a tapered handle and an AB monogram in RuneScape UF](docs/screenshots/square-handle.png) |

## Windows download

Save and open [Claytype.exe](release/Claytype.exe) on Windows 10 or 11 x64. This unsigned portable build runs locally without Python, an account, or an internet connection. It extracts its runtime to a temporary directory on launch. Windows may show a publisher warning.

To check your download, run the following in PowerShell from the download folder and compare the result with the SHA-256 below.

```powershell
(Get-FileHash .\Claytype.exe -Algorithm SHA256).Hash
```

`69C848D03CCB93253839A95DCBB52CA3C68C04A224629868BD0E5171844A7D08`

## First stamp

1. Type or paste a letter, symbol or short monogram over the sample R.
2. Choose an installed typeface and style. Type part of a font name to search. Install new outline fonts through your operating system, then use Refresh fonts. Reopen Claytype if your OS hasn't notified the running app yet. Bitmap-only fonts and some color emoji have no usable outline.
3. Choose Round or Square. Mark size controls the longest dimension of the entire design. The base grows to fit it plus edge clearance. Added stroke fattens thin details before refitting. Check that small holes stay open. Increase base thickness for a deeper grip. Relief depth sets how far the design projects.
4. Select **Add handle** for an integrated tapered grip. Set the handle height from 12 to 80 mm. The default is 32 mm. Leave the box clear for a flat back. The full height shown includes the grip. Print on the flat end of the grip when enabled. Check bed adhesion for tall, narrow stamps.
5. Drag the stamp to turn or tilt it. Scroll to zoom. Clay impression shows the readable result at full contact. The shading is illustrative and does not simulate clay deformation.
6. Export STL from either view. Import in millimetres and print flat base down with the raised design facing up. The design is already mirrored. Inspect the layers for missing lines and narrow gaps before printing. Try a small test impression on scrap clay first.

## Run from source

Download the repository or clone it. With 64-bit Python 3.11 installed, open PowerShell in the project folder and run these commands.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe claytype.py
```

On macOS or Linux, create the environment with `python3.11 -m venv .venv` and use `.venv/bin/python` for the remaining commands. These platforms are untested.

### What runs locally

- [claytype.py](claytype.py) lists fonts, manages controls, and saves the STL you choose.
- [geometry.py](geometry.py) uses Qt to read glyph outlines and Manifold to build the stamp. It also writes binary STL triangles.
- [preview.py](preview.py) draws the stamp and clay impression from the same outlines.
- [requirements.txt](requirements.txt) pins the three direct runtime dependencies.

The app includes no fonts. Check your font license before distributing designs.

## Build the Windows executable

Close any running copy of the executable before rebuilding. In a fresh checkout, follow the environment setup above, then run the tests and [build script](build.ps1).

```powershell
.\.venv\Scripts\python.exe test_stamps.py
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\build.ps1 -Python .\.venv\Scripts\python.exe
```

The [tests](test_stamps.py) use Georgia Bold and include additional pixel font checks when RuneScape UF is installed. They check closed edges, dimensions, mirroring, and handle geometry. The script rebuilds `release/Claytype.exe` using [claytype.ico](claytype.ico). Local builds can have different hashes because of packaging metadata and toolchain differences.

## Pixel fonts

If an STL triangle collapses during conversion or two blocks touch at a corner, Claytype automatically retries with a simplified mesh and, if needed, a small corner repair (0.015 or 0.03 mm radius). The preview uses the repaired outline. Size and stroke settings stay unchanged. Tiny features can still be narrower than your printer can reproduce, so inspect the sliced layers before printing.
