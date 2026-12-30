import { useCallback, useEffect, useRef, useState } from "react";
import { getDeviceDetails, updateDevice } from "../services/deviceService";

function isValidDeviceId(value) {
    return Number.isInteger(value) && value > 0;
}

function isNotFoundError(error) {
    return Boolean(error && (error.status === 404 || error.code === "NOT_FOUND"));
}

export function useDeviceDetails(deviceId) {
    const initialStatus = isValidDeviceId(deviceId) ? "loading" : "not_found";
    const [device, setDevice] = useState(null);
    const [capabilities, setCapabilities] = useState([]);
    const [status, setStatus] = useState(initialStatus);
    const [isRefreshing, setIsRefreshing] = useState(false);
    const [refreshError, setRefreshError] = useState(false);
    const isMountedRef = useRef(true);
    const inFlightRef = useRef(false);
    const requestSequenceRef = useRef(0);
    const deviceIdRef = useRef(deviceId);
    const statusRef = useRef(initialStatus);

    deviceIdRef.current = deviceId;

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
            requestSequenceRef.current += 1;
            inFlightRef.current = false;
        };
    }, []);

    useEffect(() => {
        const requestId = ++requestSequenceRef.current;
        inFlightRef.current = false;

        if (!isValidDeviceId(deviceId)) {
            statusRef.current = "not_found";

            if (isMountedRef.current) {
                setDevice(null);
                setCapabilities([]);
                setStatus("not_found");
                setIsRefreshing(false);
                setRefreshError(false);
            }

            return undefined;
        }

        let isCancelled = false;
        inFlightRef.current = true;
        statusRef.current = "loading";

        if (isMountedRef.current) {
            setDevice(null);
            setCapabilities([]);
            setStatus("loading");
            setIsRefreshing(false);
            setRefreshError(false);
        }

        const loadInitialDetails = async () => {
            try {
                const result = await getDeviceDetails(deviceId);

                if (isCancelled || !isMountedRef.current || requestSequenceRef.current !== requestId) {
                    return;
                }

                setDevice(result.device);
                setCapabilities(result.capabilities);
                statusRef.current = "ready";
                setStatus("ready");
                setRefreshError(false);
            } catch (error) {
                if (isCancelled || !isMountedRef.current || requestSequenceRef.current !== requestId) {
                    return;
                }

                if (isNotFoundError(error)) {
                    setDevice(null);
                    setCapabilities([]);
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
    }, [deviceId]);

    const refresh = useCallback(async () => {
        const currentDeviceId = deviceIdRef.current;

        if (!isValidDeviceId(currentDeviceId) || statusRef.current === "not_found" || inFlightRef.current) {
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
                setDevice(null);
                setCapabilities([]);
                statusRef.current = "loading";
                setStatus("loading");
                setIsRefreshing(false);
            }
        }

        try {
            const result = await getDeviceDetails(currentDeviceId);

            if (!isMountedRef.current || requestSequenceRef.current !== requestId) {
                return;
            }

            setDevice(result.device);
            setCapabilities(result.capabilities);
            statusRef.current = "ready";
            setStatus("ready");
            setRefreshError(false);
        } catch (error) {
            if (!isMountedRef.current || requestSequenceRef.current !== requestId) {
                return;
            }

            if (isNotFoundError(error)) {
                setDevice(null);
                setCapabilities([]);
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

    const updateMetadata = useCallback(async (updates) => {
        const currentDeviceId = deviceIdRef.current;
        const updatedDevice = await updateDevice(currentDeviceId, updates);

        if (isMountedRef.current && deviceIdRef.current === currentDeviceId) {
            setDevice(updatedDevice);
        }

        return updatedDevice;
    }, []);

    return {
        device,
        capabilities,
        status,
        isRefreshing,
        refreshError,
        refresh,
        updateMetadata,
    };
}
