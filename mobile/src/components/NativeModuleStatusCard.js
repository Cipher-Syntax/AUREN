import { SymbolView } from "expo-symbols";
import { StyleSheet, Text, View } from "react-native";
import { colors, lineHeightFor, radii, spacing, typography } from "../constants/theme";
import { ActionButton } from "./ActionButton";
import { SurfaceCard } from "./SurfaceCard";

const KNOWN_STATUSES = new Set(["checking", "available", "unavailable", "error"]);

const STATUS_DISPLAY = {
    checking: {
        description: "Loading native module information.",
        icon: { ios: "arrow.clockwise", android: "sync", web: "sync" },
        label: "Checking native module",
        tintColor: colors.iconSecondary,
    },
    available: {
        description: null,
        icon: { ios: "checkmark.circle", android: "check_circle", web: "check_circle" },
        label: "Native module available",
        tintColor: colors.stateActive,
    },
    unavailable: {
        description:
            "The AUREN native module is not included in this build. Use an Android development build to test native features.",
        icon: { ios: "xmark.circle", android: "cancel", web: "cancel" },
        label: "Native module unavailable",
        tintColor: colors.iconSecondary,
    },
    error: {
        description: "Unable to read native module information. Please try again.",
        icon: { ios: "questionmark.circle", android: "info", web: "info" },
        label: "Unable to load native module",
        tintColor: colors.iconSecondary,
    },
};

function getDisplayText(value) {
    return typeof value === "string" && value.trim().length > 0 ? value : "Not available";
}

export function NativeModuleStatusCard({
    status,
    moduleInfo,
    isPinging,
    pingResult,
    pingError,
    onRetry,
    onPing,
    style,
}) {
    const resolvedStatus = KNOWN_STATUSES.has(status) ? status : "checking";
    const display = STATUS_DISPLAY[resolvedStatus];
    const safeModuleInfo = moduleInfo && typeof moduleInfo === "object" ? moduleInfo : {};
    const safePingResult =
        pingResult &&
        typeof pingResult === "object" &&
        typeof pingResult.message === "string" &&
        typeof pingResult.respondedBy === "string"
            ? pingResult
            : null;

    return (
        <SurfaceCard style={style}>
            <Text style={styles.heading} accessibilityRole="header">
                Native module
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
                    {display.description ? <Text style={styles.description}>{display.description}</Text> : null}
                </View>
            </View>

            {resolvedStatus === "error" ? (
                <ActionButton
                    label="Retry"
                    variant="secondary"
                    onPress={onRetry}
                    accessibilityLabel="Retry loading native module information"
                    style={styles.actionButton}
                />
            ) : null}

            {resolvedStatus === "available" ? (
                <View style={styles.availableContent}>
                    <View style={styles.details}>
                        <Text style={styles.detailLine}>
                            <Text style={styles.detailLabel}>Name: </Text>
                            <Text style={styles.detailValue}>{getDisplayText(safeModuleInfo.name)}</Text>
                        </Text>
                        <Text style={styles.detailLine}>
                            <Text style={styles.detailLabel}>Package: </Text>
                            <Text style={styles.detailValue}>{getDisplayText(safeModuleInfo.modulePackage)}</Text>
                        </Text>
                        <Text style={styles.detailLine}>
                            <Text style={styles.detailLabel}>Version: </Text>
                            <Text style={styles.detailValue}>{getDisplayText(safeModuleInfo.version)}</Text>
                        </Text>
                        <Text style={styles.detailLine}>
                            <Text style={styles.detailLabel}>Platform: </Text>
                            <Text style={styles.detailValue}>{getDisplayText(safeModuleInfo.platform)}</Text>
                        </Text>
                    </View>

                    <ActionButton
                        label="Test native module"
                        busyLabel="Testing native module..."
                        variant="secondary"
                        busy={Boolean(isPinging)}
                        disabled={Boolean(isPinging)}
                        onPress={onPing}
                        accessibilityLabel="Test native module"
                        style={styles.actionButton}
                    />

                    {safePingResult ? (
                        <Text style={styles.responseText} accessibilityLiveRegion="polite">
                            {`Response: "${safePingResult.message}" from ${safePingResult.respondedBy}`}
                        </Text>
                    ) : null}

                    {pingError === true ? (
                        <View
                            style={styles.pingErrorBox}
                            accessibilityRole="alert"
                            accessibilityLiveRegion="polite"
                        >
                            <Text style={styles.pingErrorText}>
                                Unable to reach the native module. Please try again.
                            </Text>
                        </View>
                    ) : null}
                </View>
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
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
        marginTop: spacing.xs,
    },
    availableContent: {
        marginTop: spacing.lg,
    },
    details: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.border,
        borderRadius: radii.md,
        borderWidth: 1,
        padding: spacing.md,
    },
    detailLine: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    detailLabel: {
        color: colors.textSecondary,
        fontWeight: typography.fontWeight.medium,
    },
    detailValue: {
        color: colors.textPrimary,
        fontWeight: typography.fontWeight.regular,
    },
    actionButton: {
        marginTop: spacing.lg,
    },
    responseText: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.border,
        borderRadius: radii.md,
        borderWidth: 1,
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
        marginTop: spacing.lg,
        padding: spacing.md,
    },
    pingErrorBox: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.borderStrong,
        borderRadius: radii.md,
        borderWidth: 1,
        marginTop: spacing.md,
        padding: spacing.md,
    },
    pingErrorText: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
});
