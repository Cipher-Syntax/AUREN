import { ApiError } from "./apiClient";
import { authenticatedRequest } from "./authService";
import {
    CONVERSATION_TITLE_MAX_LENGTH,
    isMessageRole,
} from "../constants/conversation";

const ALLOWED_CREATE_FIELDS = new Set(["title"]);

function isPlainObject(value) {
    if (value === null || typeof value !== "object" || Array.isArray(value)) {
        return false;
    }

    const prototype = Object.getPrototypeOf(value);

    return prototype === Object.prototype || prototype === null;
}

function isPositiveIntegerConversationId(value) {
    return Number.isInteger(value) && value > 0;
}

function isNonEmptyString(value) {
    return typeof value === "string" && value.trim().length > 0;
}

function invalidRequest(message) {
    return new ApiError("INVALID_REQUEST", message);
}

function invalidConversationResponse() {
    return new ApiError("INVALID_RESPONSE", "The server returned an invalid conversation response.");
}

function invalidMessageResponse() {
    return new ApiError("INVALID_RESPONSE", "The server returned an invalid message response.");
}

function validateConversationId(conversationId) {
    if (!isPositiveIntegerConversationId(conversationId)) {
        throw invalidRequest("A valid conversation id is required.");
    }
}

function validateCreateInput(input) {
    if (!isPlainObject(input)) {
        throw invalidRequest("Conversation details must be a plain object.");
    }

    for (const key of Object.keys(input)) {
        if (!ALLOWED_CREATE_FIELDS.has(key)) {
            throw invalidRequest("The conversation creation contains an unsupported field.");
        }
    }

    if (!Object.prototype.hasOwnProperty.call(input, "title")) {
        return { title: "" };
    }

    if (typeof input.title !== "string") {
        throw invalidRequest("Conversation title must be a string.");
    }

    const title = input.title.trim();

    if (title.length > CONVERSATION_TITLE_MAX_LENGTH) {
        throw invalidRequest("Conversation title is too long.");
    }

    return { title };
}

function sanitizeConversation(value) {
    if (!isPlainObject(value)) {
        throw invalidConversationResponse();
    }

    const isValid =
        isPositiveIntegerConversationId(value.id) &&
        typeof value.title === "string" &&
        value.title.length <= CONVERSATION_TITLE_MAX_LENGTH &&
        isNonEmptyString(value.created_at) &&
        isNonEmptyString(value.updated_at);

    if (!isValid) {
        throw invalidConversationResponse();
    }

    return {
        id: value.id,
        title: value.title,
        created_at: value.created_at,
        updated_at: value.updated_at,
    };
}

function sanitizeMessage(value) {
    if (!isPlainObject(value)) {
        throw invalidMessageResponse();
    }

    const isValid =
        isPositiveIntegerConversationId(value.id) &&
        isMessageRole(value.role) &&
        typeof value.content === "string" &&
        value.content.trim().length > 0 &&
        isNonEmptyString(value.created_at) &&
        isNonEmptyString(value.updated_at);

    if (!isValid) {
        throw invalidMessageResponse();
    }

    return {
        id: value.id,
        role: value.role,
        content: value.content,
        created_at: value.created_at,
        updated_at: value.updated_at,
    };
}

function sanitizeConversationArray(values) {
    if (!Array.isArray(values)) {
        throw invalidConversationResponse();
    }

    return values.map(sanitizeConversation);
}

function sanitizeMessageArray(values) {
    if (!Array.isArray(values)) {
        throw invalidMessageResponse();
    }

    return values.map(sanitizeMessage);
}

function parseConversationData(data) {
    if (!isPlainObject(data)) {
        throw invalidConversationResponse();
    }

    return sanitizeConversation(data.conversation);
}

export async function listConversations() {
    const data = await authenticatedRequest("/conversations/");

    if (!isPlainObject(data)) {
        throw invalidConversationResponse();
    }

    return sanitizeConversationArray(data.conversations);
}

export async function createConversation(input) {
    const body = validateCreateInput(input);
    const data = await authenticatedRequest("/conversations/", {
        method: "POST",
        body,
    });

    return parseConversationData(data);
}

export async function getConversation(conversationId) {
    validateConversationId(conversationId);

    const data = await authenticatedRequest(`/conversations/${conversationId}/`);

    return parseConversationData(data);
}

export async function listMessages(conversationId) {
    validateConversationId(conversationId);

    const data = await authenticatedRequest(`/conversations/${conversationId}/messages/`);

    if (!isPlainObject(data)) {
        throw invalidMessageResponse();
    }

    return sanitizeMessageArray(data.messages);
}

export async function createMessage(conversationId, content) {
    validateConversationId(conversationId);

    if (typeof content !== "string" || content.trim().length === 0) {
        throw invalidRequest("Message content must not be blank.");
    }

    const body = { content };
    const data = await authenticatedRequest(`/conversations/${conversationId}/messages/`, {
        method: "POST",
        body,
    });

    if (!isPlainObject(data)) {
        throw invalidMessageResponse();
    }

    return sanitizeMessage(data.message);
}

export async function getConversationDetails(conversationId) {
    validateConversationId(conversationId);

    const [conversation, messages] = await Promise.all([
        getConversation(conversationId),
        listMessages(conversationId),
    ]);

    return {
        conversation,
        messages,
    };
}
