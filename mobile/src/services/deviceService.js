import { ApiError } from "./apiClient";
import { authenticatedRequest } from "./authService";
import {
    DEVICE_FIELD_LIMITS,
    isCapabilityExecutionMode,
    isDeviceStatus,
} from "../constants/device";

const ALLOWED_REGISTRATION_FIELDS = new Set([
    "device_identifier",
    "name",
    "manufacturer",
    "model",
    "android_version",
    "app_version",
]);

const ALLOWED_METADATA_FIELDS = new Set([
    "name",
    "manufacturer",
    "model",
    "android_version",
    "app_version",
]);

const OPTIONAL_METADATA_FIELDS = ["manufacturer", "model", "android_version", "app_version"];

function isPlainObject(value) {
    if (value === null || typeof value !== "object" || Array.isArray(value)) {
        return false;
    }

    const prototype = Object.getPrototypeOf(value);

    return prototype === Object.prototype || prototype === null;
}

function isPositiveIntegerDeviceId(value) {
    return Number.isInteger(value) && value > 0;
}

function isNonEmptyString(value) {
    return typeof value === "string" && value.trim().length > 0;
}

function invalidRequest(message) {
    return new ApiError("INVALID_REQUEST", message);
}

function invalidDeviceResponse() {
    return new ApiError("INVALID_RESPONSE", "The server returned an invalid device response.");
}

function validateDeviceId(deviceId) {
    if (!isPositiveIntegerDeviceId(deviceId)) {
        throw invalidRequest("A valid device id is required.");
    }
}

function validateDeviceInput(input) {
    if (!isPlainObject(input)) {
        throw invalidRequest("Device details must be a plain object.");
    }

    for (const key of Object.keys(input)) {
        if (!ALLOWED_REGISTRATION_FIELDS.has(key)) {
            throw invalidRequest("The device registration contains an unsupported field.");
        }
    }

    if (typeof input.device_identifier !== "string" || input.device_identifier.trim().length === 0) {
        throw invalidRequest("A device identifier is required.");
    }

    if (typeof input.name !== "string" || input.name.trim().length === 0) {
        throw invalidRequest("A device name is required.");
    }

    const deviceIdentifier = input.device_identifier.trim();
    const name = input.name.trim();

    if (deviceIdentifier.length > DEVICE_FIELD_LIMITS.device_identifier) {
        throw invalidRequest("The device identifier is too long.");
    }

    if (name.length > DEVICE_FIELD_LIMITS.name) {
        throw invalidRequest("The device name is too long.");
    }

    const body = {
        device_identifier: deviceIdentifier,
        name,
    };

    for (const field of OPTIONAL_METADATA_FIELDS) {
        if (!Object.prototype.hasOwnProperty.call(input, field)) {
            continue;
        }

        if (typeof input[field] !== "string") {
            throw invalidRequest("Device metadata fields must be strings.");
        }

        const value = input[field].trim();

        if (value.length > DEVICE_FIELD_LIMITS[field]) {
            throw invalidRequest("A device metadata field is too long.");
        }

        body[field] = value;
    }

    return body;
}

function validateMetadataUpdates(updates) {
    if (!isPlainObject(updates)) {
        throw invalidRequest("Device updates must be a plain object.");
    }

    const keys = Object.keys(updates);

    if (keys.length === 0) {
        throw invalidRequest("At least one device metadata field is required.");
    }

    for (const key of keys) {
        if (!ALLOWED_METADATA_FIELDS.has(key)) {
            throw invalidRequest("The device update contains an unsupported field.");
        }
    }

    const body = {};

    for (const key of keys) {
        if (typeof updates[key] !== "string") {
            throw invalidRequest("Device metadata fields must be strings.");
        }

        const value = updates[key].trim();

        if (key === "name" && value.length === 0) {
            throw invalidRequest("A device name is required.");
        }

        if (value.length > DEVICE_FIELD_LIMITS[key]) {
            throw invalidRequest("A device metadata field is too long.");
        }

        body[key] = value;
    }

    return body;
}

function sanitizeDevice(value) {
    if (!isPlainObject(value)) {
        throw invalidDeviceResponse();
    }

    const requiredStringsAreValid =
        isNonEmptyString(value.device_identifier) &&
        value.device_identifier.length <= DEVICE_FIELD_LIMITS.device_identifier &&
        isNonEmptyString(value.name) &&
        value.name.length <= DEVICE_FIELD_LIMITS.name;
    const optionalStringsAreValid =
        typeof value.manufacturer === "string" &&
        typeof value.model === "string" &&
        typeof value.android_version === "string" &&
        typeof value.app_version === "string";
    const timestampsAreValid =
        isNonEmptyString(value.last_seen_at) &&
        isNonEmptyString(value.created_at) &&
        isNonEmptyString(value.updated_at);

    if (
        !Number.isInteger(value.id) ||
        value.id <= 0 ||
        !requiredStringsAreValid ||
        !optionalStringsAreValid ||
        !isDeviceStatus(value.status) ||
        !timestampsAreValid
    ) {
        throw invalidDeviceResponse();
    }

    return {
        id: value.id,
        device_identifier: value.device_identifier,
        name: value.name,
        manufacturer: value.manufacturer,
        model: value.model,
        android_version: value.android_version,
        app_version: value.app_version,
        status: value.status,
        last_seen_at: value.last_seen_at,
        created_at: value.created_at,
        updated_at: value.updated_at,
    };
}

function sanitizeCapability(value) {
    if (
        !isPlainObject(value) ||
        !isNonEmptyString(value.action) ||
        value.action.length > 100 ||
        typeof value.supported !== "boolean" ||
        !isCapabilityExecutionMode(value.execution_mode) ||
        !isPlainObject(value.details)
    ) {
        throw invalidDeviceResponse();
    }

    return {
        action: value.action,
        supported: value.supported,
        execution_mode: value.execution_mode,
        details: value.details,
    };
}

function sanitizeDeviceArray(values) {
    if (!Array.isArray(values)) {
        throw invalidDeviceResponse();
    }

    return values.map(sanitizeDevice);
}

function sanitizeCapabilityArray(values) {
    if (!Array.isArray(values)) {
        throw invalidDeviceResponse();
    }

    return values.map(sanitizeCapability);
}

function parseDeviceData(data) {
    if (!isPlainObject(data)) {
        throw invalidDeviceResponse();
    }

    return sanitizeDevice(data.device);
}

export async function listDevices() {
    const data = await authenticatedRequest("/devices/");

    if (!isPlainObject(data)) {
        throw invalidDeviceResponse();
    }

    return sanitizeDeviceArray(data.devices);
}

export async function registerDevice(input) {
    const body = validateDeviceInput(input);
    const data = await authenticatedRequest("/devices/register/", {
        method: "POST",
        body,
    });

    if (!isPlainObject(data)) {
        throw invalidDeviceResponse();
    }

    return {
        device: sanitizeDevice(data.device),
        capabilities: sanitizeCapabilityArray(data.capabilities),
    };
}

export async function getDevice(deviceId) {
    validateDeviceId(deviceId);

    const data = await authenticatedRequest(`/devices/${deviceId}/`);

    return parseDeviceData(data);
}

export async function updateDevice(deviceId, updates) {
    validateDeviceId(deviceId);

    const body = validateMetadataUpdates(updates);
    const data = await authenticatedRequest(`/devices/${deviceId}/`, {
        method: "PATCH",
        body,
    });

    return parseDeviceData(data);
}

export async function getDeviceCapabilities(deviceId) {
    validateDeviceId(deviceId);

    const data = await authenticatedRequest(`/devices/${deviceId}/capabilities/`);

    if (!isPlainObject(data)) {
        throw invalidDeviceResponse();
    }

    return sanitizeCapabilityArray(data.capabilities);
}

export async function getDeviceDetails(deviceId) {
    validateDeviceId(deviceId);

    const [device, capabilities] = await Promise.all([
        getDevice(deviceId),
        getDeviceCapabilities(deviceId),
    ]);

    return {
        device,
        capabilities,
    };
}
