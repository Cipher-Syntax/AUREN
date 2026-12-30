import { useEffect, useRef, useState } from "react";
import { useRouter } from "expo-router";
import { StyleSheet, Text, View } from "react-native";
import { ActionButton } from "../../../components/ActionButton";
import { AuthTextField } from "../../../components/AuthTextField";
import { ScreenBackButton } from "../../../components/ScreenBackButton";
import { ScreenHeader } from "../../../components/ScreenHeader";
import { ScreenLayout } from "../../../components/ScreenLayout";
import { SurfaceCard } from "../../../components/SurfaceCard";
import { DEVICE_FIELD_LIMITS } from "../../../constants/device";
import { colors, lineHeightFor, radii, spacing, typography } from "../../../constants/theme";
import { useDeviceRegistration } from "../../../hooks/useDeviceRegistration";

function validateRegistrationForm(identifier, values) {
    const errors = {};
    const trimmedIdentifier = typeof identifier === "string" ? identifier.trim() : "";
    const name = values.name.trim();
    const manufacturer = values.manufacturer.trim();
    const model = values.model.trim();
    const androidVersion = values.android_version.trim();
    const appVersion = values.app_version.trim();

    if (trimmedIdentifier.length === 0 || trimmedIdentifier.length > DEVICE_FIELD_LIMITS.device_identifier) {
        errors.device_identifier = "Device identifier is unavailable. Please try again.";
    }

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
            device_identifier: trimmedIdentifier,
            name,
            manufacturer,
            model,
            android_version: androidVersion,
            app_version: appVersion,
        },
    };
}

function getRegistrationErrorMessage(error) {
    if (error && (error.code === "DEVICE_IDENTIFIER_CONFLICT" || error.status === 409)) {
        return "This device identifier is already registered to another account.";
    }

    if (error && error.name === "ApiError" && typeof error.message === "string" && error.message.trim().length > 0) {
        return error.message;
    }

    return "Unable to register device. Please try again.";
}

function DeviceRegistrationForm({ identifier, prefill, register }) {
    const router = useRouter();
    const [name, setName] = useState(prefill && typeof prefill.name === "string" ? prefill.name : "");
    const [manufacturer, setManufacturer] = useState(
        prefill && typeof prefill.manufacturer === "string" ? prefill.manufacturer : "",
    );
    const [model, setModel] = useState(prefill && typeof prefill.model === "string" ? prefill.model : "");
    const [androidVersion, setAndroidVersion] = useState(
        prefill && typeof prefill.android_version === "string" ? prefill.android_version : "",
    );
    const [appVersion, setAppVersion] = useState(
        prefill && typeof prefill.app_version === "string" ? prefill.app_version : "",
    );
    const [fieldErrors, setFieldErrors] = useState({});
    const [formError, setFormError] = useState(null);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const submitGuardRef = useRef(false);
    const isMountedRef = useRef(true);

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
        };
    }, []);

    const handleSubmit = async () => {
        if (submitGuardRef.current) {
            return;
        }

        setFormError(null);

        const { errors, payload } = validateRegistrationForm(identifier, {
            name,
            manufacturer,
            model,
            android_version: androidVersion,
            app_version: appVersion,
        });

        setFieldErrors(errors);

        if (Object.keys(errors).length > 0) {
            return;
        }

        submitGuardRef.current = true;

        if (isMountedRef.current) {
            setIsSubmitting(true);
        }

        try {
            const result = await register(payload);

            router.replace({
                pathname: "/(app)/devices/[id]",
                params: { id: String(result.device.id) },
            });
        } catch (error) {
            if (isMountedRef.current) {
                setFormError(getRegistrationErrorMessage(error));
            }
        } finally {
            submitGuardRef.current = false;

            if (isMountedRef.current) {
                setIsSubmitting(false);
            }
        }
    };

    return (
        <View>
            <AuthTextField
                label="Device identifier"
                value={identifier}
                editable={false}
                error={fieldErrors.device_identifier}
            />
            <Text style={styles.helperText}>Generated for this installation and cannot be edited.</Text>

            <AuthTextField
                label="Name"
                value={name}
                onChangeText={setName}
                autoCapitalize="words"
                editable={!isSubmitting}
                error={fieldErrors.name}
            />
            <AuthTextField
                label="Manufacturer"
                value={manufacturer}
                onChangeText={setManufacturer}
                autoCapitalize="words"
                editable={!isSubmitting}
                error={fieldErrors.manufacturer}
            />
            <AuthTextField
                label="Model"
                value={model}
                onChangeText={setModel}
                autoCapitalize="words"
                editable={!isSubmitting}
                error={fieldErrors.model}
            />
            <AuthTextField
                label="Android version"
                value={androidVersion}
                onChangeText={setAndroidVersion}
                editable={!isSubmitting}
                error={fieldErrors.android_version}
            />
            <AuthTextField
                label="App version"
                value={appVersion}
                onChangeText={setAppVersion}
                editable={!isSubmitting}
                error={fieldErrors.app_version}
            />

            {formError ? (
                <View style={styles.errorBox} accessibilityRole="alert" accessibilityLiveRegion="polite">
                    <Text style={styles.errorText}>{formError}</Text>
                </View>
            ) : null}

            <ActionButton
                label="Register device"
                busyLabel="Registering..."
                busy={isSubmitting}
                disabled={isSubmitting}
                onPress={handleSubmit}
                style={styles.submitButton}
            />
        </View>
    );
}

export default function RegisterDeviceScreen() {
    const router = useRouter();
    const { status, identifier, prefill, retry, register } = useDeviceRegistration();

    const handleBack = () => {
        if (router.canGoBack()) {
            router.back();
        } else {
            router.replace("/(app)/devices");
        }
    };

    return (
        <ScreenLayout>
            <ScreenBackButton label="Devices" onPress={handleBack} />
            <ScreenHeader
                title="Register device"
                subtitle="Review the detected details for this device before registering it with AUREN."
            />

            {status === "loading" ? (
                <SurfaceCard>
                    <Text style={styles.stateText} accessibilityLiveRegion="polite">
                        Preparing device registration...
                    </Text>
                </SurfaceCard>
            ) : null}

            {status === "error" ? (
                <SurfaceCard>
                    <Text style={styles.errorText} accessibilityRole="alert" accessibilityLiveRegion="polite">
                        Unable to prepare device registration. Please try again.
                    </Text>
                    <ActionButton
                        label="Retry"
                        variant="secondary"
                        onPress={retry}
                        style={styles.retryButton}
                    />
                </SurfaceCard>
            ) : null}

            {status === "ready" ? (
                <DeviceRegistrationForm
                    key={identifier}
                    identifier={identifier}
                    prefill={prefill}
                    register={register}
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
    helperText: {
        marginBottom: spacing.lg,
        marginTop: -spacing.sm,
        color: colors.textTertiary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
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
    submitButton: {
        width: "100%",
    },
});
