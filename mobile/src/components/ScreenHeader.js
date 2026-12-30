import { StyleSheet, Text, View } from "react-native";
import { colors, lineHeightFor, spacing, typography } from "../constants/theme";

export function ScreenHeader({ eyebrow = "AUREN", title, subtitle }) {
    return (
        <View style={styles.container}>
            {eyebrow ? <Text style={styles.eyebrow}>{eyebrow}</Text> : null}
            <Text style={styles.title} accessibilityRole="header">
                {title}
            </Text>
            {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        marginBottom: spacing["2xl"],
    },
    eyebrow: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.semibold,
        letterSpacing: 1.5,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
        textTransform: "uppercase",
    },
    title: {
        marginTop: spacing.xs,
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize["3xl"],
        fontWeight: typography.fontWeight.bold,
        lineHeight: lineHeightFor(typography.fontSize["3xl"], typography.lineHeight.tight),
    },
    subtitle: {
        marginTop: spacing.sm,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
});
