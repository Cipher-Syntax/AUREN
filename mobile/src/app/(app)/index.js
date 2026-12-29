import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useAuth } from "../../hooks/useAuth";
import { colors, lineHeightFor, opacity, radii, spacing, typography } from "../../constants/theme";

export default function AppIndex() {
    const { user, logout } = useAuth();
    const [isLoggingOut, setIsLoggingOut] = useState(false);
    const [logoutError, setLogoutError] = useState(null);

    const handleLogout = async () => {
        if (isLoggingOut) {
            return;
        }

        setIsLoggingOut(true);
        setLogoutError(null);

        try {
            await logout();
        } catch {
            setLogoutError("Unable to log out. Please try again.");
        } finally {
            setIsLoggingOut(false);
        }
    };

    return (
        <SafeAreaView style={styles.safeArea} edges={["top", "bottom"]}>
            <View style={styles.container}>
                <View style={styles.branding}>
                    <Text style={styles.wordmark} accessibilityRole="header">
                        AUREN
                    </Text>
                    <Text style={styles.tagline}>An intelligent presence.</Text>
                </View>

                <View style={styles.identityCard}>
                    <Text style={styles.signedInLabel}>Signed in as</Text>
                    {user ? <Text style={styles.username}>{user.username}</Text> : null}
                    {user && user.email ? <Text style={styles.email}>{user.email}</Text> : null}
                </View>

                {logoutError ? (
                    <View style={styles.errorBox} accessibilityLiveRegion="polite" accessibilityRole="alert">
                        <Text style={styles.errorText}>{logoutError}</Text>
                    </View>
                ) : null}

                <Pressable
                    onPress={handleLogout}
                    disabled={isLoggingOut}
                    accessibilityRole="button"
                    accessibilityLabel={isLoggingOut ? "Logging out" : "Log out"}
                    accessibilityState={{ disabled: isLoggingOut, busy: isLoggingOut }}
                    style={({ pressed }) => [
                        styles.logoutButton,
                        isLoggingOut ? styles.buttonDisabled : null,
                        pressed && !isLoggingOut ? styles.logoutButtonPressed : null,
                    ]}
                >
                    <Text style={styles.logoutButtonLabel}>{isLoggingOut ? "Logging out..." : "Log out"}</Text>
                </Pressable>
            </View>
        </SafeAreaView>
    );
}

const styles = StyleSheet.create({
    safeArea: {
        flex: 1,
        backgroundColor: colors.background,
    },
    container: {
        flex: 1,
        justifyContent: "center",
        paddingHorizontal: spacing["2xl"],
    },
    branding: {
        alignItems: "center",
        marginBottom: spacing["3xl"],
    },
    wordmark: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize["3xl"],
        fontWeight: typography.fontWeight.bold,
        letterSpacing: 2,
        lineHeight: lineHeightFor(typography.fontSize["3xl"], typography.lineHeight.tight),
    },
    tagline: {
        marginTop: spacing.xs,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    identityCard: {
        backgroundColor: colors.surface,
        borderColor: colors.border,
        borderRadius: radii.lg,
        borderWidth: 1,
        marginBottom: spacing["2xl"],
        padding: spacing["2xl"],
    },
    signedInLabel: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
        textTransform: "uppercase",
    },
    username: {
        marginTop: spacing.sm,
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xl,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.xl, typography.lineHeight.tight),
    },
    email: {
        marginTop: spacing.xs,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    errorBox: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.borderStrong,
        borderRadius: radii.sm,
        borderWidth: 1,
        marginBottom: spacing.lg,
        paddingHorizontal: spacing.md,
        paddingVertical: spacing.md,
    },
    errorText: {
        color: colors.stateError,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    logoutButton: {
        alignItems: "center",
        backgroundColor: colors.surfaceTertiary,
        borderColor: colors.borderStrong,
        borderRadius: radii.md,
        borderWidth: 1,
        justifyContent: "center",
        minHeight: 48,
        paddingHorizontal: spacing.lg,
        paddingVertical: spacing.md,
    },
    logoutButtonPressed: {
        backgroundColor: colors.surfaceSecondary,
    },
    buttonDisabled: {
        opacity: opacity.disabled,
    },
    logoutButtonLabel: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
});
