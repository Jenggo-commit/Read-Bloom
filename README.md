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
python -m PyInstaller --noconfirm --onefile --windowed --name ReadBloom-Desktop native_app.py
```

Published `app/dist/ReadBloom-Desktop.exe` as a GitHub Release asset. The website should link to the latest release rather than committing generated binaries to the source repository.

--jeng

## Mobile app

The `mobile/` folder contains the Android and iOS Expo client.

```powershell
cd mobile
npm install
npx expo start
npx eas build --profile preview --platform android
npx eas build --profile production --platform ios
```

The preview Android profile produces an installable APK. The production iOS profile produces an App Store/TestFlight build and requires Apple Developer credentials. EAS login and an `EXPO_TOKEN` are required for cloud builds.

