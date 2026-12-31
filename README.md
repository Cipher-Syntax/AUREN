# AUREN

### An intelligent presence.

AUREN is an AI-powered, voice-controlled Android assistant designed to make everyday device interactions more natural, accessible, and convenient.

With conversational artificial intelligence, hands-free voice interaction, and native Android device integration, AUREN aims to provide an intelligent assistant that can understand requests, respond naturally, and perform supported device operations.

The goal is to create an assistant that feels less like a traditional command-based tool and more like a natural presence on your device.

## Vision

AUREN aims to bring conversational intelligence and practical device control together in a single Android application.

Instead of navigating through multiple menus or manually performing routine operations, users can communicate with AUREN using natural language.

Whether asking a question, having a conversation, or requesting a supported device operation, AUREN is designed to understand the user's intent and respond accordingly.

## Core Features

### Voice Interaction

- Hands-free activation using the wake phrase **"Hey Auren."**
- Local wake-word detection.
- Speech-to-text recognition.
- Natural text-to-speech responses.
- Voice interaction while the application runs in the background, subject to Android restrictions.
- Listening, processing, speaking, and idle states.

### AI Conversation

- Natural-language conversations.
- Context-aware responses.
- Conversation history and persistence.
- Integration with configurable cloud AI providers.
- Structured interpretation of user requests.

### Device Control

- Launch supported applications.
- Open Android settings.
- Control supported device functions.
- Retrieve device information.
- Execute supported operations through native Android capabilities.
- Provide feedback based on actual execution results.

### Intelligent Action Execution

- Structured AI tool calling.
- Predefined and validated device actions.
- Permission and capability verification.
- Explicit confirmation for sensitive operations.
- Separate normal and root-enabled execution modes.
- Native execution result reporting.

### Background Operation

- Android foreground service.
- Persistent notification.
- Local wake-word monitoring.
- Assistant activation, pausing, and stopping controls.
- Background runtime management within Android's platform restrictions.

## Architecture Philosophy

AUREN follows a backend-first architecture with clearly separated responsibilities.

The backend acts as the single source of truth for application-owned data, authentication, business logic, conversations, AI orchestration, tool definitions, and activity records.

The Android application provides the user interface and communicates with the backend.

The native Android layer handles device-specific functionality, including microphone access, background services, permissions, and actual device-action execution.

AI-generated actions are never treated as executable instructions by themselves. They must pass through predefined tool schemas, authorization checks, and native validation before execution.

## Privacy and Security

Privacy and security are fundamental to AUREN's design.

- Wake-word detection is intended to happen locally on the device.
- Microphone audio is not continuously streamed to cloud services.
- Speech recognition is activated after wake-word detection or explicit user activation.
- Authentication protects user-owned application data.
- Device actions are restricted to predefined capabilities.
- Native Android independently validates device operations.
- Sensitive operations require explicit user confirmation.
- Raw microphone audio is not persisted by default.

Cloud AI functionality requires an internet connection. Basic supported device operations should remain available offline whenever the required Android capabilities are available.

## Design Philosophy

AUREN uses a monochromatic visual identity built around black, white, and neutral gray.

Its interface is designed to be:

- Minimal and distraction-free.
- Dark-mode only.
- Clean and modern.
- Consistent and accessible.
- Responsive to voice interaction.
- Focused on functionality rather than unnecessary decoration.

The visual experience should reflect AUREN's identity: calm, intelligent, and professional.

## Technology

AUREN is built around the following technologies:

- **React Native and Expo** for the Android application.
- **JavaScript** for mobile application development.
- **Kotlin** for native Android functionality.
- **React Native StyleSheet** for interface styling.
- **Python and Django** for backend development.
- **Django REST Framework** for API development.
- **PostgreSQL** for persistent application data.
- **Cloud LLM providers** for conversational intelligence.

Additional infrastructure will be introduced when required by actual application features.

## Backend Setup

The Django backend lives in `backend/` and uses PostgreSQL as its persistent database.

Database connection settings are supplied through environment variables in `backend/.env` (ignored by git) or the deployment environment. See `backend/.env.example` for the complete variable list; never commit real credentials.

- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` configure the individual PostgreSQL connection values.
- `DATABASE_URL`, when set, overrides the individual `DB_*` values with a PostgreSQL connection URL.

Django migrations use the standard workflow from the `backend/` directory with the project virtual environment:

```bash
python manage.py check
python manage.py check --database default
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py showmigrations
python manage.py migrate --plan
```

When models change in later units, run `python manage.py makemigrations`, review the generated migration files, and apply them with `python manage.py migrate`.

### Authentication API

Authentication uses Django's built-in `User` model and SimpleJWT tokens with refresh-token rotation and blacklist-after-rotation. All endpoints are under `/api/v1/auth/` and use the standard AUREN response envelopes.

| Method | Endpoint | Authentication | Purpose |
|---|---|---|---|
| POST | `/api/v1/auth/register/` | Public | Create an account and return user data plus access/refresh tokens |
| POST | `/api/v1/auth/login/` | Public | Authenticate and return user data plus access/refresh tokens |
| POST | `/api/v1/auth/refresh/` | Public | Rotate a refresh token and return a new access/refresh pair |
| POST | `/api/v1/auth/logout/` | Bearer access token | Blacklist the authenticated user's refresh token |

Registration request body accepts `username` (required), `password` (required), and optional `email`. Login accepts `username` and `password`. Refresh and logout accept `refresh`.

Success responses follow `{"success": true, "data": {...}, "message": "..."}`. Error responses follow `{"success": false, "error": {"code": "...", "message": "..."}}`. User objects never include password hashes, and logout requires `Authorization: Bearer <access-token>` plus the user's own refresh token.

### Device API

Device endpoints require a valid Bearer access token and are scoped to the authenticated owner. All endpoints are under `/api/v1/devices/` and use the standard AUREN response envelopes.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/devices/` | List the authenticated user's devices |
| POST | `/api/v1/devices/register/` | Register a device or idempotently update the owner's existing device |
| GET | `/api/v1/devices/{id}/` | Retrieve an owned device |
| PATCH | `/api/v1/devices/{id}/` | Update owned device metadata or status |
| GET | `/api/v1/devices/{id}/capabilities/` | Retrieve the device's registered capabilities |
| POST | `/api/v1/devices/{id}/capabilities/` | Atomically replace the device's reported capabilities |

Device registration accepts `device_identifier` (required, globally unique) and `name` (required), plus optional `manufacturer`, `model`, `android_version`, `app_version`, `status` (`active`, `inactive`, or `offline`), and `capabilities`. Re-registering the same `device_identifier` for its current owner updates that device; an identifier owned by another user returns HTTP `409` with code `DEVICE_IDENTIFIER_CONFLICT`.

Each capability accepts `action` (required), `supported` (required boolean), `execution_mode` (`normal`, `root`, or `both`), and optional JSON-object `details`. Capability replacement replaces the complete set; an empty list clears it. Requests to another user's device or capabilities return HTTP `404`.

### Conversation API

Conversation endpoints require a valid Bearer access token and are scoped to the authenticated owner. All endpoints are under `/api/v1/conversations/` and use the standard AUREN response envelopes.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/conversations/` | List the authenticated user's conversations ordered by most recent activity (`-updated_at, -id`) |
| POST | `/api/v1/conversations/` | Create a conversation with an optional `title` (max 200 characters, defaults to `""`) |
| GET | `/api/v1/conversations/{id}/` | Retrieve an owned conversation |
| DELETE | `/api/v1/conversations/{id}/` | Delete an owned conversation and cascade its messages |
| GET | `/api/v1/conversations/{id}/messages/` | Retrieve the conversation's messages ordered oldest first (`created_at, id`) |
| POST | `/api/v1/conversations/{id}/messages/` | Append a `user` message to the owned conversation |

Conversation representations contain only `id`, `title`, `created_at`, and `updated_at`. Message representations contain only `id`, `role`, `content`, `created_at`, and `updated_at`.

Message creation accepts required nonblank `content` (stored as supplied) and optionally `role: "user"`; any other role is rejected, and public clients cannot create `assistant` or `system` messages. Creating a message refreshes the parent conversation's `updated_at`. Unknown fields are rejected with HTTP `400`. Another user's or nonexistent conversation returns HTTP `404`.

### Tool Registry (Internal)

The backend tool registry is application-managed and internal-only. Unit 06 adds no HTTP endpoints, serializers, views, or API routes for tools. Tool definitions are stored in PostgreSQL as `ToolDefinition` rows and seeded with the 10 predefined AUREN device actions through a reviewed data migration; there is no public write or editing API.

Internal services in `apps.tools.services` provide:

- `list_tools()` — returns all registered tool definitions ordered by `name` ascending. Each representation contains only `name`, `description`, `input_schema`, `required_capabilities`, `permission_requirements`, `requires_confirmation`, and `expected_result`.
- `validate_tool_request(user, tool_name, arguments, device=None)` — validates an authenticated user, exact tool existence, strict arguments, and optional owned-device authorization/availability. It returns normalized arguments and metadata for later orchestration; it does not execute device actions.

Validation failures raise typed `ToolRegistryError` subclasses with stable codes: `AUTHENTICATION_REQUIRED`, `TOOL_NOT_FOUND`, `INVALID_ARGUMENTS`, `PERMISSION_DENIED`, and `CAPABILITY_UNAVAILABLE`.

Argument schemas are strict JSON-object schemas: unknown tool names and unexpected arguments are rejected, missing required arguments are rejected, types are never coerced (for example, booleans are not accepted as integers), and optional schema defaults are applied to the normalized result without mutating the caller's input.

When a device is supplied, it must be owned by the authenticated user; ownership is checked before capability checks. Every required capability must have a matching `DeviceCapability` row for that device with `supported=True`. Capability `execution_mode` values (`normal`, `root`, or `both`) and `details` are returned as metadata for native enforcement; the backend does not grant Android permissions or root access.

| Tool | Purpose | Arguments | Required capability | Permission requirement | Confirmation |
|---|---|---|---|---|---|
| `app.open` | Open an installed application | `package_name` (Android package pattern, max 255 chars) | `app.open` | `app_visibility` | No |
| `settings.open` | Open a supported Android settings page | `section` (`wifi`, `bluetooth`, `sound`, `display`, `battery`, `apps`, `location`, `security`, `accessibility`, `device_info`) | `settings.open` | `system_settings` | No |
| `wifi.set` | Request a supported Wi-Fi operation | `enabled` (boolean) | `wifi.set` | `wifi_control` | Yes |
| `mobile_data.set` | Request a supported mobile-data operation | `enabled` (boolean) | `mobile_data.set` | `mobile_data_control` | Yes |
| `bluetooth.set` | Request a supported Bluetooth operation | `enabled` (boolean) | `bluetooth.set` | `bluetooth_control` | Yes |
| `volume.set` | Adjust device volume | `level` (integer, 0–100) | `volume.set` | `audio_control` | No |
| `brightness.set` | Adjust screen brightness | `level` (integer, 0–100) | `brightness.set` | `brightness_control` | No |
| `flashlight.set` | Enable or disable the flashlight | `enabled` (boolean) | `flashlight.set` | `camera` | No |
| `device.info` | Retrieve supported device information | `{}` only | `device.info` | None | No |
| `assistant.stop` | Stop or pause assistant operation | Optional `mode` (`stop` or `pause`, default `stop`) | None | None | No |

Confirmation metadata is exposed by the registry, but confirmation persistence and approval flows belong to later units. Actual device execution results use the standard `{success, action, message, error_code, data}` contract.

### AI Provider (Internal)

Unit 07 adds the provider-independent `AIProvider` interface and an OpenRouter integration behind it in `apps.ai_engine`, using the official `openai` Python SDK as an OpenAI-compatible client (`openai==3.76.1`). Requests target OpenRouter's Responses API at `https://openrouter.ai/api/v1/responses`. The internal contract accepts normalized text-chat messages (`system`, `user`, and `assistant`) with optional `temperature`, `max_output_tokens`, normalized tool definitions, and `tool_choice`, and returns normalized text content, model, `completed` finish reason, token usage, and structured tool calls. Conversation orchestration, prompt management, and message persistence are added in Unit 08; normalized tool definitions and structured tool calling are added in Unit 09.

Provider settings are supplied through environment variables in `backend/.env` (ignored by git) or the deployment environment. See `backend/.env.example` for the variable list; never commit real credentials.

- `AI_PROVIDER` — must be `openrouter` for the implemented provider.
- `AI_API_KEY` — required OpenRouter API key; never logged or returned.
- `AI_MODEL` — required OpenRouter model identifier. The configured default is `nvidia/nemotron-3.5-lightning:free`, a free-tier Nemotron model on OpenRouter.
- `AI_BASE_URL` — OpenRouter API base URL; defaults to `https://openrouter.ai/api/v1`.
- `AI_TIMEOUT_SECONDS` — request timeout in seconds (default `30.0`).
- `AI_MAX_RETRIES` — official SDK retry count (default `0`; automatic retries are disabled by default).
- `AI_CONTEXT_MAX_MESSAGES` — maximum number of recent `user`/`assistant` messages included in each orchestrated provider request (default `20`; must be a strictly positive integer).

OpenRouter's free-tier models have no per-token cost when served by a free endpoint, but rate limits, availability, and data-handling policies are controlled by OpenRouter and can change. A free key and model are sufficient for local smoke testing, but production reliability is not guaranteed.

Settings are validated when the provider is constructed, so Django checks, migrations, and default automated tests do not require local AI credentials. `apps.ai_engine.providers.configured_provider.get_configured_provider()` builds the configured `OpenRouterProvider`, and OpenAI-compatible SDK usage is confined to the configured provider module. Provider failures raise typed `AIEngineError` subclasses with stable codes: `AI_PROVIDER_NOT_CONFIGURED`, `INVALID_AI_REQUEST`, `AI_PROVIDER_ERROR`, `NETWORK_UNAVAILABLE`, and `OPERATION_TIMEOUT`.

Unit 07 itself adds no HTTP endpoints, serializers, views, or API routes for AI providers or assistant commands. Provider configuration and smoke testing are internal-only; Unit 08 adds the assistant command endpoint below.

After setting `AI_API_KEY` in `backend/.env` (with `AI_PROVIDER=openrouter` and `AI_MODEL` configured), a manual smoke test can be run from `backend/`:

```bash
python manage.py ai_provider_smoke --message "Hello from AUREN"
```

The command sends one user message through the configured provider, writes only the normalized response text to stdout, and exits non-zero with a safe `CommandError` message on failure. It does not persist conversations or messages.

Automated provider tests use injected or mocked clients and make no live network calls by default. An optional live provider test is skipped unless explicitly enabled with local credentials:

```bash
RUN_AI_PROVIDER_LIVE_TESTS=1 python manage.py test apps.ai_engine
```

### Assistant Command API

Unit 08 adds conversation orchestration on top of the Unit 05 conversation persistence and Unit 07 provider abstraction, and Unit 09 adds structured AI tool calling on top of the Unit 04 device model and Unit 06 tool registry. The only assistant endpoint is authenticated `POST /api/v1/assistant/command/`; no confirmation, settings, or history endpoints are added.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/assistant/command/` | Generate and persist an AI response and validated tool requests for an authenticated user command |

Request body accepts:

- `message` (required string) — nonblank user command; stored and sent as supplied without trimming.
- `conversation_id` (optional positive integer) — an existing conversation owned by the authenticated user. When omitted, a new owned conversation with an empty title is created automatically.
- `device_id` (optional positive integer) — an existing device owned by the authenticated user. It is required when a returned tool declares required capabilities; tools with no required capabilities may validate without a device.

Unknown fields, blank/non-string messages, and invalid `conversation_id`/`device_id` values return HTTP `400` with the standard `VALIDATION_ERROR` envelope and persist nothing. Another user's or nonexistent conversation or supplied device returns HTTP `404` (`NOT_FOUND`) and persists nothing.

On success the endpoint returns HTTP `201 Created` with the standard success envelope and message `Assistant response generated successfully.` The `data` object contains exactly `conversation`, `user_message`, `assistant_message`, and `tool_requests` using the existing conversation/message representations. `assistant_message` is `null` when the provider returned no nonblank text (for example, a tool-call-only response). `tool_requests` is always a list and contains validated execution requests with exactly `tool_call_id`, `type`, normalized `arguments`, `device_id`, and `requires_confirmation`. Provider model, finish reason, token usage, raw provider objects, registry metadata, capability details, and confirmation records are not exposed.

Orchestration lives in `apps.ai_engine.orchestrator` and uses only the provider-independent `AIProvider` interface and normalized `AIMessage`/`AIRequest`/`AIResponse`/`AIToolDefinition`/`AIToolCall` contracts. Every provider request starts with the static `AUREN_SYSTEM_PROMPT` from `apps.ai_engine.prompts`, followed by the newest `AI_CONTEXT_MAX_MESSAGES` persisted `user`/`assistant` messages for the target conversation in chronological order; stored `system` messages are excluded from history. `AI_CONTEXT_MAX_MESSAGES` defaults to `20` and must be a strictly positive integer; invalid values produce a safe `AI_ENGINE_ERROR` response.

Registered tools are exposed to the provider with only `name`, `description`, and `input_schema`, and `tool_choice='auto'` is sent when tools exist. Returned tool calls are parsed in order and validated through `apps.tools.services.validate_tool_request` for exact tool name, strict arguments/defaults, owned-device authorization, and required capabilities. If any tool call is invalid, the whole command is rejected and no assistant message is persisted. A tool requiring device capabilities without an owned `device_id` returns HTTP `404` (`NOT_FOUND`). Tool errors map to safe envelopes: `TOOL_NOT_FOUND`/`INVALID_ARGUMENTS` → `400`, `PERMISSION_DENIED` → `403`, `CAPABILITY_UNAVAILABLE` → `422`, `AUTHENTICATION_REQUIRED` → `401`, and base `TOOL_ERROR` → `500`; malformed provider tool calls map to `502` (`AI_PROVIDER_ERROR`).

The user message is persisted before the provider is resolved or called. If provider configuration, the provider call, or tool validation fails, the user message (and a newly created conversation when `conversation_id` was omitted) remains persisted, no assistant message is saved, no automatic retry occurs, and a safe error envelope is returned. `AIEngineError` codes map to HTTP statuses as follows: `AI_PROVIDER_NOT_CONFIGURED` → `503`, `INVALID_AI_REQUEST` → `400`, `AI_PROVIDER_ERROR` → `502`, `NETWORK_UNAVAILABLE` → `503`, `OPERATION_TIMEOUT` → `504`, and base `AI_ENGINE_ERROR` → `500`.

Unit 09 adds no device execution, confirmation persistence or approval, `/assistant/confirm/` or other new assistant endpoints, tools HTTP endpoints, streaming, background jobs, models, migrations, or new dependencies. Confirmation records/approval remain Unit 27 work, and native execution integration remains Unit 28 work.

### Backend Security and API Verification

Unit 10 verifies the backend's security and API behavior with automated tests and documentation. It adds no product features, endpoints, models, migrations, serializers, services, settings, or dependencies. Coverage includes authentication and authorization boundaries, user/device/conversation ownership, tool schema validation, AI provider failure handling, API error consistency, sensitive data handling, and the existing global rate limiting behavior.

Run the verification tests from `backend/`:

```bash
python manage.py test
python manage.py test common
python manage.py test apps.accounts apps.devices apps.conversations apps.tools apps.ai_engine apps.assistant
```

Default automated tests use injected or mocked AI providers and make no live network calls. The optional live provider test remains gated by `RUN_AI_PROVIDER_LIVE_TESTS` and local credentials.

#### Error envelope and status mapping

All API errors use the standard JSON envelope `{"success": false, "error": {"code": "...", "message": "..."}}` with a JSON content type and safe messages. Generic DRF and request errors map as follows:

| HTTP status | Error code | When |
|---|---|---|
| `400` | `VALIDATION_ERROR` | Invalid input, malformed JSON, or unsupported request shape |
| `401` | `AUTHENTICATION_REQUIRED` | Missing, malformed, expired, wrong-type, or inactive-user credentials |
| `403` | `PERMISSION_DENIED` | Authenticated user lacks permission for the action or resource |
| `404` | `NOT_FOUND` | Unknown route or foreign/missing owned resource |
| `405` | `METHOD_NOT_ALLOWED` | Unsupported HTTP method for an existing route |
| `415` | `UNSUPPORTED_MEDIA_TYPE` | Unsupported request content type |
| `429` | `RATE_LIMIT_EXCEEDED` | Existing global throttle limit exceeded |
| `500` | `API_ERROR` | Unhandled server error (generic safe fallback) |

App-specific errors use stable codes and statuses: `409` `DEVICE_IDENTIFIER_CONFLICT`; `422` `CAPABILITY_UNAVAILABLE`; `500` `AI_ENGINE_ERROR` and `TOOL_ERROR`; `502` `AI_PROVIDER_ERROR`; `503` `AI_PROVIDER_NOT_CONFIGURED` and `NETWORK_UNAVAILABLE`; and `504` `OPERATION_TIMEOUT`. Unhandled server errors return the generic `API_ERROR` JSON envelope through `common.views.server_error` (wired as `handler500`) when `DEBUG=False`, without stack traces or exception details.

#### Global rate limiting

The existing global DRF throttling configuration is unchanged: `AnonRateThrottle` at `100/min` and `UserRateThrottle` at `1000/min`. Exceeding either limit returns HTTP `429` with the standard `RATE_LIMIT_EXCEEDED` envelope. Unit 10 adds no new throttle classes, scoped rates, or throttle settings.

#### Sensitive data handling

Passwords are stored hashed and are never returned in API responses. Access and refresh tokens appear only in the `data.tokens` object of register, login, and refresh responses; logout returns `data: null`. Resource responses expose only their documented serializer fields and never include owner, credential, or token fields. API keys, raw provider bodies, stack traces, internal exception details, and field-level validation details are not exposed in error responses. `backend/.env` remains local and git-ignored, and `backend/.env.example` contains only blank or placeholder values for secrets.

Unit 10 non-goals include new endpoints, models, migrations, dependencies, throttle policy changes, production deployment hardening (including the production email backend; `manage.py check --deploy` `mail.E001` belongs to Unit 37), and mobile or native Android changes.

## Mobile Application

The React Native Expo application lives in `mobile/` and uses JavaScript (`.js`) source files with Expo Router. Interface styling uses React Native's built-in `StyleSheet` API (`StyleSheet.create`) with shared monochromatic dark-mode design tokens in `mobile/src/constants/theme.js`; NativeWind and Tailwind CSS are not used. Backend communication goes through the centralized axios client in `mobile/src/services/apiClient.js`.

Install dependencies and start the app from the `mobile/` directory:

```bash
cd mobile
npm install
npx expo start
```

Verify the JavaScript Android bundle with:

```bash
npx expo-doctor
npx expo export --platform android
```

The mobile structure keeps routes in `mobile/src/app/` and non-route code in `mobile/src/components/`, `mobile/src/hooks/`, `mobile/src/services/`, `mobile/src/constants/`, and `mobile/src/types/`. Static assets live in `mobile/assets/`, and the local Kotlin/Expo native module lives in `mobile/modules/auren-native/`.

Unit 11 establishes the JavaScript application foundation and shared design tokens. Unit 12 adds the service-only backend API client described below. Unit 13 adds mobile registration, login, secure session storage, session restoration, refresh-on-401 handling, protected route redirects, and logout. Unit 14 adds the authenticated dashboard, four-tab navigation shell, assistant status display/preview, and backend connection status card. Unit 15 adds authenticated mobile device management: the nested Devices stack, current-device registration, device details, metadata editing, and read-only capabilities. Unit 16 adds the authenticated mobile conversation interface: the nested Conversations stack, conversation list, optional-title creation, ordered message history with role-labeled bubbles, and a message composer. Unit 17 adds the native Android module foundation (`AurenNative`) and Dashboard native-module status card; Android permissions, foreground services, voice/audio/wake-word functionality, device capabilities, action execution, root handling, and safety confirmation remain unimplemented. Custom native functionality requires an Android development build rather than Expo Go.

### Mobile API Client

Unit 12 implements `mobile/src/services/apiClient.js` using `axios` as the single HTTP dependency. The client reads `EXPO_PUBLIC_API_URL` at request time. The value is the backend origin only, for example `http://192.168.1.20:8000`; the client appends `/api/v1/` and the request path. On a physical Android device, use a backend address reachable from the device (such as the development machine's LAN address). Set local values in `mobile/.env`, which is ignored by git; `mobile/.env.example` contains only the blank `EXPO_PUBLIC_API_URL=` placeholder, and real secrets must never be committed.

`apiRequest(path, options)` sends the request and returns the backend success envelope's `data` payload unchanged. Failures reject with a typed `ApiError` carrying a stable `code`, a safe `message`, and an HTTP `status` (or `null` for configuration, validation, timeout, and network failures).

```js
import { ApiError, apiRequest } from "../services/apiClient";

const loginData = await apiRequest("/auth/login/", {
    method: "POST",
    body: { username: "example-user", password: "example-password" },
});

const conversations = await apiRequest("/conversations/", {
    token: loginData.tokens.access,
});
```

Supported request options are `method` (`GET`, `POST`, `PATCH`, `PUT`, or `DELETE`; default `GET`), `body` (JSON-serialized when provided), `token` (optional per-request Bearer token), `headers` (additional headers), and `timeoutMs` (default `45000` ms). The client validates paths and base URLs, preserves backend error codes and messages from standard error envelopes, normalizes timeout, network, and non-envelope HTTP failures, and does not expose tokens, request bodies, headers, raw response bodies, or raw axios errors. Unit 12 itself added no authentication screens, token storage or global auth state, token refresh/logout flows, UI changes, domain service wrappers, retries, caching, offline queueing, or native Android code.

### Mobile Authentication

Unit 13 implements the authentication flow on top of the Unit 03 auth endpoints and Unit 12 API client:

- **Routes and redirects:** `(auth)/login.js` and `(auth)/register.js` provide the authentication screens, while `(app)` is the protected route group with a `Tabs` layout containing only the minimal `index.js` signed-in placeholder in Unit 13. Root `src/app/_layout.js` handles redirects with `useSegments`/`useRouter` after session restoration and navigation readiness; `Stack.Protected` is not used. Unauthenticated users are redirected to `/(auth)/login`, authenticated users are redirected away from `(auth)` to `/(app)`, and session loss redirects to login without protected-screen flashing.
- **Secure storage:** `expo-secure-store` is the only new dependency, installed with `npx @expo/agent-cli install expo-secure-store` and configured with default options (no biometric/`requireAuthentication` prompt). A single versioned JSON session payload (`auren.auth.session.v1`) stores the sanitized user profile and access/refresh tokens in SecureStore; AsyncStorage, `localStorage`, source files, and logs are never used for tokens or passwords. Tokens stay private to `authService`/`authStorage` and are never exposed through React context, screen props, errors, or documentation.
- **Backend auth endpoints:** mobile uses `POST /auth/register/`, `POST /auth/login/`, `POST /auth/refresh/`, and `POST /auth/logout/` under `/api/v1/`. No `/auth/me/` endpoint exists, and password reset, email verification, social/OAuth login, and biometric login are not implemented.
- **Session behavior:** `restoreSession()` loads the cached SecureStore session on launch without a network request; corrupt or malformed payloads are deleted safely. `authenticatedRequest(path, options)` attaches the current access token and, on HTTP `401`, performs one single-flight `POST /auth/refresh/`, persists the rotated access/refresh pair before use, and retries the original request once. Refresh auth rejection (`400`/`401`/`403` or malformed/storage failure) clears the secure and in-memory session; network, timeout, rate-limit, and server failures preserve the session. A rejected retry clears the session and never loops.
- **Logout:** `logout()` attempts `POST /auth/logout/` with the current access token and refresh token, then always clears SecureStore and in-memory auth state and returns to login even if the server request fails due to network, timeout, or rejected tokens. Logout is not retried.
- **Forms:** Login collects username and password; registration collects username, optional email, password, and confirm password. Password fields include an accessible eye button to show or hide the entered password using the existing `expo-symbols` dependency. Client-side validation checks required fields and password confirmation matching; backend validation errors are displayed safely. Submissions show disabled/busy states and accessible live-region error messages. No extra fields, password-strength rules, remember-me, or reset/social/biometric flows are included.
- **Unit 13 non-goals:** Unit 14 dashboard and full tab navigation beyond the `index` placeholder, assistant status/orb UI, settings, device management screens, conversation UI, native Android functionality, password reset/change, email verification, account deletion, profile editing, social/OAuth login, and biometric token unlock.

No real passwords, tokens, or local environment values belong in documentation. `mobile/.env.example` remains the blank `EXPO_PUBLIC_API_URL=` placeholder.

### Mobile Dashboard and Navigation

Unit 14 replaces the Unit 13 signed-in placeholder with AUREN's authenticated dashboard and main navigation:

- **Tabs:** The protected `(app)` group renders four bottom tabs in order: `Dashboard`, `Conversations`, `Devices`, and `Settings`, wrapped in `AssistantStatusProvider`. Conversations is replaced by the Unit 16 nested conversation stack described below; Devices is replaced by the Unit 15 nested device stack described below. Settings shows signed-in account information (username and optional email) and the logout action moved from the old dashboard placeholder; logout reuses Unit 13's `useAuth().logout` clearing behavior and returns to login even when the backend is unreachable.
- **Dashboard:** `Dashboard` uses the shared layout/header/card components and contains an assistant status card followed by a connection status card and, from Unit 17, a native module status card. The assistant status supports `idle`, `listening`, `processing`, and `speaking` with distinct monochrome icons, labels, and copy, defaults to `idle`, and is shared through the in-memory `useAssistantStatus` provider/hook. A clearly labeled temporary preview control switches states until later voice/native units supply real runtime state. No account details or logout appear on the Dashboard.
- **Connection status:** `useConnectionStatus` probes the existing unversioned `GET /health/` endpoint on Dashboard focus and on manual Retry, with a 5-second timeout via the minimal `apiHealthRequest` helper in `apiClient.js` and strict payload validation in `connectionService.js`. It displays `checking`, `connected`, or `offline` using monochrome icons/labels/copy and shows Retry only when offline. The probe sends no Authorization header, does not refresh or alter auth state, does not poll in the background, and requires no backend changes.
- **Scope:** Unit 14 adds no new dependencies or tooling and no voice/microphone controls, device or conversation features, settings preferences, native Android code, or backend/database changes.

### Mobile Device Management

Unit 15 replaces the Devices placeholder with a nested Expo Router `Stack` inside the existing four-tab shell (the `(app)/_layout.js` tabs remain unchanged):

- **Routes:** `mobile/src/app/(app)/devices/_layout.js` provides a header-hidden nested `Stack` with the theme background and `anchor: "index"`. The routes are `index.js` (registered-device list), `register.js` (current-device registration form), and `[id].js` (device details with inline metadata editing). Back navigation returns to the list, with a `router.replace("/(app)/devices")` fallback for deep links.
- **Registration identity and prefill:** `mobile/src/services/deviceIdentityService.js` generates and persistently reuses an application-level `device_identifier` under the separate SecureStore key `auren.device.identifier.v1`. It prefills editable metadata from installed `expo-device` and `expo-constants` values (`deviceName`/`modelName`, manufacturer, model, OS version, and app config version) with trimming, length caps, and a `My AUREN device` fallback. The form shows the generated identifier read-only, lets the user review/edit metadata, and submits only `device_identifier` plus the five metadata fields (no status or capabilities). A `409` / `DEVICE_IDENTIFIER_CONFLICT` response shows a safe conflict message without regenerating the identifier; the identifier is not cleared on logout.
- **Device list and details:** `useDevices` loads the authenticated user's devices on focus and supports Retry after errors. Details display identifier, name, manufacturer, model, Android version, app version, status, last seen, created, and updated timestamps, with `Not provided` / `Not available` fallbacks. Status and identifier are read-only. `Edit device` edits only `name`, `manufacturer`, `model`, `android_version`, and `app_version` via `PATCH /api/v1/devices/{id}/`; `Cancel` discards edits, errors preserve values, and no status, identifier, timestamp, or capability fields are sent.
- **Capabilities and refresh:** Capabilities are displayed read-only with supported/unsupported icon and text labels, execution mode, and formatted details (or empty-state copy). No capability add/edit/delete/replace controls or `POST /api/v1/devices/{id}/capabilities/` calls exist in this unit. Manual Refresh re-fetches both device details and capabilities; if refresh fails while data is visible, the existing data stays on screen with a safe refresh error notice.
- **API integration:** `mobile/src/services/deviceService.js` wraps only the existing Unit 04 endpoints (`GET /devices/`, `POST /devices/register/`, `GET/PATCH /devices/{id}/`, and `GET /devices/{id}/capabilities/`) through `authService.authenticatedRequest`, with strict request validation and response sanitization. Screens and components use hooks/services boundaries only and never import `axios`, `apiClient`, `authService`, or secure storage directly. Unit 15 adds no backend, database, or native Android changes and no new dependencies, tooling, TypeScript, or theme changes.

### Mobile Conversation Interface

Unit 16 replaces the Conversations placeholder with a nested Expo Router `Stack` inside the existing four-tab shell (the `(app)/_layout.js` tabs and root auth redirects remain unchanged):

- **Routes:** `mobile/src/app/(app)/conversations/_layout.js` provides a header-hidden nested `Stack` with the theme background and `anchor: "index"`. The routes are `index.js` (conversation list), `new.js` (optional-title creation form), and `[id].js` (conversation history and message composer). Back navigation returns to the list, with a `router.replace("/(app)/conversations")` fallback for deep links.
- **Conversation list and creation:** The list loads the authenticated user's conversations in server order on focus and after returning from creation or a conversation, and provides loading, empty, error/Retry, and loaded states with a full-width `New conversation` action. The creation form accepts an optional title (trimmed, maximum 200 characters, blank allowed) and submits only `{ title }` to `POST /api/v1/conversations/`; blank titles display as `Untitled conversation`. Creation errors preserve the title with a safe accessible message, and success uses `router.replace` to the created conversation so the form is not left in back history. No title editing or deletion controls exist.
- **History and message sending:** The conversation screen validates the route id strictly, shows the conversation title with an `Untitled conversation` fallback, and displays messages oldest first in monochrome role-labeled bubbles (`You`, `AUREN`, `System`, with an `Unknown` fallback for unexpected roles) and safe timestamp fallbacks. The message composer validates that content is nonblank after trimming but sends the supplied text unchanged as `{ content }` to `POST /api/v1/conversations/{id}/messages/`, appending only the returned sanitized `user` message. It never calls `POST /api/v1/assistant/command/`, never generates an AI reply, and never fabricates assistant/system messages or optimistic bubbles. Failed sends preserve the draft and show a safe accessible error.
- **Refresh and states:** The conversation screen shows loading, `not_found`, and error/Retry states, an empty-history state, and a manual Refresh action that re-fetches both the conversation and its messages. A non-404 refresh failure keeps existing content visible with a safe live-region notice, while a `404` moves to the not-found state. Loading/error/refresh notices use accessible live regions and role labels, buttons, and alignment/shape keep meaning independent of color.
- **API integration:** `mobile/src/services/conversationService.js` wraps only the existing Unit 05 endpoints (`GET/POST /conversations/`, `GET /conversations/{id}/`, and `GET/POST /conversations/{id}/messages/`) through `authService.authenticatedRequest`, with strict request validation and response sanitization. It exposes no deletion, title-update, message-mutation, or assistant-command function. `useConversations`, `useConversationCreation`, and `useConversationDetails` own loading/refresh/send state and guards; screens and components never import `axios`, `apiClient`, `authService`, or secure storage directly. Unit 16 adds no backend, database, or native Android changes and no new dependencies, tooling, TypeScript, or theme changes.

### Mobile Native Android Module

Unit 17 adds the local custom Kotlin native module foundation at `mobile/modules/auren-native/` using the Expo Modules API Module DSL for SDK 58 (API 2.0 is not used):

- **Native contract:** The Android-only local module registers `com.auren.native.bridge.AurenModule` from `expo-module.config.json` and exposes `Name("AurenNative")` with exactly three foundation methods: synchronous `isAvailable()` (returns whether the native module is loaded with an attached React context), `getModuleInfo()` (returns `{ name: "AurenNative", modulePackage: "com.auren.native", version: "1.0.0", platform: "android", available }`), and `ping(message)` (echoes the supplied string unchanged in `{ message, respondedBy: "AurenNative" }`). No permission, notification, foreground-service, audio/speech, wake-word, capability, execution, root, or safety methods exist in this unit. The module's Gradle `namespace` is `com.auren.nativebridge` because Android Gradle Plugin rejects the Java keyword `native` in a namespace; the Kotlin package remains `com.auren.native.bridge` and the module package contract remains `com.auren.native`.
- **Safe JavaScript boundary:** `modules/auren-native/index.js` lazily and memoized-loads `requireNativeModule("AurenNative")`, returning `null` instead of throwing or logging when the module is absent (Expo Go, web, or non-development builds). `src/services/deviceBridge.js` exports frozen `AurenNative` (`isAvailable`, `getModuleInfo`, `ping`) and `NativeBridgeError` with safe codes `NATIVE_MODULE_UNAVAILABLE`, `INVALID_ARGUMENTS`, `INVALID_RESPONSE`, and `NATIVE_CALL_FAILED`. It validates local arguments, normalizes native failures without exposing raw errors, and sanitizes exact response shapes; screens/components never import the raw module or bridge directly.
- **Dashboard card:** `useNativeModuleStatus()` starts in `checking` on mount, checks `isAvailable()`, skips `getModuleInfo()` when unavailable, maps failures to a safe `error` state, guards concurrent checks/duplicate pings/unmount late results, and invokes `AurenNative.ping("Hello from React Native")` for the test button. `NativeModuleStatusCard` renders below the Connection card with monochrome `checking`, `available`, `unavailable` (Android development-build guidance, no ping action), and `error` (safe Retry) states, displays module name/package/version/platform, shows the sanitized ping response, and shows a safe accessible ping error alert.
- **Development build configuration:** `mobile/app.json` sets `expo.android.package` to `"com.auren.app"` and `expo-dev-client` is installed through `npx @expo/agent-cli install expo-dev-client`. Generated `mobile/android/` stays gitignored/untracked and is created only by `npx expo prebuild --platform android`; module Gradle build output is ignored under `mobile/.gitignore`. Expo Go does not include the custom native module, so the app reports it as unavailable there while remaining functional.
- **Verification:** Temporary Node checks (not committed) passed 301 behavior assertions for the lazy loader, `AurenNative`/`NativeBridgeError` validation/error/sanitization contracts, and `useNativeModuleStatus` state/guard behavior, plus 214 static checks for module/config/Kotlin/bridge/hook/card/Dashboard/hygiene rules. `npx expo-doctor` passes 20/20, `npx expo export --platform android` succeeds, `npx expo prebuild --platform android` succeeds, `npx expo-modules-autolinking search --platform android` discovers `auren-native`/`com.auren.native.bridge.AurenModule`, and the local debug Gradle build (`.\gradlew.bat assembleDebug`) succeeds (`BUILD SUCCESSFUL`), compiling and packaging `:auren-native` with the app into the git-ignored `mobile/android/app/build/outputs/apk/debug/app-debug.apk`. On this Windows machine the Gradle build required temporary CLI-only CMake path-shortening arguments (`-DCMAKE_OBJECT_PATH_MAX=240` for Reanimated and `255` for the app via a temporary Gradle init script) because third-party generated object paths exceeded the 260-character path limit; no project source or generated `mobile/android/` files were manually edited for this workaround. Physical-device runtime verification (Dashboard available state, ping response on device, Expo Go unavailable display) was not executed by the agent because no physical Android device was attached to the agent environment; Android Studio and emulators were not launched. The user later installed the local debug APK on a physical Android device and confirmed the Dashboard shows `Native module available` and `Test native module` returns `Hello from React Native`; exhaustive manual coverage of remaining flows remains manual.

## Platform

AUREN initially targets Android devices.

Background microphone access, foreground services, and device-control capabilities are subject to Android version requirements, device permissions, manufacturer restrictions, and available system APIs.

Some operations may require additional permissions or root access. Not every device operation can be performed through standard Android APIs.

## Project Status

AUREN is currently in the planning and architecture stage.

Development will follow an incremental, specification-driven approach. Features will be implemented in independently verifiable units, with each unit tested before moving to the next.

The initial development priorities are:

1. Establish the Django backend and PostgreSQL database.
2. Implement authentication and application data management.
3. Develop AI orchestration and structured tool calling.
4. Build the React Native application.
5. Integrate native Android voice and background functionality.
6. Implement and verify supported device operations.
7. Integrate the complete hands-free assistant experience.

Features described in this README represent the intended product scope and should not be considered implemented until verified.

## Project Philosophy

AUREN is built around a simple principle:

**Technology should adapt to the way people communicate, not force people to adapt to technology.**

An intelligent assistant should understand intent, act responsibly, respect user control, and communicate clearly.

**AUREN — An intelligent presence.**