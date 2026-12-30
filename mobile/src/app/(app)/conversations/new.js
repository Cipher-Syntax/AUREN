import { useEffect, useRef, useState } from "react";
import { useRouter } from "expo-router";
import { StyleSheet, Text, View } from "react-native";
import { ActionButton } from "../../../components/ActionButton";
import { AuthTextField } from "../../../components/AuthTextField";
import { ScreenBackButton } from "../../../components/ScreenBackButton";
import { ScreenHeader } from "../../../components/ScreenHeader";
import { ScreenLayout } from "../../../components/ScreenLayout";
import { CONVERSATION_TITLE_MAX_LENGTH } from "../../../constants/conversation";
import { colors, lineHeightFor, radii, spacing, typography } from "../../../constants/theme";
import { useConversationCreation } from "../../../hooks/useConversationCreation";

function getCreationErrorMessage(error) {
    if (error && error.name === "ApiError" && typeof error.message === "string" && error.message.trim().length > 0) {
        return error.message;
    }

    return "Unable to create conversation. Please try again.";
}

export default function NewConversationScreen() {
    const router = useRouter();
    const { createConversation } = useConversationCreation();
    const [title, setTitle] = useState("");
    const [fieldError, setFieldError] = useState(null);
    const [submitError, setSubmitError] = useState(null);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const submitGuardRef = useRef(false);
    const isMountedRef = useRef(true);

    useEffect(() => {
        isMountedRef.current = true;

        return () => {
            isMountedRef.current = false;
        };
    }, []);

    const handleBack = () => {
        if (router.canGoBack()) {
            router.back();
        } else {
            router.replace("/(app)/conversations");
        }
    };

    const handleSubmit = async () => {
        if (submitGuardRef.current) {
            return;
        }

        setSubmitError(null);
        setFieldError(null);

        const trimmedTitle = title.trim();

        if (trimmedTitle.length > CONVERSATION_TITLE_MAX_LENGTH) {
            setFieldError(`Title must be ${CONVERSATION_TITLE_MAX_LENGTH} characters or fewer.`);
            return;
        }

        submitGuardRef.current = true;

        if (isMountedRef.current) {
            setIsSubmitting(true);
        }

        try {
            const conversation = await createConversation({ title: trimmedTitle });

            router.replace({
                pathname: "/(app)/conversations/[id]",
                params: { id: String(conversation.id) },
            });
        } catch (error) {
            if (isMountedRef.current) {
                setSubmitError(getCreationErrorMessage(error));
            }
        } finally {
            submitGuardRef.current = false;

            if (isMountedRef.current) {
                setIsSubmitting(false);
            }
        }
    };

    return (
        <ScreenLayout>
            <ScreenBackButton label="Conversations" onPress={handleBack} />
            <ScreenHeader
                title="New conversation"
                subtitle="Optionally give this conversation a title."
            />

            <View>
                <AuthTextField
                    label="Title"
                    value={title}
                    onChangeText={setTitle}
                    autoCapitalize="sentences"
                    placeholder="Optional title"
                    editable={!isSubmitting}
                    error={fieldError}
                />
                <Text style={styles.helperText}>Leave blank for an untitled conversation.</Text>

                {submitError ? (
                    <View style={styles.errorBox} accessibilityRole="alert" accessibilityLiveRegion="polite">
                        <Text style={styles.errorText}>{submitError}</Text>
                    </View>
                ) : null}

                <ActionButton
                    label="Create conversation"
                    busyLabel="Creating..."
                    busy={isSubmitting}
                    disabled={isSubmitting}
                    onPress={handleSubmit}
                    style={styles.submitButton}
                />
            </View>
        </ScreenLayout>
    );
}

const styles = StyleSheet.create({
    helperText: {
        marginBottom: spacing.lg,
        marginTop: -spacing.sm,
        color: colors.textTertiary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.xs,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.xs, typography.lineHeight.normal),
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
        marginBottom: spacing.lg,
        paddingHorizontal: spacing.md,
        paddingVertical: spacing.md,
    },
    submitButton: {
        width: "100%",
    },
});
