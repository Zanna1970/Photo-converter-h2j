# Photo Converter H2J

A clean, modern desktop utility to batch-convert **HEIC** and **HEIF** photos into **JPEG** offline on your computer.

## Features

- **Modern Dark & Light themes** (starts in Dark mode; instant toggle in the header)
- **Frameless Windows 11 design** with native DWM rounded corners, drop shadow, and taskbar integration (toggle `FRAMELESS_MODE = False` to use the native Windows title bar with automatic Dark/Light sync)
- **Batch conversion** with a non-blocking background thread and **Cancel** button
- **Adjustable JPEG quality** (60%–100%)
- **Subfolder support** (preserves relative folder structure and skips the output folder if nested inside the input folder)
- **Overwrite toggle** (skips existing JPEGs by default)
- **EXIF metadata & ICC color profile preservation**
- **Live counters** for Converted, Skipped, and Errors
- **100% offline** — your photos never leave your device

## Requirements

- Python 3.10 or newer
- Dependencies listed in `requirements.txt` (`customtkinter`, `Pillow`, `pillow-heif`)

## Installation & Running

```bash
pip install -r requirements.txt
python photo_converter_h2j.py
```

## Configuration

At the top of `photo_converter_h2j.py`:

```python
# Set to False at any time to restore the native Windows title bar
FRAMELESS_MODE = True
```

## Packaging Notes (Windows `.exe`)

If you bundle the application into a standalone `.exe` (for example with PyInstaller), include `LICENSE`, `THIRD_PARTY_NOTICES.txt`, and a link to your public source repository alongside the distributed binary.

## License & Legal Notes

- This project is distributed under the **GNU General Public License v2 (GPLv2)** — see [`LICENSE`](LICENSE).
- Third-party software notices and licenses (`pillow-heif`, `libheif`, `libde265`, `x265`, `MinGW-w64`, `Pillow`, `CustomTkinter`) are included in [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt).
- **HEVC Patent Notice:** HEIC images typically use HEVC (H.265) compression. Open-source software licenses cover copyright only and do not grant patent licenses. Check local requirements before commercial distribution.

---

*by Zanna1970 · v.03.2026*

![Downloads](https://img.shields.io/github/downloads/Zanna1970/Photo-converter-h2j/total)
![Release](https://img.shields.io/github/v/release/Zanna1970/Photo-converter-h2j)
![Stars](https://img.shields.io/github/stars/Zanna1970/Photo-converter-h2j)

## Download
Download the latest version (executable + licenses) from the [Releases](https://github.com/Zanna1970/Photo-converter-h2j/releases/latest) page.

> **Note for Windows Users (SmartScreen Warning):**  
> Because this is a new, unsigned executable, Windows Defender SmartScreen may display a **"Windows protected your PC"** warning (*Unknown publisher*). This is normal for free, open-source apps that aren't digitally signed. To run the app, simply click **More info** and then **Run anyway**.

## Feedback & Issues
Found a bug or have a feature request? [Open an Issue](https://github.com/Zanna1970/Photo-converter-h2j/issues/new).
