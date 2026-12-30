import axios from "axios";

/**
 * @typedef {Object} ApiRequestOptions
 * @property {"GET" | "POST" | "PATCH" | "PUT" | "DELETE"} [method]
 * @property {*} [body]
 * @property {string | null} [token]
 * @property {Record<string, string>} [headers]
 * @property {number} [timeoutMs]
 */

/**
 * @typedef {Object} ApiHealthRequestOptions
 * @property {number} [timeoutMs]
 */

/**
 * @typedef {Object} ApiSuccessEnvelope
 * @property {true} success
 * @property {*} data
 * @property {string} message
 */

/**
 * @typedef {Object} ApiErrorEnvelope
 * @property {false} success
 * @property {{ code: string, message: string }} error
 */

export const API_DEFAULT_TIMEOUT_MS = 45000;
export const API_HEALTH_TIMEOUT_MS = 5000;

const API_VERSION_PATH = "/api/v1";
const ALLOWED_METHODS = new Set(["GET", "POST", "PATCH", "PUT", "DELETE"]);
const MANAGED_HEADER_NAMES = new Set(["accept", "content-type", "authorization"]);

const httpClient = axios.create({
    headers: {
        Accept: "application/json",
    },
});

/**
 * Typed error returned for all API client failures.
 */
export class ApiError extends Error {
    /**
     * @param {string} code
     * @param {string} message
     * @param {number | null} [status]
     */
    constructor(code, message, status = null) {
        super(message);
        this.name = "ApiError";
        this.code = code;
        this.status = status;
    }
}

function isPlainObject(value) {
    if (value === null || typeof value !== "object" || Array.isArray(value)) {
        return false;
    }

    const prototype = Object.getPrototypeOf(value);

    return prototype === Object.prototype || prototype === null;
}

function invalidRequest(message) {
    return new ApiError("INVALID_REQUEST", message);
}

function resolveApiOrigin() {
    const rawApiUrl = process.env.EXPO_PUBLIC_API_URL;

    if (typeof rawApiUrl !== "string" || rawApiUrl.trim().length === 0) {
        throw new ApiError("API_NOT_CONFIGURED", "The API base URL is not configured.");
    }

    let parsedUrl;

    try {
        parsedUrl = new URL(rawApiUrl.trim());
    } catch {
        throw new ApiError("INVALID_API_URL", "The API base URL is not valid.");
    }

    const hasUnsupportedProtocol = parsedUrl.protocol !== "http:" && parsedUrl.protocol !== "https:";
    const hasCredentials = parsedUrl.username.length > 0 || parsedUrl.password.length > 0;
    const hasQueryOrHash = parsedUrl.search.length > 0 || parsedUrl.hash.length > 0;
    const hasNonRootPath = parsedUrl.pathname !== "/";

    if (hasUnsupportedProtocol || hasCredentials || hasQueryOrHash || hasNonRootPath) {
        throw new ApiError("INVALID_API_URL", "The API base URL is not valid.");
    }

    return parsedUrl.origin;
}

function validatePath(path) {
    if (typeof path !== "string" || path.length === 0) {
        throw invalidRequest("The request path must be a non-empty string.");
    }

    if (!path.startsWith("/") || path.startsWith("//")) {
        throw invalidRequest("The request path must be a relative path beginning with a single slash.");
    }

    if (path.includes("\\") || /[\r\n]/.test(path)) {
        throw invalidRequest("The request path contains invalid characters.");
    }

    const pathOnly = path.split(/[?#]/)[0];
    const segments = pathOnly.split("/");

    if (segments.some((segment) => segment === "." || segment === "..")) {
        throw invalidRequest("The request path must not contain relative path segments.");
    }
}

function validateMethod(method) {
    if (method === undefined) {
        return "GET";
    }

    if (typeof method !== "string") {
        throw invalidRequest("The request method must be a valid HTTP method.");
    }

    const normalizedMethod = method.trim().toUpperCase();

    if (!ALLOWED_METHODS.has(normalizedMethod)) {
        throw invalidRequest("The request method must be one of GET, POST, PATCH, PUT, or DELETE.");
    }

    return normalizedMethod;
}

function validateBody(body) {
    if (body === undefined) {
        return;
    }

    let serializedBody;

    try {
        serializedBody = JSON.stringify(body);
    } catch {
        throw invalidRequest("The request body must be JSON-serializable.");
    }

    if (serializedBody === undefined) {
        throw invalidRequest("The request body must be JSON-serializable.");
    }
}

function validateToken(token) {
    if (token === undefined || token === null) {
        return null;
    }

    if (typeof token !== "string" || token.trim().length === 0 || /[\r\n]/.test(token)) {
        throw invalidRequest("The request token must be a non-empty string.");
    }

    return token;
}

function validateHeaders(headers) {
    if (headers === undefined) {
        return {};
    }

    if (!isPlainObject(headers)) {
        throw invalidRequest("Request headers must be a plain object of string values.");
    }

    const validatedHeaders = {};

    for (const [name, value] of Object.entries(headers)) {
        if (typeof value !== "string" || name.trim().length === 0 || /[\r\n]/.test(name) || /[\r\n]/.test(value)) {
            throw invalidRequest("Request headers must be a plain object of string values.");
        }

        validatedHeaders[name] = value;
    }

    return validatedHeaders;
}

function validateTimeout(timeoutMs, defaultTimeoutMs = API_DEFAULT_TIMEOUT_MS) {
    if (timeoutMs === undefined) {
        return defaultTimeoutMs;
    }

    if (typeof timeoutMs !== "number" || !Number.isFinite(timeoutMs) || timeoutMs <= 0) {
        throw invalidRequest("The request timeout must be a positive finite number.");
    }

    return timeoutMs;
}

function buildRequestHeaders(customHeaders, hasBody, token) {
    const headers = {
        Accept: "application/json",
    };

    for (const [name, value] of Object.entries(customHeaders)) {
        if (!MANAGED_HEADER_NAMES.has(name.toLowerCase())) {
            headers[name] = value;
        }
    }

    if (hasBody) {
        headers["Content-Type"] = "application/json";
    }

    if (token !== null) {
        headers.Authorization = `Bearer ${token}`;
    }

    return headers;
}

function unwrapSuccessEnvelope(response) {
    const body = response.data;
    const status = response.status;

    if (!isPlainObject(body) || body.success !== true || !Object.prototype.hasOwnProperty.call(body, "data") || typeof body.message !== "string") {
        throw new ApiError("INVALID_RESPONSE", "The server returned an invalid response.", status);
    }

    return body.data;
}

function createHttpError(response) {
    const body = response.data;
    const status = response.status;

    if (
        isPlainObject(body) &&
        body.success === false &&
        isPlainObject(body.error) &&
        typeof body.error.code === "string" &&
        body.error.code.trim().length > 0 &&
        typeof body.error.message === "string" &&
        body.error.message.trim().length > 0
    ) {
        return new ApiError(body.error.code, body.error.message, status);
    }

    return new ApiError("HTTP_ERROR", `Request failed with status ${status}.`, status);
}

function handleResponse(response) {
    if (response.status >= 200 && response.status < 300) {
        return unwrapSuccessEnvelope(response);
    }

    throw createHttpError(response);
}

function isTimeoutError(error) {
    if (error.code === "ECONNABORTED" || error.code === "ETIMEDOUT") {
        return true;
    }

    return typeof error.message === "string" && /timeout/i.test(error.message);
}

async function sendRequest(requestConfig) {
    try {
        const response = await httpClient.request(requestConfig);

        return handleResponse(response);
    } catch (error) {
        if (error instanceof ApiError) {
            throw error;
        }

        if (axios.isAxiosError(error)) {
            if (isTimeoutError(error)) {
                throw new ApiError("OPERATION_TIMEOUT", "The request timed out. Please try again.");
            }

            if (error.response) {
                return handleResponse(error.response);
            }

            throw new ApiError(
                "NETWORK_UNAVAILABLE",
                "Unable to reach the server. Check your connection and try again.",
            );
        }

        throw new ApiError("API_REQUEST_FAILED", "The request could not be completed.");
    }
}

/**
 * Send a request to the AUREN backend and return the success envelope's data payload.
 *
 * @param {string} path
 * @param {ApiRequestOptions} [options]
 * @returns {Promise<*>}
 */
export async function apiRequest(path, options = {}) {
    if (!isPlainObject(options)) {
        throw invalidRequest("Request options must be a plain object.");
    }

    validatePath(path);

    const method = validateMethod(options.method);
    validateBody(options.body);
    const token = validateToken(options.token);
    const customHeaders = validateHeaders(options.headers);
    const timeoutMs = validateTimeout(options.timeoutMs);
    const origin = resolveApiOrigin();

    const hasBody = options.body !== undefined;
    const headers = buildRequestHeaders(customHeaders, hasBody, token);
    const requestConfig = {
        baseURL: `${origin}${API_VERSION_PATH}`,
        url: path,
        method,
        headers,
        timeout: timeoutMs,
        validateStatus: () => true,
    };

    if (hasBody) {
        requestConfig.data = options.body;
    }

    return sendRequest(requestConfig);
}

/**
 * Check the unversioned AUREN health endpoint and return its success envelope data.
 *
 * @param {ApiHealthRequestOptions} [options]
 * @returns {Promise<*>}
 */
export async function apiHealthRequest(options = {}) {
    if (!isPlainObject(options)) {
        throw invalidRequest("Request options must be a plain object.");
    }

    if (Object.keys(options).some((key) => key !== "timeoutMs")) {
        throw invalidRequest("The health request only accepts an optional timeoutMs option.");
    }

    const timeoutMs = validateTimeout(options.timeoutMs, API_HEALTH_TIMEOUT_MS);
    const origin = resolveApiOrigin();
    const requestConfig = {
        baseURL: origin,
        url: "/health/",
        method: "GET",
        headers: {
            Accept: "application/json",
        },
        timeout: timeoutMs,
        validateStatus: () => true,
    };

    return sendRequest(requestConfig);
}
