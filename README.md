# Read Bloom

Read Bloom is an open-source native reading app that turns PDFs into a calmer book-reading experience.

## Repository layout

- `app/` - the actual Read Bloom desktop application and PDF reader.
- `.github/workflows/` - CI and deployment workflows.

## Run the native app locally

```powershell
cd app
python native_app.py
```

This opens a real desktop window. It does not use a browser, localhost, or a web server. Use **Import PDF** inside the app to open a file directly.

## Build the Windows app

```powershell
cd app
python -m PyInstaller --noconfirm --onefile --windowed --name ReadBloomNative native_app.py
```

Published `app/dist/ReadBloomNative.exe` as a GitHub Release asset. The website should link to the latest release rather than committing generated binaries to the source repository.

--jeng

