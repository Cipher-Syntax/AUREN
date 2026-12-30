import { StyleSheet, Text, View } from "react-native";
import {
    formatConversationTimestamp,
    getMessageRoleLabel,
    isMessageRole,
} from "../constants/conversation";
import { colors, lineHeightFor, opacity, radii, spacing, typography } from "../constants/theme";

export function MessageBubble({ message }) {
    const safeMessage = message && typeof message === "object" ? message : {};
    const role = isMessageRole(safeMessage.role) ? safeMessage.role : "unknown";
    const roleLabel = getMessageRoleLabel(safeMessage.role);
    const content = typeof safeMessage.content === "string" ? safeMessage.content : "";
    const timestamp = formatConversationTimestamp(safeMessage.created_at);
    const isUser = role === "user";
    const isAssistant = role === "assistant";
    const isSystem = role === "system";

    return (
        <View
            style={[
                styles.bubble,
                isUser ? styles.userBubble : null,
                isAssistant ? styles.assistantBubble : null,
                isSystem ? styles.systemBubble : null,
                !isUser && !isAssistant && !isSystem ? styles.unknownBubble : null,
            ]}
        >
            <Text
                style={[
                    styles.roleLabel,
                    isUser ? styles.userText : null,
                    isAssistant ? styles.assistantRoleLabel : null,
                    !isUser && !isAssistant ? styles.neutralRoleLabel : null,
                ]}
            >
                {roleLabel}
            </Text>
            <Text
                style={[
                    styles.content,
                    isUser ? styles.userText : null,
                    isAssistant ? styles.assistantContent : null,
                    !isUser && !isAssistant ? styles.neutralContent : null,
                ]}
            >
                {content}
            </Text>
            <Text
                style={[
                    styles.timestamp,
                    isUser ? styles.userTimestamp : null,
                    isAssistant ? styles.assistantTimestamp : null,
                    !isUser && !isAssistant ? styles.neutralTimestamp : null,
                ]}
            >
                {timestamp}
            </Text>
        </View>
    );
}

const styles = StyleSheet.create({
    bubble: {
        borderWidth: 1,
        marginBottom: spacing.md,
        maxWidth: "85%",
        paddingHorizontal: spacing.lg,
        paddingVertical: spacing.md,
    },
    userBubble: {
        alignSelf: "flex-end",
        backgroundColor: colors.accent,
        borderBottomRightRadius: radii.xs,
        borderColor: colors.accent,
        borderRadius: radii.lg,
    },
    assistantBubble: {
        alignSelf: "flex-start",
        backgroundColor: colors.surfaceSecondary,
        borderBottomLeftRadius: radii.xs,
        borderColor: colors.border,
        borderRadius: radii.lg,
    },
    systemBubble: {
        alignSelf: "stretch",
        backgroundColor: colors.surface,
        borderColor: colors.border,
        borderRadius: radii.md,
        maxWidth: "100%",
    },
    unknownBubble: {
        alignSelf: "flex-start",
        backgroundColor: colors.surface,
        borderColor: colors.borderStrong,
        borderRadius: radii.md,
    },
    roleLabel: {
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.semibold,
        letterSpacing: 1,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
        marginBottom: spacing.xs,
        textTransform: "uppercase",
    },
    assistantRoleLabel: {
        color: colors.textSecondary,
    },
    neutralRoleLabel: {
        color: colors.textTertiary,
    },
    content: {
        flexShrink: 1,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.relaxed),
    },
    assistantContent: {
        color: colors.textPrimary,
    },
    neutralContent: {
        color: colors.textSecondary,
    },
    timestamp: {
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
        marginTop: spacing.sm,
    },
    userText: {
        color: colors.accentForeground,
    },
    userTimestamp: {
        color: colors.accentForeground,
        opacity: opacity.muted,
    },
    assistantTimestamp: {
        color: colors.textTertiary,
    },
    neutralTimestamp: {
        color: colors.textTertiary,
    },
});
