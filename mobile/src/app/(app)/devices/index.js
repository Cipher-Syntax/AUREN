import { useRouter } from "expo-router";
import { StyleSheet, Text } from "react-native";
import { ActionButton } from "../../../components/ActionButton";
import { DeviceCard } from "../../../components/DeviceCard";
import { ScreenHeader } from "../../../components/ScreenHeader";
import { ScreenLayout } from "../../../components/ScreenLayout";
import { SurfaceCard } from "../../../components/SurfaceCard";
import { colors, lineHeightFor, spacing, typography } from "../../../constants/theme";
import { useDevices } from "../../../hooks/useDevices";

export default function DevicesScreen() {
    const router = useRouter();
    const { devices, status, refresh } = useDevices();

    const handleRegisterDevice = () => {
        router.push("/(app)/devices/register");
    };

    const handleViewDevice = (deviceId) => {
        router.push(`/(app)/devices/${deviceId}`);
    };

    return (
        <ScreenLayout>
            <ScreenHeader
                eyebrow="AUREN"
                title="Devices"
                subtitle="View and manage your registered AUREN devices."
            />

            <ActionButton
                label="Register device"
                onPress={handleRegisterDevice}
                style={styles.registerButton}
            />

            {status === "loading" ? (
                <SurfaceCard>
                    <Text style={styles.stateText} accessibilityLiveRegion="polite">
                        Loading devices...
                    </Text>
                </SurfaceCard>
            ) : null}

            {status === "error" ? (
                <SurfaceCard>
                    <Text style={styles.errorText} accessibilityRole="alert" accessibilityLiveRegion="polite">
                        Unable to load devices. Check your connection and try again.
                    </Text>
                    <ActionButton
                        label="Retry"
                        variant="secondary"
                        onPress={refresh}
                        style={styles.retryButton}
                    />
                </SurfaceCard>
            ) : null}

            {status === "ready" && devices.length === 0 ? (
                <SurfaceCard>
                    <Text style={styles.emptyTitle} accessibilityRole="header">
                        No devices registered
                    </Text>
                    <Text style={styles.stateText}>Register this device to start managing it with AUREN.</Text>
                </SurfaceCard>
            ) : null}

            {status === "ready" && devices.length > 0
                ? devices.map((device) => (
                      <DeviceCard
                          key={device.id}
                          device={device}
                          onPress={() => handleViewDevice(device.id)}
                      />
                  ))
                : null}
        </ScreenLayout>
    );
}

const styles = StyleSheet.create({
    registerButton: {
        marginBottom: spacing.xl,
        width: "100%",
    },
    stateText: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
    errorText: {
        color: colors.stateError,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    retryButton: {
        marginTop: spacing.lg,
    },
    emptyTitle: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.lg,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.lg, typography.lineHeight.tight),
        marginBottom: spacing.sm,
    },
});
