import { useEffect, useRef } from "react";
import { Stack, useRootNavigationState, useRouter, useSegments } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { colors } from "../constants/theme";
import { AuthProvider, useAuth } from "../hooks/useAuth";

SplashScreen.preventAutoHideAsync().catch(() => {
    // If the native splash screen was already hidden, keep mounting the app normally.
});

function getRedirectTarget(isAuthenticated, segments) {
    const firstSegment = segments[0];

    if (!isAuthenticated) {
        return firstSegment === "(auth)" ? null : "/(auth)/login";
    }

    return firstSegment === "(app)" ? null : "/(app)";
}

function RootNavigator() {
    const { isAuthenticated, isRestoring } = useAuth();
    const segments = useSegments();
    const router = useRouter();
    const rootNavigationState = useRootNavigationState();
    const lastRedirectRef = useRef(null);
    const hasHiddenSplashRef = useRef(false);
    const navigationReady = Boolean(rootNavigationState?.key);
    const redirectTarget = getRedirectTarget(isAuthenticated, segments);

    useEffect(() => {
        if (isRestoring || !navigationReady) {
            return;
        }

        if (redirectTarget === null) {
            lastRedirectRef.current = null;
            return;
        }

        if (lastRedirectRef.current === redirectTarget) {
            return;
        }

        lastRedirectRef.current = redirectTarget;
        router.replace(redirectTarget);
    }, [isRestoring, navigationReady, redirectTarget, router]);

    useEffect(() => {
        if (isRestoring || !navigationReady || redirectTarget !== null || hasHiddenSplashRef.current) {
            return;
        }

        hasHiddenSplashRef.current = true;
        SplashScreen.hide();
    }, [isRestoring, navigationReady, redirectTarget]);

    if (isRestoring) {
        return null;
    }

    return (
        <Stack
            screenOptions={{
                headerShown: false,
                contentStyle: { backgroundColor: colors.background },
            }}
        />
    );
}

export default function RootLayout() {
    return (
        <AuthProvider>
            <StatusBar style="light" />
            <RootNavigator />
        </AuthProvider>
    );
}
