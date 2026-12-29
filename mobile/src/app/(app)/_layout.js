import { Tabs } from "expo-router";
import { colors, typography } from "../../constants/theme";

export default function AppLayout() {
    return (
        <Tabs
            screenOptions={{
                headerShown: false,
                sceneStyle: { backgroundColor: colors.background },
                tabBarActiveTintColor: colors.textPrimary,
                tabBarInactiveTintColor: colors.textTertiary,
                tabBarStyle: {
                    backgroundColor: colors.surface,
                    borderTopColor: colors.border,
                },
                tabBarLabelStyle: {
                    fontFamily: typography.fontFamily.primary,
                    fontSize: typography.fontSize.xs,
                    fontWeight: typography.fontWeight.medium,
                },
            }}
        >
            <Tabs.Screen
                name="index"
                options={{
                    title: "Home",
                    tabBarLabel: "Home",
                    tabBarAccessibilityLabel: "Home",
                }}
            />
        </Tabs>
    );
}
