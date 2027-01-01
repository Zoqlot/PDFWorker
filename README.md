# PDFWorker · Offline Studio

A Windows desktop PDF viewer and local document and media toolkit.

## Start on Windows

Download **PDFWorker-Windows-x64.zip** from the latest GitHub release, extract it, and double-click **Start PDFWorker.cmd** inside the PDFWorker folder. The portable build includes Python, the PDF libraries, English OCR data and FFmpeg. No Python installation is needed. Run **Install Shortcuts.cmd** to add desktop and Start menu shortcuts with the included logo.

From Command Prompt, download and start the latest release with

```cmd
curl -fL https://github.com/Zoqlot/PDFWorker/releases/latest/download/PDFWorker-Windows-x64.zip -o "%TEMP%\PDFWorker.zip" && powershell -NoProfile -Command "Expand-Archive -LiteralPath (Join-Path $env:TEMP 'PDFWorker.zip') -DestinationPath (Join-Path $env:LOCALAPPDATA 'PDFWorker-App') -Force" && start "" "%LOCALAPPDATA%\PDFWorker-App\PDFWorker\Start PDFWorker.cmd"
```

The command downloads and extracts into the current user's local application folder. Running it again replaces matching extracted files.

## Tools

Open PDFs in the viewer, search with Ctrl+F and move to the next match with F3. Merge and Organize open a visual page studio with drag-and-drop, multi-select, rotate, duplicate, delete and undo. Split supports custom ranges, fixed page counts, a requested number of files, cut points, selected pages and size limits. Compression has quality presets and a target-size mode. Media tools use FFmpeg for video and audio conversion and compression.

The app also includes annotations, basic forms, redaction, password handling, English OCR, image conversion and text-based exports. Office-to-PDF and PDF/A require a local LibreOffice installation. PDF/A output should be independently validated. Word and Excel exports extract text, PowerPoint exports use page images, and translation requires optional Argos Translate and local language models. Remote signature requests and phone scanning require online services and are not included. Results depend on the input file.

## Build

On Windows x64, install full Python 3.12 with Tcl/Tk, then run

```cmd
py -3.12 -m pip install -r requirements.txt
py -3.12 build.py
```

The build downloads the English OCR model and Python dependencies and writes the ZIP to `dist\`. GitHub Actions builds and publishes the Windows release when the version in `VERSION` changes or the workflow is run manually.

## License and dependencies

PDFWorker source is distributed under AGPL-3.0-or-later. PyMuPDF is available under AGPL or a commercial license. The portable build also includes third-party packages with their own licenses in their distribution metadata. English OCR data comes from [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast), licensed under Apache 2.0. FFmpeg is distributed by [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg); see its upstream licensing and [FFmpeg](https://ffmpeg.org/legal.html) for the applicable build terms and source availability.
