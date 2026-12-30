import { Pressable, StyleSheet, Text, View } from "react-native";
import { ASSISTANT_STATUSES, ASSISTANT_STATUS_LABELS } from "../constants/assistantStatus";
import { colors, lineHeightFor, opacity, radii, spacing, typography } from "../constants/theme";

export function AssistantStatusPreview({ status, onSelectStatus }) {
    const handleSelect = (nextStatus) => {
        if (typeof onSelectStatus === "function") {
            onSelectStatus(nextStatus);
        }
    };

    return (
        <View style={styles.container}>
            <Text style={styles.heading}>Preview assistant state</Text>
            <Text style={styles.caption}>Preview only. Live assistant states will connect in a later unit.</Text>
            <View style={styles.options}>
                {ASSISTANT_STATUSES.map((option) => {
                    const label = ASSISTANT_STATUS_LABELS[option];
                    const isSelected = status === option;

                    return (
                        <Pressable
                            key={option}
                            onPress={() => handleSelect(option)}
                            accessibilityRole="button"
                            accessibilityLabel={`Preview ${label} state`}
                            accessibilityState={{ selected: isSelected }}
                            style={({ pressed }) => [
                                styles.option,
                                isSelected ? styles.optionSelected : null,
                                pressed ? styles.optionPressed : null,
                            ]}
                        >
                            <Text style={[styles.optionLabel, isSelected ? styles.optionLabelSelected : null]}>
                                {label}
                            </Text>
                        </Pressable>
                    );
                })}
            </View>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        borderTopColor: colors.border,
        borderTopWidth: 1,
        marginTop: spacing["2xl"],
        paddingTop: spacing.xl,
    },
    heading: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    caption: {
        marginTop: spacing.xs,
        marginBottom: spacing.lg,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
    },
    options: {
        flexDirection: "row",
        flexWrap: "wrap",
        gap: spacing.sm,
    },
    option: {
        alignItems: "center",
        backgroundColor: colors.surfaceTertiary,
        borderColor: colors.border,
        borderRadius: radii.md,
        borderWidth: 1,
        flexBasis: "47%",
        flexGrow: 1,
        justifyContent: "center",
        minHeight: 48,
        minWidth: 120,
        paddingHorizontal: spacing.sm,
        paddingVertical: spacing.sm,
    },
    optionSelected: {
        backgroundColor: colors.accent,
        borderColor: colors.accent,
    },
    optionPressed: {
        opacity: opacity.muted,
    },
    optionLabel: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
        textAlign: "center",
    },
    optionLabelSelected: {
        color: colors.accentForeground,
        fontWeight: typography.fontWeight.semibold,
    },
});
