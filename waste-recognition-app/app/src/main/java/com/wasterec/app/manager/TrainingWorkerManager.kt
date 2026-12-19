package com.wasterec.app.manager

import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

/**
 * Global singleton worker that owns the active on-device training job.
 *
 * Guarantees one-shot execution per training session:
 * - While a training job is running, duplicate triggers are ignored.
 * - After a training job finishes, new triggers remain locked until the user
 *   is redirected back to Home (via [resetSessionForNextTraining]).
 */
object TrainingWorkerManager {

    private val lock = Any()
    private val workerScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    @Volatile
    private var activeJob: Job? = null

    @Volatile
    private var hasCompletedCurrentSession: Boolean = false

    /**
     * Returns true if a global training job is currently active (not yet completed or cancelled).
     */
    fun isTrainingRunning(): Boolean = synchronized(lock) {
        activeJob?.isActive == true
    }

    /**
     * Returns true if the current training session has already completed and is awaiting
     * redirect back to Home before another training session can begin.
     */
    fun hasCompletedSession(): Boolean = synchronized(lock) {
        hasCompletedCurrentSession
    }

    /**
     * Returns true only when no training job is running AND the previous session has been reset
     * (after redirecting back to Home).
     */
    fun canStartNewTraining(): Boolean = synchronized(lock) {
        activeJob?.isActive != true && !hasCompletedCurrentSession
    }

    /**
     * Starts [block] on the global worker scope only if no training job is currently running
     * and the current session has not already completed.
     *
     * @return true if a new training job was launched; false otherwise.
     */
    fun startTrainingIfIdle(
        dispatcher: CoroutineDispatcher = Dispatchers.IO,
        block: suspend CoroutineScope.() -> Unit
    ): Boolean = synchronized(lock) {
        if (activeJob?.isActive == true || hasCompletedCurrentSession) {
            return false
        }
        val job = workerScope.launch(dispatcher) {
            block()
        }
        activeJob = job
        job.invokeOnCompletion { cause ->
            synchronized(lock) {
                if (activeJob === job) {
                    activeJob = null
                    if (cause !is CancellationException) {
                        hasCompletedCurrentSession = true
                    }
                }
            }
        }
        return true
    }

    /**
     * Unlocks the worker for a new training session once the previous training has finished
     * and the user has been redirected back to the Home screen.
     * Does nothing if a training job is still actively running.
     */
    fun resetSessionForNextTraining() {
        synchronized(lock) {
            if (activeJob?.isActive != true) {
                hasCompletedCurrentSession = false
            }
        }
    }

    /**
     * Cancels the currently active training job (if any) and clears the session completion lock.
     */
    fun cancelActiveTraining() {
        val jobToCancel = synchronized(lock) {
            val current = activeJob
            activeJob = null
            hasCompletedCurrentSession = false
            current
        }
        jobToCancel?.cancel()
    }
}
