import { useCallback, useEffect, useRef, useState } from "react";
import { useFocusEffect } from "expo-router";
import { listConversations } from "../services/conversationService";

export function useConversations() {
    const [conversations, setConversations] = useState([]);
    const [status, setStatus] = useState("loading");
    const isMountedRef = useRef(true);
    const isInFlightRef = useRef(false);

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
        };
    }, []);

    const loadConversations = useCallback(async () => {
        if (isInFlightRef.current) {
            return;
        }

        isInFlightRef.current = true;

        if (isMountedRef.current) {
            setStatus("loading");
        }

        try {
            const nextConversations = await listConversations();

            if (isMountedRef.current) {
                setConversations(nextConversations);
                setStatus("ready");
            }
        } catch {
            if (isMountedRef.current) {
                setStatus("error");
            }
        } finally {
            isInFlightRef.current = false;
        }
    }, []);

    useFocusEffect(
        useCallback(() => {
            loadConversations();
        }, [loadConversations]),
    );

    return {
        conversations,
        status,
        refresh: loadConversations,
    };
}
