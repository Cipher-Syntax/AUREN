import { SymbolView } from "expo-symbols";
import { StyleSheet, Text, View } from "react-native";
import { colors, lineHeightFor, radii, spacing, typography } from "../constants/theme";
import { ActionButton } from "./ActionButton";
import { SurfaceCard } from "./SurfaceCard";

const CONNECTION_DISPLAY = {
    checking: {
        description: "Contacting the AUREN backend.",
        icon: { ios: "arrow.clockwise", android: "sync", web: "sync" },
        label: "Checking connection",
        tintColor: colors.iconSecondary,
    },
    connected: {
        description: "The AUREN backend is reachable.",
        icon: { ios: "wifi", android: "wifi", web: "wifi" },
        label: "Connected",
        tintColor: colors.stateActive,
    },
    offline: {
        description: "Unable to reach the AUREN backend. Check your connection and try again.",
        icon: { ios: "wifi.slash", android: "wifi_off", web: "wifi_off" },
        label: "Offline",
        tintColor: colors.iconSecondary,
    },
};

export function ConnectionStatusCard({ status, onRetry }) {
    const resolvedStatus = CONNECTION_DISPLAY[status] ? status : "checking";
    const display = CONNECTION_DISPLAY[resolvedStatus];

    return (
        <SurfaceCard>
            <Text style={styles.heading} accessibilityRole="header">
                Connection
            </Text>
            <View style={styles.statusRow}>
                <View style={[styles.iconContainer, { borderColor: display.tintColor }]}>
                    <SymbolView
                        name={display.icon}
                        size={24}
                        tintColor={display.tintColor}
                        accessible={false}
                        pointerEvents="none"
                        style={styles.icon}
                    />
                </View>
                <View style={styles.statusText} accessibilityLiveRegion="polite">
                    <Text style={styles.statusLabel}>{display.label}</Text>
                    <Text style={styles.description}>{display.description}</Text>
                </View>
            </View>
            {resolvedStatus === "offline" ? (
                <ActionButton
                    label="Retry"
                    variant="secondary"
                    onPress={onRetry}
                    accessibilityLabel="Retry connection check"
                    style={styles.retryButton}
                />
            ) : null}
        </SurfaceCard>
    );
}

const styles = StyleSheet.create({
    heading: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.lg,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.lg, typography.lineHeight.tight),
        marginBottom: spacing.lg,
    },
    statusRow: {
        alignItems: "center",
        flexDirection: "row",
    },
    iconContainer: {
        alignItems: "center",
        backgroundColor: colors.surfaceSecondary,
        borderRadius: radii.full,
        borderWidth: 1,
        height: 48,
        justifyContent: "center",
        marginRight: spacing.md,
        width: 48,
    },
    icon: {
        alignItems: "center",
        justifyContent: "center",
    },
    statusText: {
        flex: 1,
    },
    statusLabel: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.tight),
    },
    description: {
        marginTop: spacing.xs,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    retryButton: {
        marginTop: spacing.xl,
    },
});
