export const colors = {
    background: "#090909",
    surface: "#111111",
    surfaceSecondary: "#181818",
    surfaceTertiary: "#222222",
    border: "#2A2A2A",
    borderStrong: "#404040",
    textPrimary: "#FFFFFF",
    textSecondary: "#B3B3B3",
    textTertiary: "#777777",
    textDisabled: "#505050",
    iconPrimary: "#FFFFFF",
    iconSecondary: "#A3A3A3",
    iconDisabled: "#555555",
    accent: "#FFFFFF",
    accentHover: "#E5E5E5",
    accentPressed: "#CCCCCC",
    accentForeground: "#090909",
    focusRing: "#FFFFFF",
    selection: "#FFFFFF33",
    overlay: "#000000B3",
    stateSuccess: "#FFFFFF",
    stateWarning: "#B3B3B3",
    stateError: "#FFFFFF",
    stateInfo: "#A3A3A3",
    stateInactive: "#555555",
    stateActive: "#FFFFFF",
    aiPrimary: "#FFFFFF",
    aiSecondary: "#B3B3B3",
    aiMuted: "#404040",
    aiGlow: "#FFFFFF26",
    aiSpeaking: "#FFFFFF",
    aiListening: "#D9D9D9",
    aiProcessing: "#A3A3A3",
    aiIdle: "#555555",
};

export const spacing = {
    xs: 4,
    sm: 8,
    md: 12,
    lg: 16,
    xl: 20,
    "2xl": 24,
    "3xl": 32,
    "4xl": 40,
    "5xl": 48,
};

export const radii = {
    none: 0,
    xs: 4,
    sm: 8,
    md: 12,
    lg: 16,
    xl: 24,
    "2xl": 32,
    full: 9999,
};

export const typography = {
    fontFamily: {
        primary: "Inter",
        mono: "JetBrains Mono",
    },
    fontSize: {
        xs: 12,
        sm: 14,
        base: 16,
        lg: 18,
        xl: 20,
        "2xl": 24,
        "3xl": 30,
    },
    fontWeight: {
        regular: "400",
        medium: "500",
        semibold: "600",
        bold: "700",
    },
    lineHeight: {
        tight: 1.2,
        normal: 1.5,
        relaxed: 1.7,
    },
};

export const shadows = {
    sm: {
        shadowColor: "#000000",
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.25,
        shadowRadius: 4,
        elevation: 2,
    },
    md: {
        shadowColor: "#000000",
        shadowOffset: { width: 0, height: 4 },
        shadowOpacity: 0.4,
        shadowRadius: 8,
        elevation: 4,
    },
    lg: {
        shadowColor: "#000000",
        shadowOffset: { width: 0, height: 8 },
        shadowOpacity: 0.5,
        shadowRadius: 16,
        elevation: 8,
    },
};

export const opacity = {
    disabled: 0.4,
    muted: 0.6,
    hover: 0.08,
    pressed: 0.14,
};

export function lineHeightFor(fontSize, ratio = typography.lineHeight.normal) {
    return Math.round(fontSize * ratio);
}
