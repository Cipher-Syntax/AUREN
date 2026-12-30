import { SymbolView } from "expo-symbols";
import { StyleSheet, Text, View } from "react-native";
import { getCapabilityExecutionModeLabel } from "../constants/device";
import { colors, lineHeightFor, radii, spacing, typography } from "../constants/theme";
import { SurfaceCard } from "./SurfaceCard";

const SUPPORTED_ICON = { ios: "checkmark.circle", android: "check_circle", web: "check_circle" };
const UNSUPPORTED_ICON = { ios: "xmark.circle", android: "cancel", web: "cancel" };

function isPlainObject(value) {
    if (value === null || typeof value !== "object" || Array.isArray(value)) {
        return false;
    }

    const prototype = Object.getPrototypeOf(value);

    return prototype === Object.prototype || prototype === null;
}

function formatDetails(details) {
    if (!isPlainObject(details) || Object.keys(details).length === 0) {
        return null;
    }

    try {
        return JSON.stringify(details, null, 2);
    } catch {
        return null;
    }
}

export function CapabilityItem({ capability }) {
    const isSupported = capability && capability.supported === true;
    const action = capability && typeof capability.action === "string" ? capability.action : "Unknown action";
    const executionModeLabel = getCapabilityExecutionModeLabel(capability && capability.execution_mode);
    const detailsText = formatDetails(capability && capability.details);

    return (
        <SurfaceCard style={styles.card}>
            <Text style={styles.action}>{action}</Text>

            <View style={styles.statusRow}>
                <View style={styles.statusIcon}>
                    <SymbolView
                        name={isSupported ? SUPPORTED_ICON : UNSUPPORTED_ICON}
                        size={18}
                        tintColor={isSupported ? colors.stateActive : colors.iconSecondary}
                        accessible={false}
                        pointerEvents="none"
                        style={styles.icon}
                    />
                </View>
                <Text style={isSupported ? styles.supportedLabel : styles.unsupportedLabel}>
                    {isSupported ? "Supported" : "Unsupported"}
                </Text>
            </View>

            <View style={styles.metaRow}>
                <Text style={styles.metaLabel}>Execution mode</Text>
                <Text style={styles.metaValue}>{executionModeLabel}</Text>
            </View>

            {detailsText ? (
                <View style={styles.detailsSection}>
                    <Text style={styles.metaLabel}>Details</Text>
                    <View style={styles.detailsBox}>
                        <Text style={styles.detailsText}>{detailsText}</Text>
                    </View>
                </View>
            ) : (
                <Text style={styles.noDetails}>No additional details.</Text>
            )}
        </SurfaceCard>
    );
}

const styles = StyleSheet.create({
    card: {
        marginBottom: spacing.lg,
    },
    action: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.mono,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    statusRow: {
        alignItems: "center",
        flexDirection: "row",
        marginTop: spacing.sm,
    },
    statusIcon: {
        alignItems: "center",
        justifyContent: "center",
        marginRight: spacing.xs,
    },
    icon: {
        alignItems: "center",
        justifyContent: "center",
    },
    supportedLabel: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    unsupportedLabel: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    metaRow: {
        alignItems: "center",
        flexDirection: "row",
        marginTop: spacing.sm,
    },
    metaLabel: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
        textTransform: "uppercase",
    },
    metaValue: {
        marginLeft: spacing.sm,
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    detailsSection: {
        marginTop: spacing.lg,
    },
    detailsBox: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.border,
        borderRadius: radii.sm,
        borderWidth: 1,
        marginTop: spacing.xs,
        padding: spacing.md,
    },
    detailsText: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.mono,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
    },
    noDetails: {
        marginTop: spacing.sm,
        color: colors.textTertiary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
    },
});
