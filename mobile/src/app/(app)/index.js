import { StyleSheet, Text } from "react-native";
import { AssistantStatusDisplay } from "../../components/AssistantStatusDisplay";
import { AssistantStatusPreview } from "../../components/AssistantStatusPreview";
import { ConnectionStatusCard } from "../../components/ConnectionStatusCard";
import { ScreenHeader } from "../../components/ScreenHeader";
import { ScreenLayout } from "../../components/ScreenLayout";
import { SurfaceCard } from "../../components/SurfaceCard";
import { colors, lineHeightFor, spacing, typography } from "../../constants/theme";
import { useAssistantStatus } from "../../hooks/useAssistantStatus";
import { useConnectionStatus } from "../../hooks/useConnectionStatus";

export default function DashboardScreen() {
    const { status, setStatus } = useAssistantStatus();
    const { status: connectionStatus, retry } = useConnectionStatus();

    return (
        <ScreenLayout>
            <ScreenHeader title="Dashboard" subtitle="An intelligent presence." />

            <SurfaceCard style={styles.assistantCard}>
                <Text style={styles.sectionTitle} accessibilityRole="header">
                    Assistant status
                </Text>
                <AssistantStatusDisplay status={status} />
                <AssistantStatusPreview status={status} onSelectStatus={setStatus} />
            </SurfaceCard>

            <ConnectionStatusCard status={connectionStatus} onRetry={retry} />
        </ScreenLayout>
    );
}

const styles = StyleSheet.create({
    assistantCard: {
        marginBottom: spacing.xl,
    },
    sectionTitle: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.lg,
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize.lg, typography.lineHeight.tight),
        marginBottom: spacing.lg,
    },
});
