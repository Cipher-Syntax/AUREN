# AUREN Mobile Application

The AUREN mobile application is built with React Native and Expo using Expo Router. All application source files are JavaScript (`.js`), and interface styling uses React Native's built-in `StyleSheet` API with shared monochromatic dark-mode design tokens. Backend requests use the centralized `axios` client in `src/services/apiClient.js`, Unit 13 authentication uses `expo-secure-store` for secure session storage, Unit 14 provides the authenticated dashboard, four-tab navigation shell, assistant status display/preview, and connection status card, Unit 15 provides authenticated device management with registration, details, metadata editing, and read-only capabilities, and Unit 16 provides the authenticated conversation interface with conversation listing, optional-title creation, ordered message history, and user-message sending.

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

The export command bundles the JavaScript app for Android and writes generated output to the git-ignored `dist/` directory. Unit 12 API client behavior, Unit 13 authentication service/storage behavior, Unit 14 assistant-status/health-helper/connection-service/connection-hook behavior, Unit 15 device constants/services/hooks, and Unit 16 conversation constants/service/hooks are verified with temporary Node behavior checks using local stubs and mocked hooks/SecureStore/Expo modules (not committed); no test framework or ESLint tooling was added. Runtime verification on a physical Android device is manual when a device is attached: unauthenticated launch to login without protected flash, register/login/logout and validation/error states, session restoration across relaunch, logout clearing session across relaunch, local sign-out when the backend is unreachable, navigating all four tabs, cycling the assistant status preview states with selected accessibility state, seeing connection checking → connected against the reachable backend (and offline → retry when unreachable), confirming Settings account info/logout, and exercising the Unit 15 device flows and Unit 16 conversation flows described below. Android Studio and emulators are not used.

## Structure

- `src/app/` — Expo Router routes and layouts: root `_layout.js` (`AuthProvider`, splash screen handling, root Stack, and auth redirects), `(auth)/login.js`, `(auth)/register.js`, `(app)/_layout.js` (`AssistantStatusProvider` plus the four-tab `Tabs` navigator), `(app)/index.js` (Dashboard), `(app)/conversations/` (nested conversations `Stack`: `_layout.js`, `index.js` list, `new.js` optional-title creation, `[id].js` history and composer), `(app)/devices/` (nested devices `Stack`: `_layout.js`, `index.js` list, `register.js` form, `[id].js` details/edit), and `(app)/settings.js` (account info and logout).
- `src/components/` — Presentational components: auth components (`AuthScreenLayout.js`, `AuthTextField.js`), Unit 14 shared/dashboard components (`ScreenLayout.js`, `ScreenHeader.js`, `SurfaceCard.js`, `ActionButton.js`, `AssistantStatusDisplay.js`, `AssistantStatusPreview.js`, `ConnectionStatusCard.js`), Unit 15 device components (`ScreenBackButton.js`, `DeviceStatusBadge.js`, `DeviceCard.js`, `CapabilityItem.js`), and Unit 16 conversation components (`ConversationCard.js`, `MessageBubble.js`, `MessageComposer.js`). `ScreenLayout.js` adds `keyboardShouldPersistTaps="handled"` so form buttons work while the keyboard is open.
- `src/constants/` — `theme.js` shared monochromatic colors, spacing, radii, typography, shadows, opacity, and line-height helper; `assistantStatus.js` frozen assistant status list, default `idle`, labels, and strict validator; `device.js` frozen status/execution-mode constants, labels, backend-matching field limits, strict validators, and safe unknown fallbacks; `conversation.js` 200-character title limit, `Untitled conversation` fallback, frozen message roles/labels, strict role validator, and safe role/title/timestamp helpers.
- `src/hooks/` — `useAuth.js` (`AuthProvider`/`useAuth` session context), `useAssistantStatus.js` (`AssistantStatusProvider`/`useAssistantStatus` in-memory status context), `useConnectionStatus.js` (focus/retry backend health probe state), Unit 15 hooks `useDevices.js` (focus/refresh device list), `useDeviceDetails.js` (detail/capabilities, manual refresh, metadata update), and `useDeviceRegistration.js` (identifier/prefill preparation and registration delegation), and Unit 16 hooks `useConversations.js` (focus/refresh conversation list), `useConversationCreation.js` (creation submission boundary), and `useConversationDetails.js` (conversation/messages, manual refresh, message send state).
- `src/services/` — `apiClient.js` centralized axios client (`apiRequest`, `apiHealthRequest`, `ApiError`, 45-second default API timeout, 5-second health timeout, `/api/v1/` prefixing, optional per-request Bearer token, envelope validation, and typed error normalization), `authStorage.js` (`expo-secure-store` session wrapper), `authService.js` (auth API/session state with single-flight refresh-on-401), `connectionService.js` (strict health-payload validation over `apiHealthRequest`), `conversationService.js` (authenticated, strictly validated conversation/message API wrappers over existing Unit 05 endpoints), `deviceIdentityService.js` (persistent install identifier and Expo metadata prefill), and `deviceService.js` (authenticated, strictly validated device API wrappers over existing Unit 04 endpoints).
- `src/types/` — Shared JSDoc data contracts (placeholder until later units).
- `assets/` — Static app icons, splash assets, and images.
- `modules/` — Reserved for custom native Android integration in later units.

Unit 13 provides authentication screens and the protected route group; Unit 14 provides the authenticated dashboard, four-tab navigation, assistant status display/preview, and backend connection status; Unit 15 provides the Devices nested stack, device registration, details, metadata editing, and read-only capabilities; Unit 16 provides the Conversations nested stack, conversation creation, ordered message history, and user-message sending. Assistant runtime/voice UI, settings preferences, and native Android functionality belong to later units. Later custom native functionality requires an Expo development build rather than Expo Go.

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
- `(app)` is the protected route group. Its `_layout.js` wraps the four-tab `Tabs` navigator in `AssistantStatusProvider`; `(app)/settings.js` shows the signed-in username (and email when present) plus logout, while the Dashboard, Conversations, and Devices tabs are described below.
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

Unit 14 dashboard and full tab navigation (conversations/devices/settings tabs), assistant orb/status states, connection status, settings screens, device management UI, conversation UI, voice runtime, native Android work, password reset/social login/biometric login, and automatic retries beyond the single refresh plus one retry are out of scope for Unit 13. Unit 14 now adds the dashboard, full tab navigation, assistant status/preview, connection status, and Settings account/logout screens.

## Dashboard and Navigation

Unit 14 adds the authenticated application shell and dashboard without new dependencies or backend changes:

- **Four-tab navigation:** `(app)/_layout.js` registers exactly `Dashboard` (`index`), `Conversations`, `Devices`, and `Settings` in that order inside `Tabs` wrapped by `AssistantStatusProvider`. Tab titles, labels, and accessibility labels match, tab-bar colors/fonts use theme tokens, and `expo-symbols` `SymbolView` icons use platform names with active/inactive tint colors and `accessible={false}`. `Conversations` is replaced by the Unit 16 nested stack described below; `Devices` is replaced by the Unit 15 nested stack described below.
- **Dashboard:** `(app)/index.js` uses `ScreenLayout`, `ScreenHeader` (`AUREN` / `Dashboard`), and two cards: user-visible **Assistant status** and **Connection**. It does not show account details or logout.
- **Assistant status:** `constants/assistantStatus.js` defines frozen statuses `idle`, `listening`, `processing`, `speaking`, default `idle`, labels, and strict `isAssistantStatus`. `useAssistantStatus.js` exports `AssistantStatusProvider`/`useAssistantStatus` with in-memory `{ status, setStatus }`, ignoring invalid values and throwing outside the provider. `AssistantStatusDisplay` renders each state's label, supporting copy, and platform icon using monochrome `colors.ai*` tokens and `accessibilityLiveRegion="polite"`; unknown status falls back to `idle`. `AssistantStatusPreview` is visibly labeled `Preview assistant state` with preview-only caption text, renders four accessible selected-state buttons in canonical order, and calls `onSelectStatus`; it owns no state.
- **Connection status:** `apiClient.js` preserves existing `apiRequest` behavior and adds `API_HEALTH_TIMEOUT_MS = 5000` and `apiHealthRequest(options = {})`, which validates optional `timeoutMs`, resolves the existing API-origin rules, and sends unauthenticated `GET ${origin}/health/` with `Accept: application/json`, no body, no Authorization header, no retry/refresh/logging, and existing envelope/error mapping. `connectionService.js` exposes `checkBackendConnection()` and strictly validates the health payload (`status === "ok"`, `service === "auren-backend"`), throwing safe `INVALID_RESPONSE` otherwise. `useConnectionStatus()` returns `{ status, retry }`, starts `checking`, probes on Dashboard focus via `useFocusEffect`, maps every failure to `offline`, guards concurrent probes, ignores late results after unmount, and exposes manual retry without polling or auth interaction. `ConnectionStatusCard` shows `Checking connection`, `Connected`, or `Offline` with matching icons/copy and shows the secondary `Retry` `ActionButton` only when offline.
- **Reusable primitives:** `ScreenLayout`, `ScreenHeader`, `SurfaceCard`, and `ActionButton` provide the shared safe-area/scroll shell, heading, card, and button variants (`primary`/`secondary`/`outline`, disabled/busy states, 48 px minimum height, accessible roles/states).
- **Settings and logout:** `(app)/settings.js` shows the sanitized `useAuth().user` username and optional email in a `SurfaceCard`, and a full-width secondary `Log out` `ActionButton` (busy label `Logging out...`) guarded against duplicate taps with an accessible live-region error `Unable to log out. Please try again.`. Logout reuses Unit 13's `useAuth().logout`, clearing local session state and returning to login even when the backend request fails.
- **Non-goals:** Unit 14 adds no voice/microphone controls, runtime-driven assistant transitions/animations, settings preferences/profile actions, device or conversation features, connection polling, native Android code, backend changes, or new dependencies/tooling.

## Device Management

Unit 15 replaces the Devices placeholder with an authenticated device-management flow using the existing Unit 04 device endpoints and Unit 13's `authenticatedRequest`. It adds no dependencies, backend/database changes, native Android code, or theme changes:

- **Nested stack:** `src/app/(app)/devices/_layout.js` renders a header-hidden `Stack` with `unstable_settings = { anchor: "index" }` and the theme background. It contains `index.js` (list), `register.js` (registration form), and `[id].js` (details with inline metadata editing). The four-tab shell and root auth redirects are unchanged. Back buttons return to `/(app)/devices`, using `router.replace` when there is no navigation history.
- **Local identity and prefill:** `deviceIdentityService.js` reads or creates the app-install `device_identifier` under SecureStore key `auren.device.identifier.v1` (separate from the auth session key and not cleared on logout). Generated identifiers are non-secret, URL-safe lowercase strings no longer than 128 characters; invalid or blank stored values are replaced, and storage failures throw a safe `ApiError` (`DEVICE_IDENTITY_FAILED`) without exposing raw details. `getDeviceRegistrationPrefill()` synchronously derives trimmed, single-line, length-capped metadata from `expo-device` (`deviceName`/`modelName`, manufacturer, model, `osVersion`) and `expo-constants` (`expoConfig.version`), falling back to `My AUREN device` for a missing/blank name.
- **Registration:** The registration screen shows the generated identifier read-only and editable prefilled fields for name (required), manufacturer, model, Android version, and app version. It has no status or capability inputs, validates lengths and required name, guards duplicate submits, submits only the six metadata fields (trimmed, with empty optional strings included), and maps `409` / `DEVICE_IDENTIFIER_CONFLICT` to the safe message `This device identifier is already registered to another account.` without regenerating the identifier. Success uses `router.replace` to the new device's details route; other failures stay on the form with values preserved and a safe accessible error.
- **Service boundary:** `deviceService.js` uses `authenticatedRequest` only for backend calls and exposes `listDevices`, `registerDevice`, `getDevice`, `updateDevice`, `getDeviceCapabilities`, and `getDeviceDetails`. It validates positive integer ids and metadata-only inputs (rejecting status, capabilities, identifiers on update, owner/timestamps, and unknown fields), trims and caps strings, strictly sanitizes device/capability payloads, maps malformed successful payloads to `INVALID_RESPONSE`, and preserves backend `ApiError` codes/statuses including `409` and `404`. `getDeviceDetails` fetches device and capabilities concurrently. No capability mutation/POST call exists in this unit.
- **List and details hooks:** `useDevices` returns `{ devices, status, refresh }`, loads on focus via `useFocusEffect`, refreshes manually, guards duplicate requests, and ignores late results after unmount. `useDeviceDetails(deviceId)` returns `{ device, capabilities, status, isRefreshing, refreshError, refresh, updateMetadata }`; invalid ids become `not_found` without a request, `404`/`NOT_FOUND` maps to `not_found`, manual Refresh re-fetches both device and capabilities, and a non-404 refresh failure keeps existing content visible while setting `refreshError`. `updateMetadata` calls metadata-only PATCH, updates local device state, leaves capabilities unchanged, and propagates errors. `useDeviceRegistration` prepares identifier/prefill with loading/ready/error/retry states and delegates registration on submit.
- **Details and editing:** The details screen validates the route id strictly (`/^[1-9]\d*$/` within safe integer range), displays all device metadata, status, and formatted timestamps (`Not provided`/`Not available` fallbacks), and shows capabilities read-only with supported/unsupported icons and text, execution mode, and formatted details or empty-state copy. `Edit device` edits only name, manufacturer, model, Android version, and app version via `PATCH`; identifier, status, and timestamps stay visible and read-only, `Cancel` discards edits, and save errors preserve input safely. Manual Refresh re-fetches device and capabilities, showing a safe live-region notice on failure while retaining existing content. There are no delete, status-edit, or capability add/edit/delete/replace controls.
- **Verification notes:** Temporary Node behavior checks cover device constants/validators, `deviceService` request paths/bodies/validation/sanitization/error propagation, `deviceIdentityService` identifier generation/reuse/prefill/error handling, and all three hooks with mocked services, SecureStore, Expo constants/device, and React hook runtime. Physical-device runtime verification is manual when an Android device is attached and covers registration prefill/identifier/conflict/error handling, list loading/empty/focus refresh, details metadata/status/timestamps/capabilities, metadata-only edit/save/cancel/error, refresh success/failure preserving content, back/deep-link fallback, and unchanged tabs/logout/login. If no device is attached, device runtime checks are not claimed.

## Conversation Management

Unit 16 replaces the Conversations placeholder with an authenticated conversation flow using the existing Unit 05 conversation/message endpoints and Unit 13's `authenticatedRequest`. It adds no dependencies, backend/database changes, native Android code, or theme changes:

- **Nested stack:** `src/app/(app)/conversations/_layout.js` renders a header-hidden `Stack` with `unstable_settings = { anchor: "index" }` and the theme background. It contains `index.js` (conversation list), `new.js` (optional-title creation form), and `[id].js` (conversation history and message composer). The four-tab shell and root auth redirects are unchanged. Back buttons return to `/(app)/conversations`, using `router.replace` when there is no navigation history.
- **List and creation:** `useConversations` loads the authenticated user's conversations in server order on focus via `useFocusEffect`, refreshes after returning from creation or a conversation, supports Retry after errors, and guards duplicate/in-flight requests and unmounted state. The list screen shows loading, error/Retry, empty, and loaded states with a full-width `New conversation` action available in every state; each `ConversationCard` shows the trimmed title (`Untitled conversation` fallback) and `Updated <timestamp>` (`Not available` fallback). The creation form accepts an optional title (trimmed, maximum 200 characters, blank allowed), validates overlong titles, guards duplicate submits, sends only trimmed `{ title }` to `POST /api/v1/conversations/`, preserves the title with a safe error on failure, and uses `router.replace` to open the created conversation so the form is not left in back history. No title editing or conversation deletion exists.
- **History and roles:** The conversation screen validates the route id strictly (`/^[1-9]\d*$/` within safe integer range), shows loading, `not_found`, and error/Retry states, and otherwise displays the conversation title (`Untitled conversation` fallback) and messages oldest first in monochrome `MessageBubble`s. Bubbles show visible role labels (`You`, `AUREN`, `System`, and `Unknown` fallback), alignment/shape/border distinction in addition to token colors, preserved line breaks, and safe timestamps (`Not available` fallback). The empty-history state reads `No messages yet` / `Send a message to start this conversation.` Manual Refresh re-fetches both conversation and messages; a non-404 failure keeps existing content visible with a safe live-region notice, while a `404` moves to the not-found state.
- **Message composer and sending:** `MessageComposer` is a labeled multiline input with a `Send` `ActionButton`; it disables input/Send while sending or refreshing but does not disable Send solely for blank input, so tapping Send with a blank draft shows `Message cannot be empty.` without an API call. Nonblank drafts are sent unchanged as `{ content }` to `POST /api/v1/conversations/{id}/messages/`; only the returned sanitized `user` message is appended to history. No optimistic bubble, assistant/system message, AI reply, `/assistant/command/` call, or fabricated assistant response exists. Failed sends keep the draft and existing messages and show a safe accessible error; successful sends clear the draft and errors. Duplicate sends and refresh/send races are guarded.

  **Keyboard-layout fix:** `tabBarHideOnKeyboard: true` in Tabs `screenOptions` keeps the tab bar from being included in keyboard avoidance; the conversation header (back button, `ScreenHeader`, action row) was moved into `FlatList.ListHeaderComponent` so it scrolls with messages; `MessageComposer` input `minHeight` was reduced from 72 to 48. These changes ensure the Send button stays visible above the keyboard and the tab bar does not clip the composer on real devices.
- **Service and hooks:** `conversationService.js` uses `authenticatedRequest` only and exposes `listConversations`, `createConversation`, `getConversation`, `listMessages`, `createMessage`, and `getConversationDetails`. It validates positive integer ids, optional title/unknown-field rules, and nonblank preserved message content; sends only `{ title }` or `{ content }`; strictly sanitizes conversation and message payloads to their exact fields; maps malformed successful payloads to safe `INVALID_RESPONSE`; and preserves backend `ApiError` codes/statuses including `400`/`404`/`401`/network/timeout. It exposes no delete, title-update, message-mutation, or assistant-command function. `useConversations`, `useConversationCreation`, and `useConversationDetails` own async state, safe error mapping, in-flight/mounted/id-change guards, and message append/send semantics; screens and components use hooks/constants/components only and never import `axios`, `apiClient`, `authService`, or storage directly.
- **Verification notes:** Temporary Node behavior checks cover conversation constants/helpers, `conversationService` request paths/methods/bodies/validation/sanitization/concurrency/error propagation/no-delete/no-assistant checks, all three hooks with mocked services and React hook runtime, and static source checks for routes/imports/forbidden controls/tokens/colors/logging. Physical-device runtime verification is manual when an Android device is attached and covers list loading/empty/error/retry, blank/nonblank/overlong creation, creation error preserving title, history/role labels/empty state, send success/failure/blank/duplicate behavior, refresh success/failure preserving content, keyboard/composer layout, back/deep-link fallback, unchanged tabs/logout/login, and absence of delete/rename/edit/AI controls. If no device is attached, conversation runtime checks are not claimed.
