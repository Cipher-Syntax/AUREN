import { useRouter } from "expo-router";
import { StyleSheet, Text } from "react-native";
import { ActionButton } from "../../../components/ActionButton";
import { ConversationCard } from "../../../components/ConversationCard";
import { ScreenHeader } from "../../../components/ScreenHeader";
import { ScreenLayout } from "../../../components/ScreenLayout";
import { SurfaceCard } from "../../../components/SurfaceCard";
import { colors, lineHeightFor, spacing, typography } from "../../../constants/theme";
import { useConversations } from "../../../hooks/useConversations";

export default function ConversationsScreen() {
    const router = useRouter();
    const { conversations, status, refresh } = useConversations();

    const handleNewConversation = () => {
        router.push("/(app)/conversations/new");
    };

    const handleOpenConversation = (conversationId) => {
        router.push(`/(app)/conversations/${conversationId}`);
    };

    return (
        <ScreenLayout>
            <ScreenHeader
                eyebrow="AUREN"
                title="Conversations"
                subtitle="View your conversation history and start a new conversation."
            />

            <ActionButton
                label="New conversation"
                onPress={handleNewConversation}
                style={styles.newButton}
            />

            {status === "loading" ? (
                <SurfaceCard>
                    <Text style={styles.stateText} accessibilityLiveRegion="polite">
                        Loading conversations...
                    </Text>
                </SurfaceCard>
            ) : null}

            {status === "error" ? (
                <SurfaceCard>
                    <Text style={styles.errorText} accessibilityRole="alert" accessibilityLiveRegion="polite">
                        Unable to load conversations. Check your connection and try again.
                    </Text>
                    <ActionButton
                        label="Retry"
                        variant="secondary"
                        onPress={refresh}
                        style={styles.retryButton}
                    />
                </SurfaceCard>
            ) : null}

            {status === "ready" && conversations.length === 0 ? (
                <SurfaceCard>
                    <Text style={styles.emptyTitle} accessibilityRole="header">
                        No conversations yet
                    </Text>
                    <Text style={styles.stateText}>Start a new conversation to begin messaging with AUREN.</Text>
                </SurfaceCard>
            ) : null}

            {status === "ready" && conversations.length > 0
                ? conversations.map((conversation) => (
                      <ConversationCard
                          key={conversation.id}
                          conversation={conversation}
                          onPress={() => handleOpenConversation(conversation.id)}
                      />
                  ))
                : null}
        </ScreenLayout>
    );
}

const styles = StyleSheet.create({
    newButton: {
        marginBottom: spacing.xl,
        width: "100%",
    },
    stateText: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
    errorText: {
        color: colors.stateError,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    retryButton: {
        marginTop: spacing.lg,
    },
    emptyTitle: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.lg,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.lg, typography.lineHeight.tight),
        marginBottom: spacing.sm,
    },
});
