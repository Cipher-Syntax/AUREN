import { Pressable, StyleSheet, Text } from "react-native";
import { colors, lineHeightFor, opacity, radii, spacing, typography } from "../constants/theme";

function getVariantStyles(variant) {
    if (variant === "secondary") {
        return {
            button: styles.secondaryButton,
            pressed: styles.secondaryButtonPressed,
            label: styles.secondaryLabel,
        };
    }

    if (variant === "outline") {
        return {
            button: styles.outlineButton,
            pressed: styles.outlineButtonPressed,
            label: styles.outlineLabel,
        };
    }

    return {
        button: styles.primaryButton,
        pressed: styles.primaryButtonPressed,
        label: styles.primaryLabel,
    };
}

export function ActionButton({
    label,
    onPress,
    variant = "primary",
    disabled = false,
    busy = false,
    busyLabel,
    accessibilityLabel,
    accessibilityHint,
    style,
}) {
    const isDisabled = disabled || busy;
    const displayLabel = busy ? busyLabel || label : label;
    const variantStyles = getVariantStyles(variant);

    const handlePress = () => {
        if (!isDisabled && typeof onPress === "function") {
            onPress();
        }
    };

    return (
        <Pressable
            onPress={handlePress}
            disabled={isDisabled}
            accessibilityRole="button"
            accessibilityLabel={accessibilityLabel || displayLabel}
            accessibilityHint={accessibilityHint}
            accessibilityState={{ disabled: isDisabled, busy }}
            style={({ pressed }) => [
                styles.button,
                variantStyles.button,
                isDisabled ? styles.disabled : null,
                pressed && !isDisabled ? variantStyles.pressed : null,
                style,
            ]}
        >
            <Text style={[styles.label, variantStyles.label]}>{displayLabel}</Text>
        </Pressable>
    );
}

const styles = StyleSheet.create({
    button: {
        alignItems: "center",
        borderRadius: radii.md,
        borderWidth: 1,
        justifyContent: "center",
        minHeight: 48,
        paddingHorizontal: spacing.lg,
        paddingVertical: spacing.md,
    },
    primaryButton: {
        backgroundColor: colors.accent,
        borderColor: colors.accent,
    },
    primaryButtonPressed: {
        backgroundColor: colors.accentPressed,
        borderColor: colors.accentPressed,
    },
    secondaryButton: {
        backgroundColor: colors.surfaceTertiary,
        borderColor: colors.borderStrong,
    },
    secondaryButtonPressed: {
        backgroundColor: colors.surfaceSecondary,
    },
    outlineButton: {
        borderColor: colors.borderStrong,
    },
    outlineButtonPressed: {
        backgroundColor: colors.surfaceSecondary,
    },
    disabled: {
        opacity: opacity.disabled,
    },
    label: {
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
        textAlign: "center",
    },
    primaryLabel: {
        color: colors.accentForeground,
    },
    secondaryLabel: {
        color: colors.textPrimary,
    },
    outlineLabel: {
        color: colors.textPrimary,
    },
});
