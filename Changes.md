# Changelog

## [2026-12-26] - Mobile Crash & Error Log Handler, Backend API & Monitoring Tab
- **Issue**: [#57](https://github.com/MChandraR/Waste-Recognition-AOCS-Mono/issues/57) | **PR**: [#58](https://github.com/MChandraR/Waste-Recognition-AOCS-Mono/pull/58)
- **Backend (`waste-resognition-server`)**:
  - Menambahkan endpoint `POST /api/logs/mobile` dan `GET /api/logs/mobile` dengan Layered Architecture (`MobileLogRoute` -> `MobileLogController` -> `MobileLogService` -> `MobileLogRepository`) ke koleksi MongoDB `mobile_error_logs`.
- **Android (`waste-recognition-app`)**:
  - Menambahkan `CrashErrorHandler` (`Thread.UncaughtExceptionHandler` + `reportError(...)`), `MobileLogRequest`, `MobileLogService`, dan `MobileLogRepository`, diinisialisasi di `MainActivity.onCreate`.
- **Web Monitoring (`waste-recognition-monitoring`)**:
  - Menambahkan tab **Error Logs** (`MobileLogs.tsx`) dengan filter tipe (`CRASH` / `ERROR`), pencarian, refresh, dan detail expandable untuk `device_info` & `stack_trace`.
