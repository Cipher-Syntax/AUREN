import { SymbolView } from "expo-symbols";
import { Tabs } from "expo-router";
import { colors, typography } from "../../constants/theme";
import { AssistantStatusProvider } from "../../hooks/useAssistantStatus";

function createTabIcon({ ios, iosFocused, android, web }) {
    return function TabBarIcon({ color, focused, size = 24 }) {
        const iosName = focused && iosFocused ? iosFocused : ios;

        return (
            <SymbolView
                name={{ ios: iosName, android, web }}
                size={size}
                tintColor={color}
                accessible={false}
                pointerEvents="none"
            />
        );
    };
}

const dashboardIcon = createTabIcon({
    ios: "house",
    iosFocused: "house.fill",
    android: "home",
    web: "home",
});

const conversationsIcon = createTabIcon({
    ios: "bubble.left",
    iosFocused: "bubble.left.fill",
    android: "chat_bubble",
    web: "chat_bubble",
});

const devicesIcon = createTabIcon({
    ios: "iphone",
    android: "devices",
    web: "devices",
});

const settingsIcon = createTabIcon({
    ios: "gearshape",
    iosFocused: "gearshape.fill",
    android: "settings",
    web: "settings",
});

export default function AppLayout() {
    return (
        <AssistantStatusProvider>
            <Tabs
                screenOptions={{
                    headerShown: false,
                    tabBarHideOnKeyboard: true,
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
                        title: "Dashboard",
                        tabBarLabel: "Dashboard",
                        tabBarAccessibilityLabel: "Dashboard",
                        tabBarIcon: dashboardIcon,
                    }}
                />
                <Tabs.Screen
                    name="conversations"
                    options={{
                        title: "Conversations",
                        tabBarLabel: "Conversations",
                        tabBarAccessibilityLabel: "Conversations",
                        tabBarIcon: conversationsIcon,
                    }}
                />
                <Tabs.Screen
                    name="devices"
                    options={{
                        title: "Devices",
                        tabBarLabel: "Devices",
                        tabBarAccessibilityLabel: "Devices",
                        tabBarIcon: devicesIcon,
                    }}
                />
                <Tabs.Screen
                    name="settings"
                    options={{
                        title: "Settings",
                        tabBarLabel: "Settings",
                        tabBarAccessibilityLabel: "Settings",
                        tabBarIcon: settingsIcon,
                    }}
                />
            </Tabs>
        </AssistantStatusProvider>
    );
}
