import { SymbolView } from "expo-symbols";
import { StyleSheet, Text, View } from "react-native";
import {
    ASSISTANT_STATUS_LABELS,
    DEFAULT_ASSISTANT_STATUS,
    isAssistantStatus,
} from "../constants/assistantStatus";
import { colors, lineHeightFor, radii, spacing, typography } from "../constants/theme";

const STATUS_DISPLAY = {
    idle: {
        description: "AUREN is ready when you are.",
        icon: { ios: "power", android: "power_settings_new", web: "power_settings_new" },
        tintColor: colors.aiIdle,
    },
    listening: {
        description: "AUREN is listening for your request.",
        icon: { ios: "mic.fill", android: "mic", web: "mic" },
        tintColor: colors.aiListening,
    },
    processing: {
        description: "AUREN is processing your request.",
        icon: { ios: "hourglass", android: "hourglass_top", web: "hourglass_top" },
        tintColor: colors.aiProcessing,
    },
    speaking: {
        description: "AUREN is speaking.",
        icon: { ios: "speaker.wave.2.fill", android: "volume_up", web: "volume_up" },
        tintColor: colors.aiSpeaking,
    },
};

export function AssistantStatusDisplay({ status }) {
    const resolvedStatus = isAssistantStatus(status) ? status : DEFAULT_ASSISTANT_STATUS;
    const display = STATUS_DISPLAY[resolvedStatus];

    return (
        <View style={styles.container}>
            <View style={[styles.indicator, { borderColor: display.tintColor }]}>
                <SymbolView
                    name={display.icon}
                    size={44}
                    tintColor={display.tintColor}
                    accessible={false}
                    pointerEvents="none"
                    style={styles.icon}
                />
            </View>
            <View style={styles.textContainer} accessibilityLiveRegion="polite">
                <Text style={styles.label}>{ASSISTANT_STATUS_LABELS[resolvedStatus]}</Text>
                <Text style={styles.description}>{display.description}</Text>
            </View>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        alignItems: "center",
    },
    indicator: {
        alignItems: "center",
        backgroundColor: colors.surfaceSecondary,
        borderRadius: radii.full,
        borderWidth: 2,
        height: 112,
        justifyContent: "center",
        width: 112,
    },
    icon: {
        alignItems: "center",
        justifyContent: "center",
    },
    textContainer: {
        alignItems: "center",
        marginTop: spacing.lg,
    },
    label: {
        color: colors.textPrimary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize["2xl"],
        fontWeight: typography.fontWeight.semibold,
        lineHeight: lineHeightFor(typography.fontSize["2xl"], typography.lineHeight.tight),
    },
    description: {
        marginTop: spacing.xs,
        color: colors.textSecondary,
        fontFamily: typography.fontFamily.primary,
        fontSize: typography.fontSize.sm,
        fontWeight: typography.fontWeight.regular,
        lineHeight: lineHeightFor(typography.fontSize.sm, typography.lineHeight.normal),
        textAlign: "center",
    },
});
