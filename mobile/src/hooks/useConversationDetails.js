import { useCallback, useEffect, useRef, useState } from "react";
import {
    createMessage,
    getConversationDetails,
} from "../services/conversationService";

function isValidConversationId(value) {
    return Number.isInteger(value) && value > 0;
}

function isNotFoundError(error) {
    return Boolean(error && (error.status === 404 || error.code === "NOT_FOUND"));
}

export function useConversationDetails(conversationId) {
    const initialStatus = isValidConversationId(conversationId) ? "loading" : "not_found";
    const [conversation, setConversation] = useState(null);
    const [messages, setMessages] = useState([]);
    const [status, setStatus] = useState(initialStatus);
    const [isRefreshing, setIsRefreshing] = useState(false);
    const [refreshError, setRefreshError] = useState(false);
    const [isSending, setIsSending] = useState(false);
    const isMountedRef = useRef(true);
    const inFlightRef = useRef(false);
    const sendInFlightRef = useRef(false);
    const requestSequenceRef = useRef(0);
    const sendSequenceRef = useRef(0);
    const conversationIdRef = useRef(conversationId);
    const statusRef = useRef(initialStatus);

    conversationIdRef.current = conversationId;

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
            requestSequenceRef.current += 1;
            sendSequenceRef.current += 1;
            inFlightRef.current = false;
            sendInFlightRef.current = false;
        };
    }, []);

    useEffect(() => {
        const requestId = ++requestSequenceRef.current;
        inFlightRef.current = false;
        sendSequenceRef.current += 1;
        sendInFlightRef.current = false;

        if (!isValidConversationId(conversationId)) {
            statusRef.current = "not_found";

            if (isMountedRef.current) {
                setConversation(null);
                setMessages([]);
                setStatus("not_found");
                setIsRefreshing(false);
                setRefreshError(false);
                setIsSending(false);
            }

            return undefined;
        }

        let isCancelled = false;
        inFlightRef.current = true;
        statusRef.current = "loading";

        if (isMountedRef.current) {
            setConversation(null);
            setMessages([]);
            setStatus("loading");
            setIsRefreshing(false);
            setRefreshError(false);
            setIsSending(false);
        }

        const loadInitialDetails = async () => {
            try {
                const result = await getConversationDetails(conversationId);

                if (isCancelled || !isMountedRef.current || requestSequenceRef.current !== requestId) {
                    return;
                }

                setConversation(result.conversation);
                setMessages(result.messages);
                statusRef.current = "ready";
                setStatus("ready");
                setRefreshError(false);
            } catch (error) {
                if (isCancelled || !isMountedRef.current || requestSequenceRef.current !== requestId) {
                    return;
                }

                if (isNotFoundError(error)) {
                    setConversation(null);
                    setMessages([]);
                    statusRef.current = "not_found";
                    setStatus("not_found");
                } else {
                    statusRef.current = "error";
                    setStatus("error");
                }
            } finally {
                if (requestSequenceRef.current === requestId) {
                    inFlightRef.current = false;
                }
            }
        };

        loadInitialDetails();

        return () => {
            isCancelled = true;
        };
    }, [conversationId]);

    const refresh = useCallback(async () => {
        const currentConversationId = conversationIdRef.current;

        if (
            !isValidConversationId(currentConversationId) ||
            statusRef.current === "not_found" ||
            inFlightRef.current ||
            sendInFlightRef.current
        ) {
            return;
        }

        const isReadyRefresh = statusRef.current === "ready";
        const requestId = ++requestSequenceRef.current;

        inFlightRef.current = true;

        if (isMountedRef.current) {
            setRefreshError(false);

            if (isReadyRefresh) {
                setIsRefreshing(true);
            } else {
                setConversation(null);
                setMessages([]);
                statusRef.current = "loading";
                setStatus("loading");
                setIsRefreshing(false);
            }
        }

        try {
            const result = await getConversationDetails(currentConversationId);

            if (!isMountedRef.current || requestSequenceRef.current !== requestId) {
                return;
            }

            setConversation(result.conversation);
            setMessages(result.messages);
            statusRef.current = "ready";
            setStatus("ready");
            setRefreshError(false);
        } catch (error) {
            if (!isMountedRef.current || requestSequenceRef.current !== requestId) {
                return;
            }

            if (isNotFoundError(error)) {
                setConversation(null);
                setMessages([]);
                statusRef.current = "not_found";
                setStatus("not_found");
                setRefreshError(false);
            } else if (isReadyRefresh) {
                statusRef.current = "ready";
                setRefreshError(true);
            } else {
                statusRef.current = "error";
                setStatus("error");
            }
        } finally {
            if (requestSequenceRef.current === requestId) {
                inFlightRef.current = false;

                if (isMountedRef.current) {
                    setIsRefreshing(false);
                }
            }
        }
    }, []);

    const sendMessage = useCallback(async (content) => {
        const currentConversationId = conversationIdRef.current;

        if (
            !isValidConversationId(currentConversationId) ||
            statusRef.current !== "ready" ||
            inFlightRef.current ||
            sendInFlightRef.current
        ) {
            return null;
        }

        const sendId = ++sendSequenceRef.current;

        sendInFlightRef.current = true;

        if (isMountedRef.current) {
            setIsSending(true);
        }

        try {
            const message = await createMessage(currentConversationId, content);

            if (isMountedRef.current && conversationIdRef.current === currentConversationId) {
                setMessages((currentMessages) => {
                    if (currentMessages.some((existing) => existing.id === message.id)) {
                        return currentMessages;
                    }

                    return [...currentMessages, message];
                });
            }

            return message;
        } finally {
            if (sendSequenceRef.current === sendId) {
                sendInFlightRef.current = false;

                if (isMountedRef.current && conversationIdRef.current === currentConversationId) {
                    setIsSending(false);
                }
            }
        }
    }, []);

    return {
        conversation,
        messages,
        status,
        isRefreshing,
        refreshError,
        isSending,
        refresh,
        sendMessage,
    };
}
