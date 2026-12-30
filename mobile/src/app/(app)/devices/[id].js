import { useEffect, useRef, useState } from "react";
import { useLocalSearchParams, useRouter } from "expo-router";
import { StyleSheet, Text, View } from "react-native";
import { ActionButton } from "../../../components/ActionButton";
import { AuthTextField } from "../../../components/AuthTextField";
import { CapabilityItem } from "../../../components/CapabilityItem";
import { DeviceStatusBadge } from "../../../components/DeviceStatusBadge";
import { ScreenBackButton } from "../../../components/ScreenBackButton";
import { ScreenHeader } from "../../../components/ScreenHeader";
import { ScreenLayout } from "../../../components/ScreenLayout";
import { SurfaceCard } from "../../../components/SurfaceCard";
import { DEVICE_FIELD_LIMITS, getDeviceStatusLabel } from "../../../constants/device";
import { colors, lineHeightFor, radii, spacing, typography } from "../../../constants/theme";
import { useDeviceDetails } from "../../../hooks/useDeviceDetails";

function parseDeviceId(value) {
    if (typeof value !== "string" || !/^[1-9]\d*$/.test(value)) {
        return null;
    }

    const parsed = Number(value);

    return Number.isSafeInteger(parsed) && parsed > 0 ? parsed : null;
}

function formatOptionalValue(value) {
    return typeof value === "string" && value.trim().length > 0 ? value.trim() : "Not provided";
}

function formatTimestamp(value) {
    if (typeof value !== "string" || value.trim().length === 0) {
        return "Not available";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Not available";
    }

    try {
        return date.toLocaleString();
    } catch {
        return "Not available";
    }
}

function getMetadataFormValues(device) {
    return {
        name: typeof device.name === "string" ? device.name : "",
        manufacturer: typeof device.manufacturer === "string" ? device.manufacturer : "",
        model: typeof device.model === "string" ? device.model : "",
        android_version: typeof device.android_version === "string" ? device.android_version : "",
        app_version: typeof device.app_version === "string" ? device.app_version : "",
    };
}

function validateMetadataForm(values) {
    const errors = {};
    const name = values.name.trim();
    const manufacturer = values.manufacturer.trim();
    const model = values.model.trim();
    const androidVersion = values.android_version.trim();
    const appVersion = values.app_version.trim();

    if (name.length === 0) {
        errors.name = "Name is required.";
    } else if (name.length > DEVICE_FIELD_LIMITS.name) {
        errors.name = `Name must be ${DEVICE_FIELD_LIMITS.name} characters or fewer.`;
    }

    if (manufacturer.length > DEVICE_FIELD_LIMITS.manufacturer) {
        errors.manufacturer = `Manufacturer must be ${DEVICE_FIELD_LIMITS.manufacturer} characters or fewer.`;
    }

    if (model.length > DEVICE_FIELD_LIMITS.model) {
        errors.model = `Model must be ${DEVICE_FIELD_LIMITS.model} characters or fewer.`;
    }

    if (androidVersion.length > DEVICE_FIELD_LIMITS.android_version) {
        errors.android_version = `Android version must be ${DEVICE_FIELD_LIMITS.android_version} characters or fewer.`;
    }

    if (appVersion.length > DEVICE_FIELD_LIMITS.app_version) {
        errors.app_version = `App version must be ${DEVICE_FIELD_LIMITS.app_version} characters or fewer.`;
    }

    return {
        errors,
        payload: {
            name,
            manufacturer,
            model,
            android_version: androidVersion,
            app_version: appVersion,
        },
    };
}

function getUpdateErrorMessage(error) {
    if (error && error.name === "ApiError" && typeof error.message === "string" && error.message.trim().length > 0) {
        return error.message;
    }

    return "Unable to update device. Please try again.";
}

function DeviceInfoField({ label, value, monospace = false }) {
    return (
        <View style={styles.infoField}>
            <Text style={styles.infoLabel}>{label}</Text>
            <Text style={[styles.infoValue, monospace ? styles.monoValue : null]}>{value}</Text>
        </View>
    );
}

function DeviceDetailsContent({ device, capabilities, isRefreshing, refreshError, refresh, updateMetadata }) {
    const [isEditing, setIsEditing] = useState(false);
    const [editValues, setEditValues] = useState(() => getMetadataFormValues(device));
    const [editErrors, setEditErrors] = useState({});
    const [saveError, setSaveError] = useState(null);
    const [isSaving, setIsSaving] = useState(false);
    const saveGuardRef = useRef(false);
    const isMountedRef = useRef(true);

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
        };
    }, []);

    const handleStartEditing = () => {
        setEditValues(getMetadataFormValues(device));
        setEditErrors({});
        setSaveError(null);
        setIsEditing(true);
    };

    const handleCancelEditing = () => {
        if (isSaving) {
            return;
        }

        setEditValues(getMetadataFormValues(device));
        setEditErrors({});
        setSaveError(null);
        setIsEditing(false);
    };

    const handleSaveChanges = async () => {
        if (saveGuardRef.current) {
            return;
        }

        setSaveError(null);

        const { errors, payload } = validateMetadataForm(editValues);

        setEditErrors(errors);

        if (Object.keys(errors).length > 0) {
            return;
        }

        saveGuardRef.current = true;

        if (isMountedRef.current) {
            setIsSaving(true);
        }

        try {
            const updatedDevice = await updateMetadata(payload);

            if (isMountedRef.current) {
                setEditValues(getMetadataFormValues(updatedDevice));
                setEditErrors({});
                setSaveError(null);
                setIsEditing(false);
            }
        } catch (error) {
            if (isMountedRef.current) {
                setSaveError(getUpdateErrorMessage(error));
            }
        } finally {
            saveGuardRef.current = false;

            if (isMountedRef.current) {
                setIsSaving(false);
            }
        }
    };

    return (
        <>
            <View style={styles.actionRow}>
                {isEditing ? (
                    <>
                        <ActionButton
                            label="Save changes"
                            busyLabel="Saving..."
                            busy={isSaving}
                            disabled={isSaving}
                            onPress={handleSaveChanges}
                            style={styles.actionButton}
                        />
                        <ActionButton
                            label="Cancel"
                            variant="secondary"
                            disabled={isSaving}
                            onPress={handleCancelEditing}
                            style={styles.actionButton}
                        />
                    </>
                ) : (
                    <>
                        <ActionButton
                            label="Refresh"
                            busyLabel="Refreshing..."
                            variant="secondary"
                            busy={isRefreshing}
                            onPress={refresh}
                            style={styles.actionButton}
                        />
                        <ActionButton
                            label="Edit device"
                            onPress={handleStartEditing}
                            style={styles.actionButton}
                        />
                    </>
                )}
            </View>

            {saveError ? (
                <View style={styles.errorBox} accessibilityRole="alert" accessibilityLiveRegion="polite">
                    <Text style={styles.errorText}>{saveError}</Text>
                </View>
            ) : null}

            <SurfaceCard style={styles.infoCard}>
                <View style={styles.infoHeader}>
                    <Text style={styles.deviceName} accessibilityRole="header">
                        {device.name}
                    </Text>
                    <View style={styles.badgeRow}>
                        <DeviceStatusBadge status={device.status} />
                    </View>
                </View>

                <DeviceInfoField label="Device identifier" value={device.device_identifier} monospace />

                {isEditing ? (
                    <>
                        <AuthTextField
                            label="Name"
                            value={editValues.name}
                            onChangeText={(value) => setEditValues((current) => ({ ...current, name: value }))}
                            autoCapitalize="words"
                            editable={!isSaving}
                            error={editErrors.name}
                        />
                        <AuthTextField
                            label="Manufacturer"
                            value={editValues.manufacturer}
                            onChangeText={(value) =>
                                setEditValues((current) => ({ ...current, manufacturer: value }))
                            }
                            autoCapitalize="words"
                            editable={!isSaving}
                            error={editErrors.manufacturer}
                        />
                        <AuthTextField
                            label="Model"
                            value={editValues.model}
                            onChangeText={(value) => setEditValues((current) => ({ ...current, model: value }))}
                            autoCapitalize="words"
                            editable={!isSaving}
                            error={editErrors.model}
                        />
                        <AuthTextField
                            label="Android version"
                            value={editValues.android_version}
                            onChangeText={(value) =>
                                setEditValues((current) => ({ ...current, android_version: value }))
                            }
                            editable={!isSaving}
                            error={editErrors.android_version}
                        />
                        <AuthTextField
                            label="App version"
                            value={editValues.app_version}
                            onChangeText={(value) =>
                                setEditValues((current) => ({ ...current, app_version: value }))
                            }
                            editable={!isSaving}
                            error={editErrors.app_version}
                        />
                    </>
                ) : (
                    <>
                        <DeviceInfoField label="Name" value={formatOptionalValue(device.name)} />
                        <DeviceInfoField
                            label="Manufacturer"
                            value={formatOptionalValue(device.manufacturer)}
                        />
                        <DeviceInfoField label="Model" value={formatOptionalValue(device.model)} />
                        <DeviceInfoField
                            label="Android version"
                            value={formatOptionalValue(device.android_version)}
                        />
                        <DeviceInfoField label="App version" value={formatOptionalValue(device.app_version)} />
                    </>
                )}

                <DeviceInfoField label="Status" value={getDeviceStatusLabel(device.status)} />
                <DeviceInfoField label="Last seen" value={formatTimestamp(device.last_seen_at)} />
                <DeviceInfoField label="Created" value={formatTimestamp(device.created_at)} />
                <DeviceInfoField label="Updated" value={formatTimestamp(device.updated_at)} />
            </SurfaceCard>

            <SurfaceCard style={styles.capabilitiesCard}>
                <Text style={styles.sectionTitle} accessibilityRole="header">
                    Capabilities
                </Text>

                {refreshError ? (
                    <View
                        style={styles.refreshNotice}
                        accessibilityRole="alert"
                        accessibilityLiveRegion="polite"
                    >
                        <Text style={styles.refreshNoticeText}>
                            Unable to refresh device details. Check your connection and try again.
                        </Text>
                    </View>
                ) : null}

                {capabilities.length === 0 ? (
                    <View style={styles.emptyCapabilities}>
                        <Text style={styles.emptyTitle}>No capabilities reported yet.</Text>
                        <Text style={styles.emptyText}>
                            Capabilities reported by this device will appear here.
                        </Text>
                    </View>
                ) : (
                    capabilities.map((capability) => (
                        <CapabilityItem key={capability.action} capability={capability} />
                    ))
                )}

                <Text style={styles.readOnlyNote}>
                    Capabilities are read-only and reported by this device.
                </Text>
            </SurfaceCard>
        </>
    );
}

export default function DeviceDetailsScreen() {
    const params = useLocalSearchParams();
    const router = useRouter();
    const deviceId = parseDeviceId(params.id);
    const { device, capabilities, status, isRefreshing, refreshError, refresh, updateMetadata } =
        useDeviceDetails(deviceId);

    const handleBack = () => {
        if (router.canGoBack()) {
            router.back();
        } else {
            router.replace("/(app)/devices");
        }
    };

    const handleBackToList = () => {
        router.replace("/(app)/devices");
    };

    return (
        <ScreenLayout>
            <ScreenBackButton label="Devices" onPress={handleBack} />
            <ScreenHeader
                title="Device details"
                subtitle="View device information and reported capabilities."
            />

            {status === "loading" ? (
                <SurfaceCard>
                    <Text style={styles.stateText} accessibilityLiveRegion="polite">
                        Loading device details...
                    </Text>
                </SurfaceCard>
            ) : null}

            {status === "not_found" ? (
                <SurfaceCard>
                    <Text style={styles.emptyTitle} accessibilityRole="header">
                        Device not found.
                    </Text>
                    <Text style={styles.stateText}>
                        This device is not registered to your account or is no longer available.
                    </Text>
                    <ActionButton
                        label="Back to devices"
                        variant="secondary"
                        onPress={handleBackToList}
                        style={styles.stateButton}
                    />
                </SurfaceCard>
            ) : null}

            {status === "error" ? (
                <SurfaceCard>
                    <Text style={styles.errorText} accessibilityRole="alert" accessibilityLiveRegion="polite">
                        Unable to load device details. Check your connection and try again.
                    </Text>
                    <ActionButton
                        label="Retry"
                        variant="secondary"
                        onPress={refresh}
                        style={styles.stateButton}
                    />
                </SurfaceCard>
            ) : null}

            {status === "ready" && device ? (
                <DeviceDetailsContent
                    device={device}
                    capabilities={capabilities}
                    isRefreshing={isRefreshing}
                    refreshError={refreshError}
                    refresh={refresh}
                    updateMetadata={updateMetadata}
                />
            ) : null}
        </ScreenLayout>
    );
}

const styles = StyleSheet.create({
    stateText: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
    stateButton: {
        marginTop: spacing.lg,
    },
    errorText: {
        color: colors.stateError,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    errorBox: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.borderStrong,
        borderRadius: radii.sm,
        borderWidth: 1,
        marginBottom: spacing.xl,
        paddingHorizontal: spacing.md,
        paddingVertical: spacing.md,
    },
    actionRow: {
        flexDirection: "row",
        gap: spacing.md,
        marginBottom: spacing.xl,
    },
    actionButton: {
        flex: 1,
    },
    infoCard: {
        marginBottom: spacing.xl,
    },
    infoHeader: {
        marginBottom: spacing.xl,
    },
    deviceName: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize["2xl"],
        fontWeight: typography.fontWeight.bold,
        lineHeight: lineHeightFor(typography.fontSize["2xl"], typography.lineHeight.tight),
    },
    badgeRow: {
        marginTop: spacing.sm,
    },
    infoField: {
        marginBottom: spacing.lg,
    },
    infoLabel: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
        textTransform: "uppercase",
    },
    infoValue: {
        marginTop: spacing.xs,
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
    monoValue: {
        fontFamily: typography.fontFamily.mono,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
    },
    capabilitiesCard: {
        marginBottom: spacing.lg,
    },
    sectionTitle: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.lg,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.lg, typography.lineHeight.tight),
        marginBottom: spacing.lg,
    },
    refreshNotice: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.borderStrong,
        borderRadius: radii.sm,
        borderWidth: 1,
        marginBottom: spacing.lg,
        paddingHorizontal: spacing.md,
        paddingVertical: spacing.md,
    },
    refreshNoticeText: {
        color: colors.stateError,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    emptyCapabilities: {
        marginBottom: spacing.lg,
    },
    emptyTitle: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.tight),
    },
    emptyText: {
        marginTop: spacing.xs,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    readOnlyNote: {
        color: colors.textTertiary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
    },
});
