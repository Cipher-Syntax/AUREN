import { SymbolView } from "expo-symbols";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { colors, lineHeightFor, opacity, radii, spacing, typography } from "../constants/theme";
import { DeviceStatusBadge } from "./DeviceStatusBadge";
import { SurfaceCard } from "./SurfaceCard";

const CHEVRON_ICON = {
    ios: "chevron.right",
    android: "chevron_right",
    web: "chevron_right",
};

function getMetadataSummary(device) {
    const parts = [];

    if (typeof device.manufacturer === "string" && device.manufacturer.trim().length > 0) {
        parts.push(device.manufacturer.trim());
    }

    if (typeof device.model === "string" && device.model.trim().length > 0) {
        parts.push(device.model.trim());
    }

    if (typeof device.android_version === "string" && device.android_version.trim().length > 0) {
        const version = device.android_version.trim();
        parts.push(/^android\b/i.test(version) ? version : `Android ${version}`);
    }

    return parts.length > 0 ? parts.join(" · ") : "No device metadata";
}

export function DeviceCard({ device, onPress }) {
    const handlePress = () => {
        if (typeof onPress === "function") {
            onPress();
        }
    };

    return (
        <Pressable
            onPress={handlePress}
            accessibilityRole="button"
            accessibilityLabel={`View details for ${device.name}`}
            accessibilityHint="Opens device details and capabilities"
            style={({ pressed }) => [styles.pressable, pressed ? styles.pressed : null]}
        >
            <SurfaceCard style={styles.card}>
                <View style={styles.row}>
                    <View style={styles.content}>
                        <Text style={styles.name}>{device.name}</Text>
                        <View style={styles.badgeRow}>
                            <DeviceStatusBadge status={device.status} />
                        </View>
                        <Text style={styles.metadata}>{getMetadataSummary(device)}</Text>
                        <Text style={styles.identifier} numberOfLines={1} ellipsizeMode="tail">
                            {device.device_identifier}
                        </Text>
                    </View>
                    <View style={styles.chevronContainer}>
                        <SymbolView
                            name={CHEVRON_ICON}
                            size={20}
                            tintColor={colors.iconSecondary}
                            accessible={false}
                            pointerEvents="none"
                            style={styles.icon}
                        />
                    </View>
                </View>
            </SurfaceCard>
        </Pressable>
    );
}

const styles = StyleSheet.create({
    pressable: {
        borderRadius: radii.lg,
        marginBottom: spacing.lg,
        minHeight: 48,
    },
    pressed: {
        opacity: opacity.muted,
    },
    card: {
        width: "100%",
    },
    row: {
        alignItems: "center",
        flexDirection: "row",
    },
    content: {
        flex: 1,
        minWidth: 0,
    },
    name: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.lg,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.lg, typography.lineHeight.tight),
    },
    badgeRow: {
        marginTop: spacing.sm,
    },
    metadata: {
        marginTop: spacing.sm,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    identifier: {
        marginTop: spacing.xs,
        color: colors.textTertiary,
        fontFamily: typography.fontFamily.mono,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
    },
    chevronContainer: {
        alignItems: "center",
        justifyContent: "center",
        marginLeft: spacing.md,
        minHeight: 48,
    },
    icon: {
        alignItems: "center",
        justifyContent: "center",
    },
});
