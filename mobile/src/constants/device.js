export const DEVICE_STATUSES = Object.freeze(["active", "inactive", "offline"]);

export const DEVICE_STATUS_LABELS = Object.freeze({
    active: "Active",
    inactive: "Inactive",
    offline: "Offline",
});

export const CAPABILITY_EXECUTION_MODES = Object.freeze(["normal", "root", "both"]);

export const CAPABILITY_EXECUTION_MODE_LABELS = Object.freeze({
    normal: "Normal",
    root: "Root",
    both: "Both",
});

export const DEVICE_FIELD_LIMITS = Object.freeze({
    device_identifier: 128,
    name: 100,
    manufacturer: 100,
    model: 100,
    android_version: 50,
    app_version: 50,
});

export function isDeviceStatus(value) {
    return typeof value === "string" && DEVICE_STATUSES.includes(value);
}

export function isCapabilityExecutionMode(value) {
    return typeof value === "string" && CAPABILITY_EXECUTION_MODES.includes(value);
}

export function getDeviceStatusLabel(value) {
    return isDeviceStatus(value) ? DEVICE_STATUS_LABELS[value] : "Unknown";
}

export function getCapabilityExecutionModeLabel(value) {
    return isCapabilityExecutionMode(value) ? CAPABILITY_EXECUTION_MODE_LABELS[value] : "Unknown";
}
