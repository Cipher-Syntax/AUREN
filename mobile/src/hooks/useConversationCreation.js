import { useCallback } from "react";
import { createConversation as createConversationRequest } from "../services/conversationService";

export function useConversationCreation() {
    const createConversation = useCallback(async (input) => {
        return createConversationRequest(input);
    }, []);

    return {
        createConversation,
    };
}
