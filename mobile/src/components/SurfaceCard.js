import { StyleSheet, View } from "react-native";
import { colors, radii, spacing } from "../constants/theme";

export function SurfaceCard({ children, style }) {
    return <View style={[styles.card, style]}>{children}</View>;
}

const styles = StyleSheet.create({
    card: {
        backgroundColor: colors.surface,
        borderColor: colors.border,
        borderRadius: radii.lg,
        borderWidth: 1,
        padding: spacing.xl,
    },
});
