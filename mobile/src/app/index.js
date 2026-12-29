import { StyleSheet, Text, View } from "react-native";
import { colors, lineHeightFor, spacing, typography } from "../constants/theme";

export default function Index() {
    return (
        <View style={styles.container}>
            <Text style={styles.wordmark} accessibilityRole="header">
                AUREN
            </Text>
            <Text style={styles.tagline}>An intelligent presence.</Text>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
        alignItems: "center",
        justifyContent: "center",
        backgroundColor: colors.background,
        paddingHorizontal: spacing["2xl"],
    },
    wordmark: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize["3xl"],
        fontWeight: typography.fontWeight.bold,
    },
    tagline: {
        marginTop: spacing.sm,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
});
