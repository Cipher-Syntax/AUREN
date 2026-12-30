import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { DEFAULT_ASSISTANT_STATUS, isAssistantStatus } from "../constants/assistantStatus";

const AssistantStatusContext = createContext(null);

export function AssistantStatusProvider({ children }) {
    const [status, setStatusState] = useState(DEFAULT_ASSISTANT_STATUS);

    const setStatus = useCallback((nextStatus) => {
        if (!isAssistantStatus(nextStatus)) {
            return;
        }

        setStatusState(nextStatus);
    }, []);

    const value = useMemo(
        () => ({
            status,
            setStatus,
        }),
        [status, setStatus],
    );

    return <AssistantStatusContext.Provider value={value}>{children}</AssistantStatusContext.Provider>;
}

export function useAssistantStatus() {
    const context = useContext(AssistantStatusContext);

    if (context === null) {
        throw new Error("useAssistantStatus must be used within an AssistantStatusProvider.");
    }

    return context;
}
