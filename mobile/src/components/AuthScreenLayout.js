import { KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { colors, lineHeightFor, radii, spacing, typography } from "../constants/theme";

export function AuthScreenLayout({ title, subtitle, children, footer }) {
    return (
        <SafeAreaView style={styles.safeArea} edges={["top", "bottom"]}>
            <KeyboardAvoidingView
                style={styles.keyboardView}
                behavior={Platform.OS === "ios" ? "padding" : "height"}
            >
                <ScrollView
                    style={styles.scrollView}
                    contentContainerStyle={styles.content}
                    keyboardShouldPersistTaps="handled"
                    showsVerticalScrollIndicator={false}
                >
                    <View style={styles.header}>
                        <Text style={styles.wordmark} accessibilityRole="header">
                            AUREN
                        </Text>
                        <Text style={styles.tagline}>An intelligent presence.</Text>
                    </View>

                    <View style={styles.formCard}>
                        <Text style={styles.title} accessibilityRole="header">
                            {title}
                        </Text>
                        {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
                        <View style={styles.formContent}>{children}</View>
                    </View>

                    {footer ? <View style={styles.footer}>{footer}</View> : null}
                </ScrollView>
            </KeyboardAvoidingView>
        </SafeAreaView>
    );
}

const styles = StyleSheet.create({
    safeArea: {
        flex: 1,
        backgroundColor: colors.background,
    },
    keyboardView: {
        flex: 1,
    },
    scrollView: {
        flex: 1,
        backgroundColor: colors.background,
    },
    content: {
        flexGrow: 1,
        justifyContent: "center",
        paddingHorizontal: spacing["2xl"],
        paddingVertical: spacing["3xl"],
    },
    header: {
        alignItems: "center",
        marginBottom: spacing["3xl"],
    },
    wordmark: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize["3xl"],
        fontWeight: typography.fontWeight.bold,
        letterSpacing: 2,
        lineHeight: lineHeightFor(typography.fontSize["3xl"], typography.lineHeight.tight),
    },
    tagline: {
        marginTop: spacing.xs,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    formCard: {
        backgroundColor: colors.surface,
        borderColor: colors.border,
        borderRadius: radii.lg,
        borderWidth: 1,
        padding: spacing["2xl"],
    },
    title: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize["2xl"],
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize["2xl"], typography.lineHeight.tight),
    },
    subtitle: {
        marginTop: spacing.sm,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    formContent: {
        marginTop: spacing["2xl"],
    },
    footer: {
        alignItems: "center",
        marginTop: spacing["2xl"],
    },
});
