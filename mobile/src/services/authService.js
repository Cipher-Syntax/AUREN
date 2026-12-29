import { ApiError, apiRequest } from "./apiClient";
import { clearStoredSession, loadStoredSession, saveStoredSession } from "./authStorage";

/**
 * @typedef {Object} AuthUser
 * @property {number} id
 * @property {string} username
 * @property {string} email
 */

/**
 * @typedef {Object} AuthTokens
 * @property {string} access
 * @property {string} refresh
 */

/**
 * @typedef {Object} AuthSession
 * @property {AuthUser} user
 * @property {AuthTokens} tokens
 */

/**
 * @typedef {Object} LoginCredentials
 * @property {string} username
 * @property {string} password
 */

/**
 * @typedef {Object} RegistrationDetails
 * @property {string} username
 * @property {string} [email]
 * @property {string} password
 */

/**
 * @typedef {Object} AuthRequestOptions
 * @property {"GET" | "POST" | "PATCH" | "PUT" | "DELETE"} [method]
 * @property {*} [body]
 * @property {Record<string, string>} [headers]
 * @property {number} [timeoutMs]
 */

const SESSION_VERSION = 1;
const AUTH_REJECTION_CODES = new Set([
    "AUTHENTICATION_REQUIRED",
    "AUTHENTICATION_FAILED",
    "INVALID_TOKEN",
    "TOKEN_INVALID",
    "TOKEN_NOT_VALID",
    "REFRESH_TOKEN_INVALID",
    "UNAUTHORIZED",
]);

let currentSession = null;
let refreshPromise = null;
const authChangeListeners = new Set();

function isPlainObject(value) {
    if (value === null || typeof value !== "object" || Array.isArray(value)) {
        return false;
    }

    const prototype = Object.getPrototypeOf(value);

    return prototype === Object.prototype || prototype === null;
}

function isNonEmptyString(value) {
    return typeof value === "string" && value.trim().length > 0;
}

function invalidRequest(message) {
    return new ApiError("INVALID_REQUEST", message);
}

function authenticationRequiredError() {
    return new ApiError("AUTHENTICATION_REQUIRED", "Authentication is required.");
}

function invalidResponseError() {
    return new ApiError("INVALID_RESPONSE", "The server returned an invalid response.");
}

function normalizeStorageError(error, fallbackMessage) {
    if (error instanceof ApiError) {
        return error;
    }

    return new ApiError("AUTH_STORAGE_FAILED", fallbackMessage);
}

function sanitizeUser(user) {
    if (!isPlainObject(user) || !Number.isInteger(user.id) || !isNonEmptyString(user.username) || typeof user.email !== "string") {
        return null;
    }

    return {
        id: user.id,
        username: user.username,
        email: user.email,
    };
}

function sanitizeTokens(tokens) {
    if (!isPlainObject(tokens) || !isNonEmptyString(tokens.access) || !isNonEmptyString(tokens.refresh)) {
        return null;
    }

    return {
        access: tokens.access,
        refresh: tokens.refresh,
    };
}

function toAuthUser(user) {
    return {
        id: user.id,
        username: user.username,
        email: user.email,
    };
}

function parseSessionPayload(data) {
    if (!isPlainObject(data)) {
        return null;
    }

    const user = sanitizeUser(data.user);
    const tokens = sanitizeTokens(data.tokens);

    if (!user || !tokens) {
        return null;
    }

    return {
        user,
        tokens,
    };
}

function parseRefreshTokens(data) {
    if (!isPlainObject(data)) {
        return null;
    }

    return sanitizeTokens(data.tokens);
}

function isAuthenticationRejection(error) {
    if (!(error instanceof ApiError)) {
        return false;
    }

    if (error.status === 400 || error.status === 401 || error.status === 403) {
        return true;
    }

    return AUTH_REJECTION_CODES.has(error.code);
}

function notifyAuthChanges() {
    const user = currentSession ? toAuthUser(currentSession.user) : null;

    for (const listener of Array.from(authChangeListeners)) {
        try {
            listener({ user: user ? { ...user } : null });
        } catch {
            // Listener failures are isolated so they cannot interrupt auth state updates.
        }
    }
}

async function clearSessionBestEffort() {
    currentSession = null;

    try {
        await clearStoredSession();
    } catch {
        // Local memory is cleared even if secure storage cleanup fails.
    }

    notifyAuthChanges();
}

function validateLoginCredentials(credentials) {
    if (!isPlainObject(credentials)) {
        throw invalidRequest("Username and password are required.");
    }

    const { username, password } = credentials;

    if (typeof username !== "string" || username.trim().length === 0) {
        throw invalidRequest("Username is required.");
    }

    if (typeof password !== "string" || password.length === 0) {
        throw invalidRequest("Password is required.");
    }

    return {
        username: username.trim(),
        password,
    };
}

function validateRegistrationDetails(details) {
    if (!isPlainObject(details)) {
        throw invalidRequest("Username and password are required.");
    }

    const { username, email, password } = details;

    if (typeof username !== "string" || username.trim().length === 0) {
        throw invalidRequest("Username is required.");
    }

    if (typeof password !== "string" || password.length === 0) {
        throw invalidRequest("Password is required.");
    }

    if (email !== undefined && typeof email !== "string") {
        throw invalidRequest("Email must be a string.");
    }

    return {
        username: username.trim(),
        password,
        email: email === undefined ? "" : email.trim(),
    };
}

async function establishSession(responseData) {
    const parsedSession = parseSessionPayload(responseData);

    if (!parsedSession) {
        throw invalidResponseError();
    }

    try {
        await saveStoredSession({
            version: SESSION_VERSION,
            user: parsedSession.user,
            tokens: parsedSession.tokens,
        });
    } catch (error) {
        await clearSessionBestEffort();
        throw normalizeStorageError(error, "The session could not be stored securely.");
    }

    currentSession = {
        user: toAuthUser(parsedSession.user),
        tokens: {
            access: parsedSession.tokens.access,
            refresh: parsedSession.tokens.refresh,
        },
    };

    notifyAuthChanges();

    return toAuthUser(currentSession.user);
}

async function performTokenRefresh(expectedSession) {
    let responseData;

    try {
        responseData = await apiRequest("/auth/refresh/", {
            method: "POST",
            body: {
                refresh: expectedSession.tokens.refresh,
            },
        });
    } catch (error) {
        if (currentSession === expectedSession && isAuthenticationRejection(error)) {
            await clearSessionBestEffort();
        }

        throw error;
    }

    const rotatedTokens = parseRefreshTokens(responseData);

    if (!rotatedTokens) {
        if (currentSession === expectedSession) {
            await clearSessionBestEffort();
        }

        throw invalidResponseError();
    }

    if (currentSession !== expectedSession) {
        throw authenticationRequiredError();
    }

    try {
        await saveStoredSession({
            version: SESSION_VERSION,
            user: expectedSession.user,
            tokens: rotatedTokens,
        });
    } catch (error) {
        if (currentSession === expectedSession) {
            await clearSessionBestEffort();
        }

        throw normalizeStorageError(error, "The session could not be stored securely.");
    }

    if (currentSession !== expectedSession) {
        try {
            if (currentSession) {
                await saveStoredSession({
                    version: SESSION_VERSION,
                    user: currentSession.user,
                    tokens: currentSession.tokens,
                });
            } else {
                await clearStoredSession();
            }
        } catch {
            // Recovery from a concurrent session change is best effort.
        }

        throw authenticationRequiredError();
    }

    currentSession = {
        user: toAuthUser(expectedSession.user),
        tokens: {
            access: rotatedTokens.access,
            refresh: rotatedTokens.refresh,
        },
    };

    notifyAuthChanges();

    return rotatedTokens;
}

async function resolveRefreshedAccessToken(failedAccessToken) {
    const activeSession = currentSession;

    if (!activeSession) {
        throw authenticationRequiredError();
    }

    if (activeSession.tokens.access !== failedAccessToken) {
        return {
            accessToken: activeSession.tokens.access,
            session: activeSession,
        };
    }

    if (refreshPromise === null) {
        const sessionToRefresh = activeSession;

        refreshPromise = performTokenRefresh(sessionToRefresh)
            .then((tokens) => tokens.access)
            .finally(() => {
                refreshPromise = null;
            });
    }

    const accessToken = await refreshPromise;

    if (!currentSession) {
        throw authenticationRequiredError();
    }

    return {
        accessToken,
        session: currentSession,
    };
}

/**
 * @param {(authState: { user: AuthUser | null }) => void} listener
 * @returns {() => void}
 */
export function subscribeToAuthChanges(listener) {
    if (typeof listener !== "function") {
        throw invalidRequest("Auth change listener must be a function.");
    }

    authChangeListeners.add(listener);

    return () => {
        authChangeListeners.delete(listener);
    };
}

/**
 * @returns {Promise<AuthUser | null>}
 */
export async function restoreSession() {
    let storedSession;

    try {
        storedSession = await loadStoredSession();
    } catch (error) {
        const hadSession = currentSession !== null;

        currentSession = null;

        if (hadSession) {
            notifyAuthChanges();
        }

        if (error instanceof ApiError) {
            throw error;
        }

        throw new ApiError("AUTH_STORAGE_FAILED", "Stored session could not be read.");
    }

    if (!storedSession) {
        const hadSession = currentSession !== null;

        currentSession = null;

        if (hadSession) {
            notifyAuthChanges();
        }

        return null;
    }

    currentSession = {
        user: toAuthUser(storedSession.user),
        tokens: {
            access: storedSession.tokens.access,
            refresh: storedSession.tokens.refresh,
        },
    };

    notifyAuthChanges();

    return toAuthUser(currentSession.user);
}

/**
 * @param {LoginCredentials} credentials
 * @returns {Promise<AuthUser>}
 */
export async function login(credentials) {
    const { username, password } = validateLoginCredentials(credentials);
    const responseData = await apiRequest("/auth/login/", {
        method: "POST",
        body: {
            username,
            password,
        },
    });

    return establishSession(responseData);
}

/**
 * @param {RegistrationDetails} details
 * @returns {Promise<AuthUser>}
 */
export async function registerAccount(details) {
    const { username, email, password } = validateRegistrationDetails(details);
    const body = {
        username,
        password,
    };

    if (email.length > 0) {
        body.email = email;
    }

    const responseData = await apiRequest("/auth/register/", {
        method: "POST",
        body,
    });

    return establishSession(responseData);
}

/**
 * @returns {Promise<void>}
 */
export async function logout() {
    const session = currentSession;

    if (session) {
        try {
            await apiRequest("/auth/logout/", {
                method: "POST",
                token: session.tokens.access,
                body: {
                    refresh: session.tokens.refresh,
                },
            });
        } catch {
            // Backend, network, timeout, and rejected-token failures must not block local sign-out.
        }
    }

    currentSession = null;

    let clearError = null;

    try {
        await clearStoredSession();
    } catch (error) {
        clearError = normalizeStorageError(error, "The stored session could not be cleared.");
    }

    notifyAuthChanges();

    if (clearError) {
        throw clearError;
    }
}

/**
 * @param {string} path
 * @param {AuthRequestOptions} [options]
 * @returns {Promise<*>}
 */
export async function authenticatedRequest(path, options = {}) {
    if (!isPlainObject(options)) {
        throw invalidRequest("Request options must be a plain object.");
    }

    if (options.token !== undefined) {
        throw invalidRequest("Authenticated requests manage their own token.");
    }

    const initialSession = currentSession;

    if (!initialSession) {
        throw authenticationRequiredError();
    }

    try {
        return await apiRequest(path, {
            ...options,
            token: initialSession.tokens.access,
        });
    } catch (error) {
        if (!(error instanceof ApiError) || error.status !== 401) {
            throw error;
        }
    }

    const refreshed = await resolveRefreshedAccessToken(initialSession.tokens.access);

    try {
        return await apiRequest(path, {
            ...options,
            token: refreshed.accessToken,
        });
    } catch (retryError) {
        if (currentSession === refreshed.session) {
            await clearSessionBestEffort();
        }

        throw retryError;
    }
}
