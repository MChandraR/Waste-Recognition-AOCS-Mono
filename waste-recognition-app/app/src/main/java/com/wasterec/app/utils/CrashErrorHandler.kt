package com.wasterec.app.utils

import android.content.Context
import android.os.Build
import android.util.Log
import com.wasterec.app.model.api_request.MobileLogRequest
import com.wasterec.app.repositories.MobileLogRepository
import java.io.PrintWriter
import java.io.StringWriter
import java.util.concurrent.atomic.AtomicBoolean

object CrashErrorHandler {
    private const val TAG = "CrashErrorHandler"
    private const val CRASH_SEND_TIMEOUT_MS = 1500L

    private val installed = AtomicBoolean(false)
    private val handlingCrash = AtomicBoolean(false)

    @Volatile
    private var appVersion: String? = null

    @Volatile
    private var repository: MobileLogRepository = MobileLogRepository()

    fun install(context: Context, logRepository: MobileLogRepository = MobileLogRepository()) {
        if (!installed.compareAndSet(false, true)) return

        repository = logRepository
        appVersion = resolveAppVersion(context)
        val defaultHandler = Thread.getDefaultUncaughtExceptionHandler()

        Thread.setDefaultUncaughtExceptionHandler { thread, throwable ->
            if (handlingCrash.compareAndSet(false, true)) {
                try {
                    val request = buildRequest(
                        logType = "CRASH",
                        message = throwable.message ?: throwable.javaClass.simpleName,
                        throwable = throwable,
                        screen = "Thread:${thread.name}",
                        userId = null
                    )
                    val senderThread = Thread {
                        repository.sendLogSync(request)
                    }
                    senderThread.start()
                    senderThread.join(CRASH_SEND_TIMEOUT_MS)
                } catch (e: Exception) {
                    Log.e(TAG, "Error while reporting crash: ${e.message}")
                }
            }
            defaultHandler?.uncaughtException(thread, throwable)
        }
    }

    fun reportError(
        message: String,
        throwable: Throwable? = null,
        screen: String? = null,
        userId: String? = null
    ) {
        val request = buildRequest(
            logType = "ERROR",
            message = message,
            throwable = throwable,
            screen = screen,
            userId = userId
        )
        repository.sendLogAsync(request)
    }

    internal fun buildRequest(
        logType: String,
        message: String,
        throwable: Throwable?,
        screen: String?,
        userId: String?
    ): MobileLogRequest {
        return MobileLogRequest(
            logType = logType,
            message = message,
            stackTrace = throwable?.let { stackTraceToString(it) },
            deviceInfo = mapOf(
                "manufacturer" to Build.MANUFACTURER,
                "model" to Build.MODEL,
                "os_version" to Build.VERSION.RELEASE,
                "sdk_int" to Build.VERSION.SDK_INT
            ),
            appVersion = appVersion,
            userId = userId,
            screen = screen,
            timestamp = System.currentTimeMillis()
        )
    }

    private fun stackTraceToString(throwable: Throwable): String {
        val sw = StringWriter()
        throwable.printStackTrace(PrintWriter(sw))
        return sw.toString()
    }

    private fun resolveAppVersion(context: Context): String? {
        return try {
            val packageInfo = context.packageManager.getPackageInfo(context.packageName, 0)
            packageInfo.versionName
        } catch (e: Exception) {
            null
        }
    }
}
