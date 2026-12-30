import { useState } from "react";
import { StyleSheet, Text, TextInput, View } from "react-native";
import { colors, lineHeightFor, radii, spacing, typography } from "../constants/theme";
import { ActionButton } from "./ActionButton";

export function MessageComposer({
    value,
    onChangeText,
    onSend,
    isSending = false,
    disabled = false,
    error,
}) {
    const [isFocused, setIsFocused] = useState(false);
    const isEditable = !isSending && !disabled;

    const handleSend = () => {
        if (typeof onSend === "function") {
            onSend();
        }
    };

    return (
        <View style={styles.container}>
            <Text style={[styles.label, !isEditable ? styles.labelDisabled : null]}>Message</Text>
            <TextInput
                style={[
                    styles.input,
                    isFocused && isEditable ? styles.inputFocused : null,
                    !isEditable ? styles.inputDisabled : null,
                ]}
                value={value}
                onChangeText={onChangeText}
                multiline
                editable={isEditable}
                placeholder="Write a message..."
                placeholderTextColor={isEditable ? colors.textTertiary : colors.textDisabled}
                accessibilityLabel="Message"
                accessibilityState={{ disabled: !isEditable }}
                accessibilityHint={error || undefined}
                selectionColor={colors.selection}
                textAlignVertical="top"
                scrollEnabled
                onFocus={() => setIsFocused(true)}
                onBlur={() => setIsFocused(false)}
            />
            {error ? (
                <Text style={styles.error} accessibilityLiveRegion="polite">
                    {error}
                </Text>
            ) : null}
            <ActionButton
                label="Send"
                busyLabel="Sending..."
                busy={isSending}
                disabled={disabled}
                onPress={handleSend}
                style={styles.sendButton}
            />
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        paddingTop: spacing.md,
    },
    label: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
        marginBottom: spacing.sm,
    },
    labelDisabled: {
        color: colors.textDisabled,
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
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
        maxHeight: 140,
        minHeight: 48,
        paddingHorizontal: spacing.md,
        paddingVertical: spacing.md,
    },
    inputFocused: {
        borderColor: colors.focusRing,
    },
    inputDisabled: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.border,
        color: colors.textDisabled,
    },
    error: {
        color: colors.stateError,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
        marginTop: spacing.xs,
    },
    sendButton: {
        marginTop: spacing.md,
        width: "100%",
    },
});
