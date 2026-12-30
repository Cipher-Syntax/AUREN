import { SymbolView } from "expo-symbols";
import { Pressable, StyleSheet, Text } from "react-native";
import { colors, lineHeightFor, opacity, spacing, typography } from "../constants/theme";

const BACK_ICON = {
    ios: "chevron.left",
    android: "arrow_back",
    web: "arrow_back",
};

export function ScreenBackButton({ label = "Back", onPress, accessibilityLabel }) {
    const handlePress = () => {
        if (typeof onPress === "function") {
            onPress();
        }
    };

    return (
        <Pressable
            onPress={handlePress}
            accessibilityRole="button"
            accessibilityLabel={accessibilityLabel || label}
            style={({ pressed }) => [styles.button, pressed ? styles.buttonPressed : null]}
        >
            <SymbolView
                name={BACK_ICON}
                size={20}
                tintColor={colors.iconPrimary}
                accessible={false}
                pointerEvents="none"
                style={styles.icon}
            />
            <Text style={styles.label}>{label}</Text>
        </Pressable>
    );
}

const styles = StyleSheet.create({
    button: {
        alignItems: "center",
        alignSelf: "flex-start",
        flexDirection: "row",
        marginBottom: spacing.lg,
        minHeight: 48,
        paddingRight: spacing.md,
    },
    buttonPressed: {
        opacity: opacity.muted,
    },
    icon: {
        alignItems: "center",
        justifyContent: "center",
        marginRight: spacing.sm,
    },
    label: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
});
