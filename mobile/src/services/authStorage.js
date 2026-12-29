import * as SecureStore from "expo-secure-store";
import { ApiError } from "./apiClient";

export const AUTH_SESSION_STORAGE_KEY = "auren.auth.session.v1";

const SESSION_VERSION = 1;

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

function sanitizeStoredSession(value) {
    if (!isPlainObject(value) || value.version !== SESSION_VERSION) {
        return null;
    }

    const user = sanitizeUser(value.user);
    const tokens = sanitizeTokens(value.tokens);

    if (!user || !tokens) {
        return null;
    }

    return {
        version: SESSION_VERSION,
        user,
        tokens,
    };
}

async function deleteCorruptStoredSession() {
    try {
        await SecureStore.deleteItemAsync(AUTH_SESSION_STORAGE_KEY);
    } catch {
        // Corruption cleanup is best effort; the corrupt payload is never returned or logged.
    }
}

/**
 * @returns {Promise<{ version: 1, user: { id: number, username: string, email: string }, tokens: { access: string, refresh: string } } | null>}
 */
export async function loadStoredSession() {
    let rawSession;

    try {
        rawSession = await SecureStore.getItemAsync(AUTH_SESSION_STORAGE_KEY);
    } catch {
        throw new ApiError("AUTH_STORAGE_FAILED", "Stored session could not be read.");
    }

    if (rawSession === null) {
        return null;
    }

    let parsedSession;

    try {
        parsedSession = JSON.parse(rawSession);
    } catch {
        await deleteCorruptStoredSession();
        return null;
    }

    const session = sanitizeStoredSession(parsedSession);

    if (!session) {
        await deleteCorruptStoredSession();
        return null;
    }

    return session;
}

/**
 * @param {{ version: 1, user: { id: number, username: string, email: string }, tokens: { access: string, refresh: string } }} session
 * @returns {Promise<void>}
 */
export async function saveStoredSession(session) {
    const sanitizedSession = sanitizeStoredSession(session);

    if (!sanitizedSession) {
        throw new ApiError("INVALID_REQUEST", "The session data is invalid.");
    }

    try {
        await SecureStore.setItemAsync(AUTH_SESSION_STORAGE_KEY, JSON.stringify(sanitizedSession));
    } catch {
        throw new ApiError("AUTH_STORAGE_FAILED", "The session could not be stored securely.");
    }
}

/**
 * @returns {Promise<void>}
 */
export async function clearStoredSession() {
    try {
        await SecureStore.deleteItemAsync(AUTH_SESSION_STORAGE_KEY);
    } catch {
        throw new ApiError("AUTH_STORAGE_FAILED", "The stored session could not be cleared.");
    }
}
