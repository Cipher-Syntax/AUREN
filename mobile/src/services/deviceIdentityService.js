import Constants from "expo-constants";
import * as Device from "expo-device";
import * as SecureStore from "expo-secure-store";
import { ApiError } from "./apiClient";
import { DEVICE_FIELD_LIMITS } from "../constants/device";

export const DEVICE_IDENTIFIER_STORAGE_KEY = "auren.device.identifier.v1";

const IDENTITY_ERROR_MESSAGE = "Unable to prepare device registration. Please try again.";
const DEFAULT_DEVICE_NAME = "My AUREN device";

function createIdentityError() {
    return new ApiError("DEVICE_IDENTITY_FAILED", IDENTITY_ERROR_MESSAGE);
}

function isValidStoredIdentifier(value) {
    return typeof value === "string" && value.trim().length > 0 && value.length <= DEVICE_FIELD_LIMITS.device_identifier;
}

function createRandomSegment() {
    const segment = Math.random().toString(36).slice(2, 10);

    return segment.length > 0 ? segment : "0";
}

function generateDeviceIdentifier() {
    const timestamp = Date.now().toString(36);
    const identifier = `auren-device-${timestamp}-${createRandomSegment()}-${createRandomSegment()}`;

    return identifier.slice(0, DEVICE_FIELD_LIMITS.device_identifier);
}

async function loadOrCreateDeviceIdentifier() {
    let storedIdentifier;

    try {
        storedIdentifier = await SecureStore.getItemAsync(DEVICE_IDENTIFIER_STORAGE_KEY);
    } catch {
        throw createIdentityError();
    }

    if (isValidStoredIdentifier(storedIdentifier)) {
        return storedIdentifier;
    }

    const identifier = generateDeviceIdentifier();

    try {
        await SecureStore.setItemAsync(DEVICE_IDENTIFIER_STORAGE_KEY, identifier);
    } catch {
        throw createIdentityError();
    }

    return identifier;
}

function sanitizeMetadataValue(value, maxLength) {
    if (value === null || value === undefined) {
        return "";
    }

    const normalized = String(value).replace(/[\r\n\t]+/g, " ").replace(/\s+/g, " ").trim();

    return normalized.slice(0, maxLength).trim();
}

export function getDeviceRegistrationPrefill() {
    const deviceName = sanitizeMetadataValue(Device.deviceName, DEVICE_FIELD_LIMITS.name);
    const modelName = sanitizeMetadataValue(Device.modelName, DEVICE_FIELD_LIMITS.model);
    const name = deviceName || modelName || DEFAULT_DEVICE_NAME;
    const appVersion = sanitizeMetadataValue(Constants.expoConfig?.version, DEVICE_FIELD_LIMITS.app_version);

    return {
        name: name.slice(0, DEVICE_FIELD_LIMITS.name).trim() || DEFAULT_DEVICE_NAME,
        manufacturer: sanitizeMetadataValue(Device.manufacturer, DEVICE_FIELD_LIMITS.manufacturer),
        model: modelName,
        android_version: sanitizeMetadataValue(Device.osVersion, DEVICE_FIELD_LIMITS.android_version),
        app_version: appVersion,
    };
}

export async function prepareDeviceRegistration() {
    const identifier = await loadOrCreateDeviceIdentifier();

    return {
        identifier,
        prefill: getDeviceRegistrationPrefill(),
    };
}
