import { ApiError, apiHealthRequest } from "./apiClient";

function isPlainObject(value) {
    if (value === null || typeof value !== "object" || Array.isArray(value)) {
        return false;
    }

    const prototype = Object.getPrototypeOf(value);

    return prototype === Object.prototype || prototype === null;
}

export async function checkBackendConnection() {
    const data = await apiHealthRequest();

    if (!isPlainObject(data) || data.status !== "ok" || data.service !== "auren-backend") {
        throw new ApiError("INVALID_RESPONSE", "The server returned an invalid health response.");
    }
}
