import { useEffect, useRef, useState } from "react";
import { useLocalSearchParams, useRouter } from "expo-router";
import {
    FlatList,
    KeyboardAvoidingView,
    Platform,
    StyleSheet,
    Text,
    View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { ActionButton } from "../../../components/ActionButton";
import { MessageBubble } from "../../../components/MessageBubble";
import { MessageComposer } from "../../../components/MessageComposer";
import { ScreenBackButton } from "../../../components/ScreenBackButton";
import { ScreenHeader } from "../../../components/ScreenHeader";
import { ScreenLayout } from "../../../components/ScreenLayout";
import { SurfaceCard } from "../../../components/SurfaceCard";
import { getConversationTitle } from "../../../constants/conversation";
import { colors, lineHeightFor, radii, spacing, typography } from "../../../constants/theme";
import { useConversationDetails } from "../../../hooks/useConversationDetails";

function parseConversationId(value) {
    if (typeof value !== "string" || !/^[1-9]\d*$/.test(value)) {
        return null;
    }

    const parsed = Number(value);

    return Number.isSafeInteger(parsed) && parsed > 0 ? parsed : null;
}

function getSendErrorMessage(error) {
    if (error && error.name === "ApiError" && typeof error.message === "string" && error.message.trim().length > 0) {
        return error.message;
    }

    return "Unable to send message. Please try again.";
}

export default function ConversationScreen() {
    const params = useLocalSearchParams();
    const router = useRouter();
    const conversationId = parseConversationId(params.id);
    const {
        conversation,
        messages,
        status,
        isRefreshing,
        refreshError,
        isSending,
        refresh,
        sendMessage,
    } = useConversationDetails(conversationId);
    const [draft, setDraft] = useState("");
    const [fieldError, setFieldError] = useState(null);
    const [sendError, setSendError] = useState(null);
    const sendGuardRef = useRef(false);
    const isMountedRef = useRef(true);

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
        };
    }, []);

    useEffect(() => {
        sendGuardRef.current = false;
        setDraft("");
        setFieldError(null);
        setSendError(null);
    }, [conversationId]);

    const handleBack = () => {
        if (router.canGoBack()) {
            router.back();
        } else {
            router.replace("/(app)/conversations");
        }
    };

    const handleBackToList = () => {
        router.replace("/(app)/conversations");
    };

    const handleDraftChange = (value) => {
        setDraft(value);

        if (fieldError) {
            setFieldError(null);
        }
    };

    const handleSend = async () => {
        if (sendGuardRef.current || isSending || isRefreshing || status !== "ready") {
            return;
        }

        if (draft.trim().length === 0) {
            setFieldError("Message cannot be empty.");
            setSendError(null);
            return;
        }

        setFieldError(null);
        setSendError(null);
        sendGuardRef.current = true;

        try {
            const message = await sendMessage(draft);

            if (message && isMountedRef.current) {
                setDraft("");
                setFieldError(null);
                setSendError(null);
            }
        } catch (error) {
            if (isMountedRef.current) {
                setSendError(getSendErrorMessage(error));
            }
        } finally {
            sendGuardRef.current = false;
        }
    };

    if (status === "ready" && conversation) {
        return (
            <SafeAreaView style={styles.safeArea} edges={["top"]}>
                <KeyboardAvoidingView
                    style={styles.keyboardView}
                    behavior={Platform.OS === "ios" ? "padding" : "height"}
                >
                    <FlatList
                        style={styles.list}
                        contentContainerStyle={styles.listContent}
                        data={messages}
                        keyExtractor={(item) => String(item.id)}
                        renderItem={({ item }) => <MessageBubble message={item} />}
                        ListHeaderComponent={
                            <View>
                                <ScreenBackButton label="Conversations" onPress={handleBack} />
                                <ScreenHeader
                                    eyebrow="AUREN"
                                    title={getConversationTitle(conversation.title)}
                                    subtitle="Conversation history"
                                />
                                <View style={styles.actionRow}>
                                    <ActionButton
                                        label="Refresh"
                                        busyLabel="Refreshing..."
                                        variant="secondary"
                                        busy={isRefreshing}
                                        disabled={isSending}
                                        onPress={refresh}
                                        style={styles.actionButton}
                                    />
                                </View>
                                {refreshError ? (
                                    <View
                                        style={styles.refreshNotice}
                                        accessibilityRole="alert"
                                        accessibilityLiveRegion="polite"
                                    >
                                        <Text style={styles.refreshNoticeText}>
                                            Unable to refresh conversation. Check your connection and try again.
                                        </Text>
                                    </View>
                                ) : null}
                            </View>
                        }
                        ListEmptyComponent={
                            <SurfaceCard>
                                <Text style={styles.emptyTitle} accessibilityRole="header">
                                    No messages yet
                                </Text>
                                <Text style={styles.stateText}>
                                    Send a message to start this conversation.
                                </Text>
                            </SurfaceCard>
                        }
                        keyboardShouldPersistTaps="handled"
                        keyboardDismissMode="on-drag"
                        showsVerticalScrollIndicator={false}
                    />

                    <View style={styles.composerContainer}>
                        {sendError ? (
                            <View
                                style={styles.errorBox}
                                accessibilityRole="alert"
                                accessibilityLiveRegion="polite"
                            >
                                <Text style={styles.errorText}>{sendError}</Text>
                            </View>
                        ) : null}
                        <MessageComposer
                            value={draft}
                            onChangeText={handleDraftChange}
                            onSend={handleSend}
                            isSending={isSending}
                            disabled={isRefreshing}
                            error={fieldError}
                        />
                    </View>
                </KeyboardAvoidingView>
            </SafeAreaView>
        );
    }

    return (
        <ScreenLayout>
            <ScreenBackButton label="Conversations" onPress={handleBack} />
            <ScreenHeader
                eyebrow="AUREN"
                title="Conversation"
                subtitle="View conversation history and send messages."
            />

            {status === "loading" ? (
                <SurfaceCard>
                    <Text style={styles.stateText} accessibilityLiveRegion="polite">
                        Loading conversation...
                    </Text>
                </SurfaceCard>
            ) : null}

            {status === "not_found" ? (
                <SurfaceCard>
                    <Text style={styles.emptyTitle} accessibilityRole="header">
                        Conversation not found.
                    </Text>
                    <Text style={styles.stateText}>
                        This conversation is not available or does not belong to your account.
                    </Text>
                    <ActionButton
                        label="Back to conversations"
                        variant="secondary"
                        onPress={handleBackToList}
                        style={styles.stateButton}
                    />
                </SurfaceCard>
            ) : null}

            {status === "error" ? (
                <SurfaceCard>
                    <Text style={styles.errorText} accessibilityRole="alert" accessibilityLiveRegion="polite">
                        Unable to load conversation. Check your connection and try again.
                    </Text>
                    <ActionButton
                        label="Retry"
                        variant="secondary"
                        onPress={refresh}
                        style={styles.stateButton}
                    />
                </SurfaceCard>
            ) : null}
        </ScreenLayout>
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
    actionRow: {
        flexDirection: "row",
        marginBottom: spacing.lg,
    },
    actionButton: {
        flex: 1,
    },
    refreshNotice: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.borderStrong,
        borderRadius: radii.sm,
        borderWidth: 1,
        marginBottom: spacing.lg,
        paddingHorizontal: spacing.md,
        paddingVertical: spacing.md,
    },
    refreshNoticeText: {
        color: colors.stateError,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    list: {
        flex: 1,
    },
    listContent: {
        paddingBottom: spacing.lg,
        paddingHorizontal: spacing["2xl"],
        paddingTop: spacing["2xl"],
    },
    composerContainer: {
        paddingHorizontal: spacing["2xl"],
        paddingBottom: spacing.md,
    },
    stateText: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
    stateButton: {
        marginTop: spacing.lg,
    },
    errorText: {
        color: colors.stateError,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.medium,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
    },
    errorBox: {
        backgroundColor: colors.surfaceSecondary,
        borderColor: colors.borderStrong,
        borderRadius: radii.sm,
        borderWidth: 1,
        marginBottom: spacing.md,
        paddingHorizontal: spacing.md,
        paddingVertical: spacing.md,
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
