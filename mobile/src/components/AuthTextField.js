import { useState } from "react";
import { SymbolView } from "expo-symbols";
import { Pressable, StyleSheet, Text, TextInput, View } from "react-native";
import { colors, lineHeightFor, opacity, radii, spacing, typography } from "../constants/theme";

function getVisibilityToggleLabel(label, isVisible) {
    return `${isVisible ? "Hide" : "Show"} ${label.toLowerCase()}`;
}

function getVisibilityToggleIcon(isVisible) {
    if (isVisible) {
        return { ios: "eye.slash", android: "visibility_off", web: "visibility_off" };
    }

    return { ios: "eye", android: "visibility", web: "visibility" };
}

function getVisibilityToggleTint(editable, isVisible) {
    if (!editable) {
        return colors.iconDisabled;
    }

    return isVisible ? colors.iconPrimary : colors.iconSecondary;
}

export function AuthTextField({
    label,
    value,
    onChangeText,
    secureTextEntry = false,
    autoCapitalize = "none",
    autoCorrect = false,
    keyboardType = "default",
    autoComplete,
    editable = true,
    placeholder,
    error,
    returnKeyType,
    onSubmitEditing,
}) {
    const [isFocused, setIsFocused] = useState(false);
    const [isPasswordVisible, setIsPasswordVisible] = useState(false);
    const isPasswordField = secureTextEntry;

    return (
        <View style={styles.field}>
            <Text style={[styles.label, !editable && styles.labelDisabled]}>{label}</Text>
            <View style={styles.inputContainer}>
                <TextInput
                    style={[
                        styles.input,
                        isPasswordField ? styles.inputWithToggle : null,
                        isFocused && editable ? styles.inputFocused : null,
                        !editable ? styles.inputDisabled : null,
                    ]}
                    value={value}
                    onChangeText={onChangeText}
                    secureTextEntry={isPasswordField && !isPasswordVisible}
                    autoCapitalize={autoCapitalize}
                    autoCorrect={autoCorrect}
                    keyboardType={keyboardType}
                    autoComplete={autoComplete}
                    editable={editable}
                    placeholder={placeholder}
                    placeholderTextColor={editable ? colors.textTertiary : colors.textDisabled}
                    accessibilityLabel={label}
                    accessibilityState={{ disabled: !editable }}
                    accessibilityHint={error || undefined}
                    selectionColor={colors.selection}
                    onFocus={() => setIsFocused(true)}
                    onBlur={() => setIsFocused(false)}
                    returnKeyType={returnKeyType}
                    onSubmitEditing={onSubmitEditing}
                />
                {isPasswordField ? (
                    <Pressable
                        onPress={() => setIsPasswordVisible((visible) => !visible)}
                        disabled={!editable}
                        accessibilityRole="button"
                        accessibilityLabel={getVisibilityToggleLabel(label, isPasswordVisible)}
                        accessibilityState={{ disabled: !editable }}
                        style={({ pressed }) => [
                            styles.toggleButton,
                            pressed && editable ? styles.toggleButtonPressed : null,
                        ]}
                    >
                        <SymbolView
                            name={getVisibilityToggleIcon(isPasswordVisible)}
                            size={20}
                            tintColor={getVisibilityToggleTint(editable, isPasswordVisible)}
                            accessible={false}
                            pointerEvents="none"
                        />
                    </Pressable>
                ) : null}
            </View>
            {error ? (
                <Text style={styles.error} accessibilityLiveRegion="polite">
                    {error}
                </Text>
            ) : null}
        </View>
    );
}

const styles = StyleSheet.create({
    field: {
        marginBottom: spacing.lg,
    },
    label: {
        marginBottom: spacing.sm,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    labelDisabled: {
        color: colors.textDisabled,
    },
    inputContainer: {
        position: "relative",
    },
    input: {
        backgroundColor: colors.surfaceTertiary,
        borderColor: colors.border,
        borderRadius: radii.sm,
        borderWidth: 1,
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.regular,
        minHeight: 48,
        paddingHorizontal: spacing.md,
        paddingVertical: spacing.md,
    },
    inputWithToggle: {
        paddingRight: spacing["5xl"],
    },
    inputFocused: {
        borderColor: colors.focusRing,
    },
    inputDisabled: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.border,
        color: colors.textDisabled,
    },
    toggleButton: {
        alignItems: "center",
        bottom: 0,
        justifyContent: "center",
        position: "absolute",
        right: 0,
        top: 0,
        width: spacing["5xl"],
    },
    toggleButtonPressed: {
        opacity: opacity.muted,
    },
    error: {
        marginTop: spacing.xs,
        color: colors.stateError,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
    },
});
