import { useCallback, useEffect, useRef, useState } from "react";
import { useFocusEffect } from "expo-router";
import { checkBackendConnection } from "../services/connectionService";

export function useConnectionStatus() {
    const [status, setStatus] = useState("checking");
    const isMountedRef = useRef(true);
    const isCheckingRef = useRef(false);

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
        };
    }, []);

    const probeConnection = useCallback(async () => {
        if (isCheckingRef.current) {
            return;
        }

        isCheckingRef.current = true;
        setStatus("checking");

        try {
            await checkBackendConnection();

            if (isMountedRef.current) {
                setStatus("connected");
            }
        } catch {
            if (isMountedRef.current) {
                setStatus("offline");
            }
        } finally {
            isCheckingRef.current = false;
        }
    }, []);

    useFocusEffect(
        useCallback(() => {
            probeConnection();
        }, [probeConnection]),
    );

    return {
        status,
        retry: probeConnection,
    };
}
