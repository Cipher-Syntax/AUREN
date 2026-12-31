import { getAurenNativeModule } from "../../modules/auren-native";

/**
 * @typedef {Object} NativeModuleInfo
 * @property {"AurenNative"} name
 * @property {"com.auren.native"} modulePackage
 * @property {string} version
 * @property {"android"} platform
 * @property {true} available
 */

/**
 * @typedef {Object} NativePingResult
 * @property {string} message
 * @property {"AurenNative"} respondedBy
 */

const EXPECTED_MODULE_NAME = "AurenNative";
const EXPECTED_MODULE_PACKAGE = "com.auren.native";
const EXPECTED_PLATFORM = "android";
const EXPECTED_RESPONDED_BY = "AurenNative";

const UNAVAILABLE_MESSAGE = "The AUREN native Android module is not available in this build.";
const MODULE_INFO_FAILED_MESSAGE = "Unable to read native module information.";
const PING_FAILED_MESSAGE = "Unable to reach the AUREN native Android module.";
const INVALID_MODULE_INFO_MESSAGE = "The native module returned an invalid information response.";
const INVALID_PING_MESSAGE = "The native module returned an invalid ping response.";

/**
 * Typed error returned for all native bridge failures.
 */
export class NativeBridgeError extends Error {
    /**
     * @param {"NATIVE_MODULE_UNAVAILABLE" | "INVALID_ARGUMENTS" | "INVALID_RESPONSE" | "NATIVE_CALL_FAILED"} code
     * @param {string} message
     */
    constructor(code, message) {
        super(message);
        this.name = "NativeBridgeError";
        this.code = code;
    }
}

function isPlainObject(value) {
    if (value === null || typeof value !== "object" || Array.isArray(value)) {
        return false;
    }

    const prototype = Object.getPrototypeOf(value);

    return prototype === Object.prototype || prototype === null;
}

function isNativeModuleAvailable(nativeModule = getAurenNativeModule()) {
    if (!nativeModule || typeof nativeModule.isAvailable !== "function") {
        return false;
    }

    try {
        return nativeModule.isAvailable() === true;
    } catch {
        return false;
    }
}

function unavailableError() {
    return new NativeBridgeError("NATIVE_MODULE_UNAVAILABLE", UNAVAILABLE_MESSAGE);
}

function sanitizeModuleInfo(response) {
    if (!isPlainObject(response)) {
        throw new NativeBridgeError("INVALID_RESPONSE", INVALID_MODULE_INFO_MESSAGE);
    }

    const validFields =
        response.name === EXPECTED_MODULE_NAME &&
        response.modulePackage === EXPECTED_MODULE_PACKAGE &&
        typeof response.version === "string" &&
        response.version.trim().length > 0 &&
        response.platform === EXPECTED_PLATFORM &&
        typeof response.available === "boolean";

    if (!validFields) {
        throw new NativeBridgeError("INVALID_RESPONSE", INVALID_MODULE_INFO_MESSAGE);
    }

    if (response.available !== true) {
        throw unavailableError();
    }

    return {
        name: EXPECTED_MODULE_NAME,
        modulePackage: EXPECTED_MODULE_PACKAGE,
        version: response.version,
        platform: EXPECTED_PLATFORM,
        available: true,
    };
}

function sanitizePingResult(response, expectedMessage) {
    if (!isPlainObject(response)) {
        throw new NativeBridgeError("INVALID_RESPONSE", INVALID_PING_MESSAGE);
    }

    if (typeof response.message !== "string" || response.message !== expectedMessage) {
        throw new NativeBridgeError("INVALID_RESPONSE", INVALID_PING_MESSAGE);
    }

    if (response.respondedBy !== EXPECTED_RESPONDED_BY) {
        throw new NativeBridgeError("INVALID_RESPONSE", INVALID_PING_MESSAGE);
    }

    return {
        message: expectedMessage,
        respondedBy: EXPECTED_RESPONDED_BY,
    };
}

export const AurenNative = Object.freeze({
    /**
     * Synchronous availability check that never throws.
     *
     * @returns {boolean}
     */
    isAvailable() {
        try {
            return isNativeModuleAvailable();
        } catch {
            return false;
        }
    },

    /**
     * Reads sanitized identity and availability information from the native module.
     *
     * @returns {Promise<NativeModuleInfo>}
     */
    async getModuleInfo() {
        try {
            const nativeModule = getAurenNativeModule();

            if (!isNativeModuleAvailable(nativeModule)) {
                throw unavailableError();
            }

            if (typeof nativeModule.getModuleInfo !== "function") {
                throw new NativeBridgeError("NATIVE_CALL_FAILED", MODULE_INFO_FAILED_MESSAGE);
            }

            let response;

            try {
                response = await nativeModule.getModuleInfo();
            } catch {
                throw new NativeBridgeError("NATIVE_CALL_FAILED", MODULE_INFO_FAILED_MESSAGE);
            }

            return sanitizeModuleInfo(response);
        } catch (error) {
            if (error instanceof NativeBridgeError) {
                throw error;
            }

            throw new NativeBridgeError("NATIVE_CALL_FAILED", MODULE_INFO_FAILED_MESSAGE);
        }
    },

    /**
     * Sends an unchanged string message to the native module and returns its sanitized echo response.
     *
     * @param {string} message
     * @returns {Promise<NativePingResult>}
     */
    async ping(message) {
        if (typeof message !== "string") {
            throw new NativeBridgeError("INVALID_ARGUMENTS", "Ping message must be a string.");
        }

        try {
            const nativeModule = getAurenNativeModule();

            if (!isNativeModuleAvailable(nativeModule)) {
                throw unavailableError();
            }

            if (typeof nativeModule.ping !== "function") {
                throw new NativeBridgeError("NATIVE_CALL_FAILED", PING_FAILED_MESSAGE);
            }

            let response;

            try {
                response = await nativeModule.ping(message);
            } catch {
                throw new NativeBridgeError("NATIVE_CALL_FAILED", PING_FAILED_MESSAGE);
            }

            return sanitizePingResult(response, message);
        } catch (error) {
            if (error instanceof NativeBridgeError) {
                throw error;
            }

            throw new NativeBridgeError("NATIVE_CALL_FAILED", PING_FAILED_MESSAGE);
        }
    },
});
