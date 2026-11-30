# Read Bloom

Read Bloom is an open-source reading app that turns PDFs into a calmer book-reading experience.

## Repository layout

- `app/` - the actual Read Bloom application: FastAPI backend, reader UI, PDF import, and Windows launcher.
- `.github/workflows/` - CI and deployment workflows.

## Run the app locally

```powershell
cd app
python -m uvicorn app:app --reload --port 8000
```

Open `http://127.0.0.1:8000`.

## Build the Windows app

```powershell
cd app
python -m PyInstaller --noconfirm --onedir --name ReadBloom --add-data "assets;assets" launcher.py
```

Publish `app/dist/ReadBloom/ReadBloom.exe` as a GitHub Release asset. The website should link to the latest release rather than committing generated binaries to the source repository.

