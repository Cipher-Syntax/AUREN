# AUREN Mobile Application

The AUREN mobile application is built with React Native and Expo using Expo Router. All application source files are JavaScript (`.js`), and interface styling uses React Native's built-in `StyleSheet` API with shared monochromatic dark-mode design tokens. Backend requests use the centralized `axios` client in `src/services/apiClient.js`, and Unit 13 authentication uses `expo-secure-store` for secure session storage.

## Setup

```bash
cd mobile
npm install
npx expo start
```

Use the Expo CLI output to open the app on a physical Android device. `expo-secure-store` is included in Expo Go; it is installed through `npx @expo/agent-cli install expo-secure-store` and declared in `package.json`, so `npm install` installs it with the rest of the dependencies.

## Verification

```bash
npx expo-doctor
npx expo export --platform android
npx expo start --offline
```

The export command bundles the JavaScript app for Android and writes generated output to the git-ignored `dist/` directory. Unit 12 API client behavior and Unit 13 authentication service/storage behavior are verified with temporary Node behavior checks using a local stub HTTP server and mocked SecureStore (not committed); no test framework or ESLint tooling was added. Runtime verification on a physical Android device is manual when a device is attached: unauthenticated launch to login without protected flash, register/login/logout and validation/error states, session restoration across relaunch, logout clearing session across relaunch, and local sign-out when the backend is unreachable. Android Studio and emulators are not used.

## Structure

- `src/app/` — Expo Router routes and layouts: root `_layout.js` (`AuthProvider`, splash screen handling, root Stack, and auth redirects), `(auth)/login.js`, `(auth)/register.js`, `(app)/_layout.js` (Tabs with only the `index` tab in Unit 13), and `(app)/index.js` (minimal signed-in placeholder with logout).
- `src/components/` — Auth presentational components: `AuthScreenLayout.js` (dark safe-area/keyboard/scroll shell with AUREN branding) and `AuthTextField.js` (labeled themed input with focus/disabled/error accessibility support and an eye button to show/hide secure password fields).
- `src/constants/theme.js` — Shared monochromatic colors, spacing, radii, typography, shadows, opacity, and line-height helper.
- `src/hooks/useAuth.js` — `AuthProvider` and `useAuth` context/hook restoring the session once, exposing sanitized auth state and login/register/logout actions without tokens.
- `src/services/apiClient.js` — Centralized axios backend client (`apiRequest`, `ApiError`, 45-second default timeout, `/api/v1/` prefixing, optional per-request Bearer token, envelope validation, and typed error normalization).
- `src/services/authStorage.js` — `expo-secure-store` wrapper for the single versioned session entry (`auren.auth.session.v1`) with strict payload validation, corrupt-entry cleanup, and `AUTH_STORAGE_FAILED` errors.
- `src/services/authService.js` — Auth API integration and module-private session state (`restoreSession`, `login`, `registerAccount`, `logout`, `subscribeToAuthChanges`, `authenticatedRequest`) with single-flight refresh-on-401, rotated-token persistence, and logout cleanup.
- `src/types/` — Shared JSDoc data contracts (placeholder until later units).
- `assets/` — Static app icons, splash assets, and images.
- `modules/` — Reserved for custom native Android integration in later units.

Unit 13 provides authentication screens and the protected placeholder route. The Unit 14 dashboard and full tab navigation replace the placeholder; device/conversation screens, assistant runtime UI, and native Android functionality belong to later units. Later custom native functionality requires an Expo development build rather than Expo Go.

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
- `token` is optional and per-request only, adding `Authorization: Bearer <token>`. `apiClient` itself stays stateless; Unit 13's `authService` manages stored tokens and passes them per request.
- `headers` are additional headers; client-managed `Accept`, `Content-Type`, and `Authorization` values take precedence.
- `timeoutMs` defaults to `45000` ms and accepts a positive finite override.
- `ApiError` extends `Error` with `name: "ApiError"`, `code`, safe `message`, and `status` (`number` for HTTP responses, otherwise `null`). Backend error-envelope codes and messages pass through; non-envelope HTTP errors use `HTTP_ERROR`; malformed success envelopes use `INVALID_RESPONSE`; timeouts use `OPERATION_TIMEOUT`; network failures use `NETWORK_UNAVAILABLE`; invalid requests use `INVALID_REQUEST`; unexpected failures use `API_REQUEST_FAILED`.

Unit 12 originally added the service-only client with no authentication screens, token storage, refresh/logout flows, UI changes, domain service wrappers, retries, caching, offline queueing, ESLint/test tooling, or native Android code. Unit 13 now builds the authentication layer on top of it.

## Authentication

### Routes and redirects

- `(auth)/login.js` and `(auth)/register.js` are the public authentication screens and navigate between each other with Expo Router.
- `(app)` is the protected route group. Its `_layout.js` renders `Tabs` with only the `index` tab in Unit 13; `(app)/index.js` shows AUREN branding, the signed-in username (and email when present), and a logout button.
- Root `_layout.js` wraps the app in `AuthProvider`, keeps the native splash visible during session restoration, and redirects with `useSegments`/`useRouter` after restoration and navigation readiness. **`Stack.Protected` is not used.** Unauthenticated users are sent to `/(auth)/login`, authenticated users are sent away from `(auth)` to `/(app)`, and session loss from logout or refresh rejection returns to login without a protected-screen flash.

### Secure storage and session behavior

- `expo-secure-store` is used with default options (no `requireAuthentication`/biometric prompt). A single versioned session payload (`auren.auth.session.v1`) contains the sanitized user (`id`, `username`, `email`) and access/refresh tokens. Tokens and passwords are never stored in AsyncStorage, `localStorage`, files, source, logs, React context, screen props, or error messages.
- `restoreSession()` restores the stored session on launch with no network request. Missing or corrupt/malformed payloads resolve unauthenticated and are cleaned up; SecureStore read failures reject with `AUTH_STORAGE_FAILED` while leaving the app unauthenticated.
- Login calls `POST /auth/login/` with trimmed username and unmodified password. Registration calls `POST /auth/register/` with trimmed username, optional trimmed email only when non-empty, and unmodified password; registration immediately establishes the returned session without a follow-up login request. Both strictly validate the returned `{ user, tokens }` payload and persist it before updating memory.
- `authenticatedRequest(path, options)` is provided by `authService` for protected API calls. It rejects caller-supplied tokens, attaches the current access token, and on HTTP `401` performs one single-flight `POST /auth/refresh/`, persists the rotated access/refresh pair before use, updates memory/listeners, and retries the original request once. Refresh `400`/`401`/`403` rejections, malformed refresh payloads, and rotated-token storage failures clear SecureStore and memory and notify `{ user: null }`; network, timeout, rate-limit, and 5xx failures keep the session intact and surface the error. A failed retry clears the session and never loops.
- `logout()` attempts `POST /auth/logout/` with `Authorization: Bearer <access-token>` and `{ refresh }`, then always clears in-memory and SecureStore session state and returns to login even when the backend request fails (network, timeout, or rejected tokens). Logout is not retried.

### Auth context and screens

```js
import { useAuth } from "./src/hooks/useAuth";

const { user, isAuthenticated, isRestoring, restoreError, login, register, logout } = useAuth();
```

`AuthProvider` owns `user` (`AuthUser | null`), `isAuthenticated`, `isRestoring`, `restoreError`, and the `login`, `register`, and `logout` actions. It restores once on mount, subscribes to auth-service changes (including refresh rejection/logout clearing `user`), unsubscribes and ignores late results on unmount, and never exposes tokens. `useAuth()` throws if used outside `AuthProvider`.

Screens and components access auth only through `useAuth()`; they never import `expo-secure-store`, `axios`, or `apiClient` directly. Login validates required username/password; registration validates required username/email-optional/password/confirm-password and password match. Password fields include an accessible Show/Hide eye button rendered with the existing `expo-symbols` dependency (no new package). Errors are shown in accessible live regions with safe messages, optional email is never required, and no password reset, password-strength meter, remember-me, social login, or biometric login is included.

### Auth endpoints

Mobile uses the existing `/api/v1/` endpoints:

- `POST /auth/register/` — public; `{ username, password, email? }`.
- `POST /auth/login/` — public; `{ username, password }`.
- `POST /auth/refresh/` — public; `{ refresh }`, rotating and blacklisting the previous refresh token.
- `POST /auth/logout/` — authenticated with `Authorization: Bearer <access-token>`; `{ refresh }`.

No `/auth/me/` endpoint exists. Unit 13 adds no password reset/change, email verification, account deletion, profile editing, or backend changes.

### Non-goals

Unit 14 dashboard and full tab navigation (conversations/devices/settings tabs), assistant orb/status states, connection status, settings screens, device management UI, conversation UI, voice runtime, native Android work, password reset/social login/biometric login, and automatic retries beyond the single refresh plus one retry are out of scope for Unit 13.
