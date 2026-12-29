# AUREN Mobile Application

The AUREN mobile application is built with React Native and Expo using Expo Router. All application source files are JavaScript (`.js`), and interface styling uses React Native's built-in `StyleSheet` API with shared monochromatic dark-mode design tokens.

## Setup

```bash
cd mobile
npm install
npx expo start
```

Use the Expo CLI output to open the app on an Android emulator or device.

## Verification

```bash
npx expo-doctor
npx expo export --platform android
```

The export command bundles the JavaScript app for Android and writes generated output to the git-ignored `dist/` directory.

## Structure

- `src/app/` — Expo Router screens and layouts.
- `src/components/` — Reusable UI components (placeholder until later units).
- `src/constants/theme.js` — Shared monochromatic colors, spacing, radii, typography, shadows, opacity, and line-height helper.
- `src/hooks/` — Custom React hooks (placeholder until later units).
- `src/services/` — API and native bridge services (placeholder until later units).
- `src/types/` — Shared JSDoc data contracts (placeholder until later units).
- `assets/` — Static app icons, splash assets, and images.
- `modules/` — Reserved for custom native Android integration in later units.

The current foundation renders only the static AUREN entry screen. It adds no API client, authentication, dashboard, or native Android module yet. Later custom native functionality requires an Expo development build rather than Expo Go.

## Environment

Local environment values belong in `mobile/.env`, which is ignored by git. Only blank or example placeholders belong in `mobile/.env.example`; never commit real credentials or secret values.
