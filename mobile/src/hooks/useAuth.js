import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import {
    login as loginWithAuthService,
    logout as logoutWithAuthService,
    registerAccount,
    restoreSession,
    subscribeToAuthChanges,
} from "../services/authService";

const AuthContext = createContext(null);

function getSafeErrorMessage(error, fallbackMessage) {
    if (error && error.name === "ApiError" && typeof error.message === "string" && error.message.trim().length > 0) {
        return error.message;
    }

    return fallbackMessage;
}

/**
 * @param {{ children: import("react").ReactNode }} props
 */
export function AuthProvider({ children }) {
    const [user, setUser] = useState(null);
    const [isRestoring, setIsRestoring] = useState(true);
    const [restoreError, setRestoreError] = useState(null);
    const isMountedRef = useRef(false);

    useEffect(() => {
        isMountedRef.current = true;
        let isActive = true;

        const unsubscribe = subscribeToAuthChanges((authState) => {
            if (!isActive) {
                return;
            }

            setUser(authState.user);
        });

        const restore = async () => {
            try {
                const restoredUser = await restoreSession();

                if (!isActive) {
                    return;
                }

                setUser(restoredUser);
            } catch (error) {
                if (!isActive) {
                    return;
                }

                setUser(null);
                setRestoreError(getSafeErrorMessage(error, "Unable to restore your session. Please sign in again."));
            } finally {
                if (isActive) {
                    setIsRestoring(false);
                }
            }
        };

        restore();

        return () => {
            isActive = false;
            isMountedRef.current = false;
            unsubscribe();
        };
    }, []);

    const login = useCallback(async (credentials) => {
        const authenticatedUser = await loginWithAuthService(credentials);

        if (isMountedRef.current) {
            setUser(authenticatedUser);
            setRestoreError(null);
        }

        return authenticatedUser;
    }, []);

    const register = useCallback(async (details) => {
        const authenticatedUser = await registerAccount(details);

        if (isMountedRef.current) {
            setUser(authenticatedUser);
            setRestoreError(null);
        }

        return authenticatedUser;
    }, []);

    const logout = useCallback(async () => {
        try {
            await logoutWithAuthService();
        } catch {
            // Local session memory is already cleared by authService; the UI must not stay signed in.
        } finally {
            if (isMountedRef.current) {
                setUser(null);
                setRestoreError(null);
            }
        }
    }, []);

    const value = useMemo(
        () => ({
            user,
            isAuthenticated: user !== null,
            isRestoring,
            restoreError,
            login,
            register,
            logout,
        }),
        [user, isRestoring, restoreError, login, register, logout],
    );

    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
    const context = useContext(AuthContext);

    if (context === null) {
        throw new Error("useAuth must be used within an AuthProvider.");
    }

    return context;
}
