import { useCallback, useEffect, useRef, useState } from "react";
import { AurenNative } from "../services/deviceBridge";

const PING_MESSAGE = "Hello from React Native";

export function useNativeModuleStatus() {
    const [status, setStatus] = useState("checking");
    const [moduleInfo, setModuleInfo] = useState(null);
    const [isPinging, setIsPinging] = useState(false);
    const [pingResult, setPingResult] = useState(null);
    const [pingError, setPingError] = useState(null);

    const isMountedRef = useRef(true);
    const isCheckingRef = useRef(false);
    const isPingingRef = useRef(false);
    const statusRef = useRef("checking");
    const checkIdRef = useRef(0);
    const pingIdRef = useRef(0);

    const runCheck = useCallback(async () => {
        if (isCheckingRef.current) {
            return;
        }

        isCheckingRef.current = true;
        checkIdRef.current += 1;
        const currentCheckId = checkIdRef.current;

        if (isMountedRef.current) {
            statusRef.current = "checking";
            setStatus("checking");
            setModuleInfo(null);
            setPingResult(null);
            setPingError(null);
        }

        try {
            const available = AurenNative.isAvailable();

            if (!isMountedRef.current || checkIdRef.current !== currentCheckId) {
                return;
            }

            if (!available) {
                statusRef.current = "unavailable";
                setStatus("unavailable");
                setModuleInfo(null);
                return;
            }

            try {
                const info = await AurenNative.getModuleInfo();

                if (!isMountedRef.current || checkIdRef.current !== currentCheckId) {
                    return;
                }

                statusRef.current = "available";
                setModuleInfo(info);
                setStatus("available");
            } catch {
                if (!isMountedRef.current || checkIdRef.current !== currentCheckId) {
                    return;
                }

                statusRef.current = "error";
                setModuleInfo(null);
                setStatus("error");
            }
        } catch {
            if (!isMountedRef.current || checkIdRef.current !== currentCheckId) {
                return;
            }

            statusRef.current = "error";
            setModuleInfo(null);
            setStatus("error");
        } finally {
            if (checkIdRef.current === currentCheckId) {
                isCheckingRef.current = false;
            }
        }
    }, []);

    const ping = useCallback(async () => {
        if (statusRef.current !== "available" || isPingingRef.current || isCheckingRef.current) {
            return;
        }

        isPingingRef.current = true;
        pingIdRef.current += 1;
        const currentPingId = pingIdRef.current;
        const currentCheckId = checkIdRef.current;

        if (isMountedRef.current) {
            setIsPinging(true);
            setPingError(false);
        }

        try {
            const result = await AurenNative.ping(PING_MESSAGE);

            if (
                !isMountedRef.current ||
                pingIdRef.current !== currentPingId ||
                checkIdRef.current !== currentCheckId ||
                statusRef.current !== "available"
            ) {
                return;
            }

            setPingResult(result);
            setPingError(false);
        } catch {
            if (
                !isMountedRef.current ||
                pingIdRef.current !== currentPingId ||
                checkIdRef.current !== currentCheckId ||
                statusRef.current !== "available"
            ) {
                return;
            }

            setPingError(true);
        } finally {
            if (pingIdRef.current === currentPingId) {
                isPingingRef.current = false;

                if (isMountedRef.current) {
                    setIsPinging(false);
                }
            }
        }
    }, []);

    useEffect(() => {
        isMountedRef.current = true;
        runCheck();

        return () => {
            isMountedRef.current = false;
            isCheckingRef.current = false;
            isPingingRef.current = false;
            checkIdRef.current += 1;
        };
    }, [runCheck]);

    return {
        status,
        moduleInfo,
        isPinging,
        pingResult,
        pingError,
        refresh: runCheck,
        ping,
    };
}
