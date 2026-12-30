import { StyleSheet, Text } from "react-native";
import { ScreenHeader } from "../../components/ScreenHeader";
import { ScreenLayout } from "../../components/ScreenLayout";
import { SurfaceCard } from "../../components/SurfaceCard";
import { colors, lineHeightFor, typography } from "../../constants/theme";

export default function ConversationsScreen() {
    return (
        <ScreenLayout>
            <ScreenHeader title="Conversations" />
            <SurfaceCard>
                <Text style={styles.notice}>
                    Conversation history and messaging will be available in a later unit.
                </Text>
            </SurfaceCard>
        </ScreenLayout>
    );
}

const styles = StyleSheet.create({
    notice: {
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.base,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.base, typography.lineHeight.normal),
    },
});
