package com.auren.native.bridge

import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

class AurenModule : Module() {
    companion object {
        private const val MODULE_NAME = "AurenNative"
        private const val MODULE_PACKAGE = "com.auren.native"
        private const val MODULE_VERSION = "1.0.0"
        private const val PLATFORM = "android"
        private const val RESPONDED_BY = "AurenNative"
    }

    private fun isReactContextAttached(): Boolean {
        return try {
            appContext.reactContext != null
        } catch (error: Exception) {
            false
        }
    }

    override fun definition() = ModuleDefinition {
        Name(MODULE_NAME)

        Function("isAvailable") {
            isReactContextAttached()
        }

        AsyncFunction("getModuleInfo") {
            mapOf(
                "name" to MODULE_NAME,
                "modulePackage" to MODULE_PACKAGE,
                "version" to MODULE_VERSION,
                "platform" to PLATFORM,
                "available" to isReactContextAttached()
            )
        }

        AsyncFunction("ping") { message: String ->
            mapOf(
                "message" to message,
                "respondedBy" to RESPONDED_BY
            )
        }
    }
}
