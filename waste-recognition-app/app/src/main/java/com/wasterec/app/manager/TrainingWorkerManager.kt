package com.wasterec.app.manager

import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

/**
 * Global singleton worker that owns the active on-device training job.
 *
 * Survives Compose recomposition and navigation re-entry on [com.wasterec.app.feature.training.view.TrainingView],
 * guaranteeing that at most one training job executes at a time.
 */
object TrainingWorkerManager {

    private val lock = Any()
    private val workerScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    @Volatile
    private var activeJob: Job? = null

    /**
     * Returns true if a global training job is currently active (not yet completed or cancelled).
     */
    fun isTrainingRunning(): Boolean = synchronized(lock) {
        activeJob?.isActive == true
    }

    /**
     * Starts [block] on the global worker scope only if no training job is currently running.
     *
     * @return true if a new training job was launched; false if a job is already running.
     */
    fun startTrainingIfIdle(
        dispatcher: CoroutineDispatcher = Dispatchers.IO,
        block: suspend CoroutineScope.() -> Unit
    ): Boolean = synchronized(lock) {
        if (activeJob?.isActive == true) {
            return false
        }
        val job = workerScope.launch(dispatcher) {
            block()
        }
        activeJob = job
        job.invokeOnCompletion {
            synchronized(lock) {
                if (activeJob === job) {
                    activeJob = null
                }
            }
        }
        return true
    }

    /**
     * Cancels the currently active training job, if any.
     */
    fun cancelActiveTraining() {
        val jobToCancel = synchronized(lock) {
            val current = activeJob
            activeJob = null
            current
        }
        jobToCancel?.cancel()
    }
}
