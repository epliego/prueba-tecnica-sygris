/*
 * Asynchronous task manager with controlled concurrency, a time budget for the
 * whole queue, and an execution report.
 */

/**
 * A unit of work.
 *
 * @param {string} name   Human-readable identifier of the task.
 * @param {number} delay  Milliseconds the default implementation (run) takes to
 *                        resolve.
 * @param {function():Promise} [work]  Optional real work. If provided, run()
 *                        invokes it and returns its promise. If not, run()
 *                        simulates work that resolves with `name` after `delay` ms.
 */
function Task(name, delay, work) {
    this.name = name;
    this.delay = delay;
    this.work = typeof work === "function" ? work : null;
}

Task.prototype.run = function () {
    if (this.work) {
        const self = this;

        return new Promise(function (resolve, reject) {
            try {
                resolve(self.work());
            } catch (err) {
                reject(err);
            }
        });
    }

    const name = this.name;
    const delay = this.delay;

    return new Promise(function (resolve) {
        setTimeout(function () {
            resolve(name);
        }, delay);
    });
};

/**
 * @param {object} [options]
 * @param {number}   [options.concurrency=Infinity]  Maximum tasks running at once.
 * @param {number}   [options.timeBudgetMs=Infinity] Time budget for the whole queue.
 * @param {string}   [options.onError="continue"]    Failure policy: "continue" | "fail-fast".
 * @param {function} [options.setTimeoutFn]          Timer injection (tests without a real clock).
 * @param {function} [options.clearTimeoutFn]        Timer-cancel injection.
 * @param {function} [options.nowFn]                 Clock injection (Date.now by default).
 */
function TaskManager(options) {
    options = options || {};

    let concurrency = options.concurrency;
    if (concurrency === undefined || concurrency === null) {
        concurrency = Infinity;
    }
    if (typeof concurrency !== "number" || concurrency < 1 || Number.isNaN(concurrency)) {
        throw new Error("concurrency must be a number >= 1");
    }

    let timeBudgetMs = options.timeBudgetMs;
    if (timeBudgetMs === undefined || timeBudgetMs === null) {
        timeBudgetMs = Infinity;
    }
    if (typeof timeBudgetMs !== "number" || timeBudgetMs < 0 || Number.isNaN(timeBudgetMs)) {
        throw new Error("timeBudgetMs must be a number >= 0");
    }

    const onError = options.onError || "continue";
    if (onError !== "continue" && onError !== "fail-fast") {
        throw new Error('onError must be "continue" or "fail-fast"');
    }

    this.queue = [];
    this.concurrency = concurrency;
    this.timeBudgetMs = timeBudgetMs;
    this.onError = onError;

    // Injectable seams so time control can be tested without a real clock.
    this._setTimeout = options.setTimeoutFn || setTimeout;
    this._clearTimeout = options.clearTimeoutFn || clearTimeout;
    this._now = options.nowFn || Date.now;
}

TaskManager.prototype.add = function (task) {
    if (!task || typeof task.run !== "function") {
        throw new Error("add(task) requires a task with a run() method");
    }

    this.queue.push(task);

    return this;
};

/**
 * Runs the queue respecting concurrency and the time budget.
 *
 * @returns {Promise<object>} Promise that resolves to an execution report:
 *   {
 *     status: "completed" | "completed-with-failures" | "timed-out" | "failed",
 *     startedAt, finishedAt, durationMs,
 *     timedOut: boolean,
 *     counts: { completed, failed, late, skipped },
 *     tasks: [ { name, status, value?, error?, durationMs } ]
 *   }
 *
 * Per-task statuses:
 *   "completed" : finished fine within budget.
 *   "failed"    : its run() rejected.
 *   "late"      : finished, but after the queue budget ran out.
 *   "skipped"   : never started (budget exhausted, or fail-fast after a failure).
 */
TaskManager.prototype.runAll = function () {
    const self = this;
    const tasks = this.queue.slice();

    const startedAt = this._now();
    const deadline = this.timeBudgetMs === Infinity ? Infinity : startedAt + this.timeBudgetMs;

    return new Promise(function (resolve) {
        // Per-task report, in the same order they were enqueued.
        const results = tasks.map(function (task, index) {
            return {
                name: task && task.name !== undefined ? task.name : "task-" + index,
                status: "pending",
                durationMs: 0
            };
        });

        let nextIndex = 0;
        let running = 0;
        let settledCount = 0;
        let timedOut = false;
        let aborted = false; // fail-fast: do not start anything else.
        let budgetTimer = null;
        let done = false;

        function finish() {
            if (done) {
                return;
            }
            done = true;

            if (budgetTimer !== null) {
                self._clearTimeout(budgetTimer);
                budgetTimer = null;
            }

            const counts = { completed: 0, failed: 0, late: 0, skipped: 0 };
            results.forEach(function (r) {
                if (counts[r.status] !== undefined) {
                    counts[r.status] += 1;
                }
            });

            let status;
            if (counts.failed > 0 && self.onError === "fail-fast") {
                status = "failed";
            } else if (timedOut || counts.late > 0 || counts.skipped > 0) {
                status = "timed-out";
            } else if (counts.failed > 0) {
                status = "completed-with-failures";
            } else {
                status = "completed";
            }

            const finishedAt = self._now();

            resolve({
                status: status,
                startedAt: startedAt,
                finishedAt: finishedAt,
                durationMs: finishedAt - startedAt,
                timedOut: timedOut,
                counts: counts,
                tasks: results
            });
        }

        function maybeFinish() {
            // We close when nothing is running and, on top of that, we are not
            // going to start more: either the queue is done, we were aborted
            // (fail-fast), or the budget ran out (timedOut).
            const noMoreToLaunch = nextIndex >= tasks.length || aborted || timedOut;

            if (running === 0 && noMoreToLaunch) {
                // Mark whatever never started as skipped.
                for (let i = nextIndex; i < tasks.length; i++) {
                    if (results[i].status === "pending") {
                        results[i].status = "skipped";
                    }
                }

                finish();
            }
        }

        function onBudgetExpired() {
            timedOut = true;
            // We do not kill in-flight tasks (you cannot cancel an arbitrary
            // Promise); we stop starting new ones and any still alive will be
            // marked "late" when they resolve.
            maybeFinish();
        }

        function launchNext() {
            while (running < self.concurrency && nextIndex < tasks.length && !aborted) {
                if (self._now() >= deadline) {
                    // Budget exhausted: do not start any more.
                    if (!timedOut) {
                        timedOut = true;
                    }
                    break;
                }

                startTask(nextIndex);
                nextIndex += 1;
            }

            maybeFinish();
        }

        function startTask(index) {
            const task = tasks[index];
            const record = results[index];
            const taskStart = self._now();

            record.status = "running";
            running += 1;

            task.run().then(
                function (value) {
                    settle(index, taskStart, "ok", value, null);
                },
                function (err) {
                    settle(index, taskStart, "error", undefined, err);
                }
            );
        }

        function settle(index, taskStart, outcome, value, err) {
            const record = results[index];
            record.durationMs = self._now() - taskStart;

            if (outcome === "error") {
                record.status = "failed";
                record.error = err instanceof Error ? err.message : String(err);

                if (self.onError === "fail-fast") {
                    aborted = true;
                }
            } else {
                // If the queue already ran out of budget, the task is late.
                const finishedTime = self._now();
                record.status = finishedTime > deadline ? "late" : "completed";
                record.value = value;
            }

            running -= 1;
            settledCount += 1;

            if (aborted) {
                maybeFinish();
            } else {
                launchNext();
            }
        }

        // Edge case: empty queue.
        if (tasks.length === 0) {
            finish();
            return;
        }

        // Edge case: budget 0 -> nothing starts.
        if (deadline !== Infinity && startedAt >= deadline) {
            timedOut = true;
            maybeFinish();
            return;
        }

        // Schedule the whole-queue budget cutoff.
        if (self.timeBudgetMs !== Infinity) {
            budgetTimer = self._setTimeout(onBudgetExpired, self.timeBudgetMs);
        }

        launchNext();
    });
};

/**
 * Builds a human-readable summary of the report for the manual demo.
 */
async function formatReport(report) {
    // Yield a microtask so we do not block the console on large reports.
    await Promise.resolve();

    const header = "Overall status: " + report.status + " (" + report.durationMs + "ms)";
    const rows = report.tasks.map((t) => {
        return "  - " + t.name + ": " + t.status + " (" + t.durationMs + "ms)";
    });

    return [header].concat(rows).join("\n");
}

module.exports = { Task: Task, TaskManager: TaskManager };

// Manual demo: only when running `node src/taskManager.js`, not when imported.
if (require.main === module) {
    const manager = new TaskManager({ concurrency: 2, timeBudgetMs: 1200, onError: "continue" });
    manager.add(new Task("A", 500));
    manager.add(new Task("B", 500));
    manager.add(new Task("C", 500));
    manager.add(new Task("D", 500));

    manager.runAll().then((report) => {
        formatReport(report).then((text) => {
            console.log(text);
        });
    });
}
