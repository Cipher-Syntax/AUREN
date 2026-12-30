import { Stack } from "expo-router";
import { colors } from "../../../constants/theme";

export const unstable_settings = {
    anchor: "index",
};

export default function ConversationsLayout() {
    return (
        <Stack
            screenOptions={{
                headerShown: false,
                contentStyle: { backgroundColor: colors.background },
            }}
        />
    );
}
