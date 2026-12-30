import { useCallback, useEffect, useRef, useState } from "react";
import { prepareDeviceRegistration } from "../services/deviceIdentityService";
import { registerDevice } from "../services/deviceService";

export function useDeviceRegistration() {
    const [status, setStatus] = useState("loading");
    const [identifier, setIdentifier] = useState("");
    const [prefill, setPrefill] = useState(null);
    const isMountedRef = useRef(true);
    const isPreparingRef = useRef(false);
    const requestSequenceRef = useRef(0);

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
            requestSequenceRef.current += 1;
            isPreparingRef.current = false;
        };
    }, []);

    const prepare = useCallback(async () => {
        if (isPreparingRef.current) {
            return;
        }

        isPreparingRef.current = true;
        const requestId = ++requestSequenceRef.current;

        if (isMountedRef.current) {
            setStatus("loading");
            setIdentifier("");
            setPrefill(null);
        }

        try {
            const prepared = await prepareDeviceRegistration();

            if (!isMountedRef.current || requestSequenceRef.current !== requestId) {
                return;
            }

            setIdentifier(prepared.identifier);
            setPrefill(prepared.prefill);
            setStatus("ready");
        } catch {
            if (!isMountedRef.current || requestSequenceRef.current !== requestId) {
                return;
            }

            setStatus("error");
        } finally {
            if (requestSequenceRef.current === requestId) {
                isPreparingRef.current = false;
            }
        }
    }, []);

    useEffect(() => {
        prepare();
    }, [prepare]);

    const retry = useCallback(() => prepare(), [prepare]);

    const register = useCallback((payload) => registerDevice(payload), []);

    return {
        status,
        identifier,
        prefill,
        retry,
        register,
    };
}
