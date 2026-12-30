import { SymbolView } from "expo-symbols";
import { Pressable, StyleSheet, Text, View } from "react-native";
import {
    formatConversationTimestamp,
    getConversationTitle,
} from "../constants/conversation";
import { colors, lineHeightFor, opacity, radii, spacing, typography } from "../constants/theme";
import { SurfaceCard } from "./SurfaceCard";

const CHEVRON_ICON = {
    ios: "chevron.right",
    android: "chevron_right",
    web: "chevron_right",
};

export function ConversationCard({ conversation, onPress }) {
    const displayTitle = getConversationTitle(conversation && conversation.title);
    const updatedLabel = `Updated ${formatConversationTimestamp(conversation && conversation.updated_at)}`;

    const handlePress = () => {
        if (typeof onPress === "function") {
            onPress();
        }
    };

    return (
        <Pressable
            onPress={handlePress}
            accessibilityRole="button"
            accessibilityLabel={`Open conversation ${displayTitle}`}
            accessibilityHint="Opens conversation history"
            style={({ pressed }) => [styles.pressable, pressed ? styles.pressed : null]}
        >
            <SurfaceCard style={styles.card}>
                <View style={styles.row}>
                    <View style={styles.content}>
                        <Text style={styles.title} numberOfLines={2} ellipsizeMode="tail">
                            {displayTitle}
                        </Text>
                        <Text style={styles.updated} numberOfLines={1} ellipsizeMode="tail">
                            {updatedLabel}
                        </Text>
                    </View>
                    <View style={styles.chevronContainer}>
                        <SymbolView
                            name={CHEVRON_ICON}
                            size={20}
                            tintColor={colors.iconSecondary}
                            accessible={false}
                            pointerEvents="none"
                            style={styles.icon}
                        />
                    </View>
                </View>
            </SurfaceCard>
        </Pressable>
    );
}

const styles = StyleSheet.create({
    pressable: {
        borderRadius: radii.lg,
        marginBottom: spacing.lg,
        minHeight: 48,
    },
    pressed: {
        opacity: opacity.muted,
    },
    card: {
        width: "100%",
    },
    row: {
        alignItems: "center",
        flexDirection: "row",
    },
    content: {
        flex: 1,
        minWidth: 0,
    },
    title: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.lg,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.lg, typography.lineHeight.tight),
    },
    updated: {
        marginTop: spacing.xs,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    chevronContainer: {
        alignItems: "center",
        justifyContent: "center",
        marginLeft: spacing.md,
        minHeight: 48,
    },
    icon: {
        alignItems: "center",
        justifyContent: "center",
    },
});
