# Read Bloom

Read Bloom is a full-stack PDF-to-book reader.

## Run locally

Terminal 1:

```powershell
python -m uvicorn app:app --reload --port 8000
```

Terminal 2, after installing Node.js:

```powershell
npm install
npm run dev
```

The FastAPI app is the working backend and serves the current UI. The Next.js workspace is the framework-based frontend entry point and can be progressively migrated from the compatibility shell into native React screens.

## Download and updates

The app is installable as a PWA from a supported browser using the browser's Install/Add to Home Screen action. The service worker caches the shell for offline access. The GitHub Actions workflows validate every push and provide the deployment contract for automatically deploying both frontend and backend from `main`.

For a native Windows/macOS/Linux download, add a Tauri wrapper around the Next.js production build. The web/PWA version should remain the primary client so one deployment updates browser and mobile installs immediately.
