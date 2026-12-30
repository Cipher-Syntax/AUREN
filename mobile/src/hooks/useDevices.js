import { useCallback, useEffect, useRef, useState } from "react";
import { useFocusEffect } from "expo-router";
import { listDevices } from "../services/deviceService";

export function useDevices() {
    const [devices, setDevices] = useState([]);
    const [status, setStatus] = useState("loading");
    const isMountedRef = useRef(true);
    const isInFlightRef = useRef(false);

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
        };
    }, []);

    const loadDevices = useCallback(async () => {
        if (isInFlightRef.current) {
            return;
        }

        isInFlightRef.current = true;

        if (isMountedRef.current) {
            setStatus("loading");
        }

        try {
            const nextDevices = await listDevices();

            if (isMountedRef.current) {
                setDevices(nextDevices);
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
            loadDevices();
        }, [loadDevices]),
    );

    return {
        devices,
        status,
        refresh: loadDevices,
    };
}
