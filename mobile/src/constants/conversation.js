export const CONVERSATION_TITLE_MAX_LENGTH = 200;

export const UNTITLED_CONVERSATION_LABEL = "Untitled conversation";

export const MESSAGE_ROLES = Object.freeze(["user", "assistant", "system"]);

export const MESSAGE_ROLE_LABELS = Object.freeze({
    user: "You",
    assistant: "AUREN",
    system: "System",
});

export function isMessageRole(value) {
    return typeof value === "string" && MESSAGE_ROLES.includes(value);
}

export function getMessageRoleLabel(value) {
    return isMessageRole(value) ? MESSAGE_ROLE_LABELS[value] : "Unknown";
}

export function getConversationTitle(value) {
    if (typeof value === "string" && value.trim().length > 0) {
        return value.trim();
    }

    return UNTITLED_CONVERSATION_LABEL;
}

export function formatConversationTimestamp(value) {
    if (typeof value !== "string" || value.trim().length === 0) {
        return "Not available";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Not available";
    }

    try {
        return date.toLocaleString();
    } catch {
        return "Not available";
    }
}
