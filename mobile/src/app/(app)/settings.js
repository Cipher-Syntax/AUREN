import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { ActionButton } from "../../components/ActionButton";
import { ScreenHeader } from "../../components/ScreenHeader";
import { ScreenLayout } from "../../components/ScreenLayout";
import { SurfaceCard } from "../../components/SurfaceCard";
import { colors, lineHeightFor, radii, spacing, typography } from "../../constants/theme";
import { useAuth } from "../../hooks/useAuth";

export default function SettingsScreen() {
    const { user, logout } = useAuth();
    const [isLoggingOut, setIsLoggingOut] = useState(false);
    const [logoutError, setLogoutError] = useState(null);
    const email = user && typeof user.email === "string" ? user.email.trim() : "";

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
        <ScreenLayout>
            <ScreenHeader title="Settings" subtitle="Account and application controls." />

            <SurfaceCard style={styles.accountCard}>
                <Text style={styles.sectionTitle} accessibilityRole="header">
                    Account
                </Text>
                <View style={styles.field}>
                    <Text style={styles.fieldLabel}>Username</Text>
                    {user ? <Text style={styles.fieldValue}>{user.username}</Text> : null}
                </View>
                {email.length > 0 ? (
                    <View style={styles.field}>
                        <Text style={styles.fieldLabel}>Email</Text>
                        <Text style={styles.fieldValue}>{email}</Text>
                    </View>
                ) : null}
            </SurfaceCard>

            {logoutError ? (
                <View style={styles.errorBox} accessibilityLiveRegion="polite" accessibilityRole="alert">
                    <Text style={styles.errorText}>{logoutError}</Text>
                </View>
            ) : null}

            <ActionButton
                label="Log out"
                busyLabel="Logging out..."
                variant="secondary"
                busy={isLoggingOut}
                onPress={handleLogout}
                accessibilityLabel={isLoggingOut ? "Logging out" : "Log out"}
                style={styles.logoutButton}
            />
        </ScreenLayout>
    );
}

const styles = StyleSheet.create({
    accountCard: {
        marginBottom: spacing.xl,
    },
    sectionTitle: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.lg,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.lg, typography.lineHeight.tight),
    },
    field: {
        marginTop: spacing.lg,
    },
    fieldLabel: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
        textTransform: "uppercase",
    },
    fieldValue: {
        marginTop: spacing.xs,
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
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
        width: "100%",
    },
});
