import { requireNativeModule } from "expo";

export const AUREN_NATIVE_MODULE_NAME = "AurenNative";

let hasAttemptedLoad = false;
let cachedNativeModule = null;

export function getAurenNativeModule() {
    if (hasAttemptedLoad) {
        return cachedNativeModule;
    }

    hasAttemptedLoad = true;

    try {
        cachedNativeModule = requireNativeModule(AUREN_NATIVE_MODULE_NAME) ?? null;
    } catch {
        cachedNativeModule = null;
    }

    return cachedNativeModule;
}
