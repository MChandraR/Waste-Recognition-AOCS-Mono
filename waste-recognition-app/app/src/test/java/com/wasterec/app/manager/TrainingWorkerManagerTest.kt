package com.wasterec.app.manager

import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

class TrainingWorkerManagerTest {

    @After
    fun tearDown() {
        TrainingWorkerManager.cancelActiveTraining()
    }

    @Test
    fun startTrainingIfIdle_blocksDuplicateTriggerWhileRunning() = runBlocking {
        val startedGate = CompletableDeferred<Unit>()
        val finishGate = CompletableDeferred<Unit>()
        val executions = AtomicInteger(0)

        val firstStarted = TrainingWorkerManager.startTrainingIfIdle(Dispatchers.Default) {
            executions.incrementAndGet()
            startedGate.complete(Unit)
            finishGate.await()
        }

        assertTrue(firstStarted)
        startedGate.await()
        assertTrue(TrainingWorkerManager.isTrainingRunning())

        // Simulate TrainingView re-render calling start again while first job is still running
        val secondStarted = TrainingWorkerManager.startTrainingIfIdle(Dispatchers.Default) {
            executions.incrementAndGet()
        }

        assertFalse(secondStarted)
        assertEquals(1, executions.get())

        // Release first job and wait until worker finishes
        finishGate.complete(Unit)
        var attempts = 0
        while (TrainingWorkerManager.isTrainingRunning() && attempts < 50) {
            delay(20)
            attempts++
        }
        assertFalse(TrainingWorkerManager.isTrainingRunning())
        assertTrue(TrainingWorkerManager.hasCompletedSession())
        assertFalse(TrainingWorkerManager.canStartNewTraining())

        // Still on TrainingView (not yet redirected to Home) -> must remain blocked!
        val blockedBeforeHome = TrainingWorkerManager.startTrainingIfIdle(Dispatchers.Default) {
            executions.incrementAndGet()
        }
        assertFalse(blockedBeforeHome)
        assertEquals(1, executions.get())

        // User is redirected back to Home -> session resets and next training is allowed
        TrainingWorkerManager.resetSessionForNextTraining()
        assertTrue(TrainingWorkerManager.canStartNewTraining())

        val thirdDone = CompletableDeferred<Unit>()
        val thirdStarted = TrainingWorkerManager.startTrainingIfIdle(Dispatchers.Default) {
            executions.incrementAndGet()
            thirdDone.complete(Unit)
        }
        assertTrue(thirdStarted)
        thirdDone.await()
        assertEquals(2, executions.get())
    }

    @Test
    fun resetSessionForNextTraining_doesNotUnlockWhileRunning(): Unit = runBlocking {
        val startedGate = CompletableDeferred<Unit>()
        val finishGate = CompletableDeferred<Unit>()

        val started = TrainingWorkerManager.startTrainingIfIdle(Dispatchers.Default) {
            startedGate.complete(Unit)
            finishGate.await()
        }
        assertTrue(started)
        startedGate.await()

        // Calling reset while active must not allow duplicate run
        TrainingWorkerManager.resetSessionForNextTraining()
        assertFalse(TrainingWorkerManager.canStartNewTraining())
        val duplicate = TrainingWorkerManager.startTrainingIfIdle(Dispatchers.Default) {}
        assertFalse(duplicate)

        finishGate.complete(Unit)
    }

    @Test
    fun startTrainingIfIdle_isThreadSafeUnderConcurrentCalls() {
        val threadCount = 8
        val startLatch = CountDownLatch(1)
        val doneLatch = CountDownLatch(threadCount)
        val finishGate = CompletableDeferred<Unit>()
        val startedCount = AtomicInteger(0)
        val executionCount = AtomicInteger(0)

        val threads = List(threadCount) {
            Thread {
                startLatch.await()
                val started = TrainingWorkerManager.startTrainingIfIdle(Dispatchers.Default) {
                    executionCount.incrementAndGet()
                    finishGate.await()
                }
                if (started) {
                    startedCount.incrementAndGet()
                }
                doneLatch.countDown()
            }
        }
        threads.forEach { it.start() }
        startLatch.countDown()
        assertTrue(doneLatch.await(5, TimeUnit.SECONDS))

        assertEquals(1, startedCount.get())
        finishGate.complete(Unit)
    }
}
