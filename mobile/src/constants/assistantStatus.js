export const ASSISTANT_STATUSES = Object.freeze(["idle", "listening", "processing", "speaking"]);

export const DEFAULT_ASSISTANT_STATUS = "idle";

export const ASSISTANT_STATUS_LABELS = Object.freeze({
    idle: "Idle",
    listening: "Listening",
    processing: "Processing",
    speaking: "Speaking",
});

export function isAssistantStatus(value) {
    return ASSISTANT_STATUSES.includes(value);
}
