import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { useRouter } from "expo-router";
import { AuthScreenLayout } from "../../components/AuthScreenLayout";
import { AuthTextField } from "../../components/AuthTextField";
import { useAuth } from "../../hooks/useAuth";
import { colors, lineHeightFor, opacity, radii, spacing, typography } from "../../constants/theme";

function getSafeErrorMessage(error, fallbackMessage) {
    if (error && error.name === "ApiError" && typeof error.message === "string" && error.message.trim().length > 0) {
        return error.message;
    }

    return fallbackMessage;
}

export default function RegisterScreen() {
    const { register, restoreError } = useAuth();
    const router = useRouter();
    const [username, setUsername] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [errorMessage, setErrorMessage] = useState(null);

    const displayedError = errorMessage || restoreError;

    const handleSubmit = async () => {
        if (isSubmitting) {
            return;
        }

        setErrorMessage(null);

        if (username.trim().length === 0) {
            setErrorMessage("Username is required.");
            return;
        }

        if (password.length === 0) {
            setErrorMessage("Password is required.");
            return;
        }

        if (confirmPassword.length === 0) {
            setErrorMessage("Confirm your password.");
            return;
        }

        if (password !== confirmPassword) {
            setErrorMessage("Passwords do not match.");
            return;
        }

        setIsSubmitting(true);

        try {
            await register({ username, email, password });
            setPassword("");
            setConfirmPassword("");
        } catch (error) {
            setErrorMessage(getSafeErrorMessage(error, "Unable to create your account. Please try again."));
        } finally {
            setIsSubmitting(false);
        }
    };

    const handleSignIn = () => {
        router.replace("/(auth)/login");
    };

    return (
        <AuthScreenLayout
            title="Create account"
            subtitle="Set up your AUREN identity."
            footer={
                <Pressable
                    onPress={handleSignIn}
                    accessibilityRole="link"
                    accessibilityLabel="Already have an account? Sign in"
                    style={({ pressed }) => [styles.textButton, pressed ? styles.textButtonPressed : null]}
                >
                    <Text style={styles.textButtonLabel}>Already have an account? Sign in</Text>
                </Pressable>
            }
        >
            {displayedError ? (
                <View style={styles.errorBox} accessibilityLiveRegion="polite" accessibilityRole="alert">
                    <Text style={styles.errorText}>{displayedError}</Text>
                </View>
            ) : null}

            <AuthTextField
                label="Username"
                value={username}
                onChangeText={setUsername}
                placeholder="Choose a username"
                autoCapitalize="none"
                autoCorrect={false}
                autoComplete="username"
                editable={!isSubmitting}
                returnKeyType="next"
            />

            <AuthTextField
                label="Email (optional)"
                value={email}
                onChangeText={setEmail}
                placeholder="you@example.com"
                keyboardType="email-address"
                autoCapitalize="none"
                autoCorrect={false}
                autoComplete="email"
                editable={!isSubmitting}
                returnKeyType="next"
            />

            <AuthTextField
                label="Password"
                value={password}
                onChangeText={setPassword}
                placeholder="Create a password"
                secureTextEntry
                autoCapitalize="none"
                autoCorrect={false}
                autoComplete="new-password"
                editable={!isSubmitting}
                returnKeyType="next"
            />

            <AuthTextField
                label="Confirm password"
                value={confirmPassword}
                onChangeText={setConfirmPassword}
                placeholder="Confirm your password"
                secureTextEntry
                autoCapitalize="none"
                autoCorrect={false}
                autoComplete="new-password"
                editable={!isSubmitting}
                returnKeyType="done"
                onSubmitEditing={handleSubmit}
            />

            <Pressable
                onPress={handleSubmit}
                disabled={isSubmitting}
                accessibilityRole="button"
                accessibilityLabel={isSubmitting ? "Creating account" : "Create account"}
                accessibilityState={{ disabled: isSubmitting, busy: isSubmitting }}
                style={({ pressed }) => [
                    styles.primaryButton,
                    isSubmitting ? styles.buttonDisabled : null,
                    pressed && !isSubmitting ? styles.primaryButtonPressed : null,
                ]}
            >
                <Text style={styles.primaryButtonLabel}>{isSubmitting ? "Creating account..." : "Create account"}</Text>
            </Pressable>
        </AuthScreenLayout>
    );
}

const styles = StyleSheet.create({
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
    primaryButton: {
        alignItems: "center",
        backgroundColor: colors.accent,
        borderRadius: radii.md,
        justifyContent: "center",
        minHeight: 48,
        paddingHorizontal: spacing.lg,
        paddingVertical: spacing.md,
    },
    primaryButtonPressed: {
        backgroundColor: colors.accentPressed,
    },
    buttonDisabled: {
        opacity: opacity.disabled,
    },
    primaryButtonLabel: {
        color: colors.accentForeground,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
    textButton: {
        justifyContent: "center",
        minHeight: 44,
        paddingHorizontal: spacing.md,
        paddingVertical: spacing.sm,
    },
    textButtonPressed: {
        opacity: opacity.muted,
    },
    textButtonLabel: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
        textDecorationLine: "underline",
    },
});
