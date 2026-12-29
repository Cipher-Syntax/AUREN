# AUREN Mobile Application

The AUREN mobile application is built with React Native and Expo using Expo Router. All application source files are JavaScript (`.js`), and interface styling uses React Native's built-in `StyleSheet` API with shared monochromatic dark-mode design tokens. Backend requests use the centralized `axios` client in `src/services/apiClient.js`.

## Setup

```bash
cd mobile
npm install
npx expo start
```

Use the Expo CLI output to open the app on a physical Android device.

## Verification

```bash
npx expo-doctor
npx expo export --platform android
```

The export command bundles the JavaScript app for Android and writes generated output to the git-ignored `dist/` directory. Unit 12 API client behavior is verified with temporary Node behavior checks against a local stub HTTP server; no test framework was added.

## Structure

- `src/app/` — Expo Router screens and layouts.
- `src/components/` — Reusable UI components (placeholder until later units).
- `src/constants/theme.js` — Shared monochromatic colors, spacing, radii, typography, shadows, opacity, and line-height helper.
- `src/hooks/` — Custom React hooks (placeholder until later units).
- `src/services/apiClient.js` — Centralized axios backend client (`apiRequest`, `ApiError`, 45-second default timeout, `/api/v1/` prefixing, optional per-request Bearer token, envelope validation, and typed error normalization).
- `src/types/` — Shared JSDoc data contracts (placeholder until later units).
- `assets/` — Static app icons, splash assets, and images.
- `modules/` — Reserved for custom native Android integration in later units.

The current foundation renders only the static AUREN entry screen. Unit 12 adds the service-only API client; no screen imports it yet. Authentication, dashboard, and native Android functionality belong to later units. Later custom native functionality requires an Expo development build rather than Expo Go.

## Environment

Backend configuration is supplied through `EXPO_PUBLIC_API_URL` in `mobile/.env`, which is ignored by git. The value is the backend origin only, for example `http://192.168.1.20:8000` with no `/api/v1` suffix; the API client appends `/api/v1/`. On a physical Android device, use a backend address reachable from the device. A missing or blank value fails at request time with `ApiError` code `API_NOT_CONFIGURED`; a malformed or non-origin value fails with `INVALID_API_URL`. `mobile/.env.example` contains only the blank `EXPO_PUBLIC_API_URL=` placeholder; never commit real credentials, tokens, or local `.env` values.

## API Client

`axios` is the mobile HTTP dependency, installed through `npx @expo/agent-cli install axios` and declared in `package.json`. `npm install` installs it with the rest of the dependencies.

`apiRequest(path, options)` returns a Promise resolving to the backend success envelope's `data` payload (unchanged, including `null`) and rejecting with `ApiError` on failure:

```js
import { ApiError, apiRequest } from "./src/services/apiClient";

const data = await apiRequest("/auth/login/", {
    method: "POST",
    body: { username: "example-user", password: "example-password" },
});

const devices = await apiRequest("/devices/", {
    token: accessToken,
});
```

- `path` must begin with a single `/`; the client builds `<origin>/api/v1<path>` and preserves query strings.
- `method` defaults to `GET` and supports `GET`, `POST`, `PATCH`, `PUT`, and `DELETE`.
- `body` is serialized as JSON with `Content-Type: application/json` when provided; omitted bodies send no body.
- `token` is optional and per-request only, adding `Authorization: Bearer <token>`; Unit 12 does not store or refresh tokens.
- `headers` are additional headers; client-managed `Accept`, `Content-Type`, and `Authorization` values take precedence.
- `timeoutMs` defaults to `45000` ms and accepts a positive finite override.
- `ApiError` extends `Error` with `name: "ApiError"`, `code`, safe `message`, and `status` (`number` for HTTP responses, otherwise `null`). Backend error-envelope codes and messages pass through; non-envelope HTTP errors use `HTTP_ERROR`; malformed success envelopes use `INVALID_RESPONSE`; timeouts use `OPERATION_TIMEOUT`; network failures use `NETWORK_UNAVAILABLE`; invalid requests use `INVALID_REQUEST`; unexpected failures use `API_REQUEST_FAILED`.

Unit 12 is service-only: it adds no authentication screens, token storage or global auth state, token refresh/logout flows, dashboard/UI changes, domain service wrappers, retries, caching, offline queueing, ESLint/test tooling, or native Android code.
