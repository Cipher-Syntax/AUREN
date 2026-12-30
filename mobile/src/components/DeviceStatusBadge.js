import { SymbolView } from "expo-symbols";
import { StyleSheet, Text, View } from "react-native";
import { getDeviceStatusLabel, isDeviceStatus } from "../constants/device";
import { colors, lineHeightFor, radii, spacing, typography } from "../constants/theme";

const STATUS_DISPLAY = {
    active: {
        icon: { ios: "checkmark.circle.fill", android: "check_circle", web: "check_circle" },
        tintColor: colors.stateActive,
        textStyle: "primary",
    },
    inactive: {
        icon: { ios: "pause.circle.fill", android: "pause_circle", web: "pause_circle" },
        tintColor: colors.iconSecondary,
        textStyle: "secondary",
    },
    offline: {
        icon: { ios: "wifi.slash", android: "wifi_off", web: "wifi_off" },
        tintColor: colors.iconSecondary,
        textStyle: "secondary",
    },
    unknown: {
        icon: { ios: "questionmark.circle", android: "info", web: "info" },
        tintColor: colors.iconSecondary,
        textStyle: "secondary",
    },
};

export function DeviceStatusBadge({ status }) {
    const resolvedStatus = isDeviceStatus(status) ? status : "unknown";
    const display = STATUS_DISPLAY[resolvedStatus];
    const label = getDeviceStatusLabel(status);

    return (
        <View style={styles.badge}>
            <SymbolView
                name={display.icon}
                size={16}
                tintColor={display.tintColor}
                accessible={false}
                pointerEvents="none"
                style={styles.icon}
            />
            <Text style={[styles.label, display.textStyle === "primary" ? styles.primaryLabel : styles.secondaryLabel]}>
                {label}
            </Text>
        </View>
    );
}

const styles = StyleSheet.create({
    badge: {
        alignItems: "center",
        alignSelf: "flex-start",
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.border,
        borderRadius: radii.full,
        borderWidth: 1,
        flexDirection: "row",
        paddingHorizontal: spacing.sm,
        paddingVertical: spacing.xs,
    },
    icon: {
        alignItems: "center",
        justifyContent: "center",
        marginRight: spacing.xs,
    },
    label: {
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.tight),
    },
    primaryLabel: {
        color: colors.textPrimary,
    },
    secondaryLabel: {
        color: colors.textSecondary,
    },
});
