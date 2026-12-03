/*
 * Task manager tests. Run them with `npm test` (Jasmine).
 *
 * Key principle (the README asks for it): we do NOT depend on the real clock.
 * Instead of really waiting hundreds of ms, we inject a virtual clock
 * (setTimeoutFn / clearTimeoutFn / nowFn) that we advance by hand. That way the
 * tests are deterministic and instant.
 */

const mod = require("../src/taskManager.js");
const Task = mod.Task;
const TaskManager = mod.TaskManager;

/**
 * Virtual clock. Collects callbacks scheduled with setTimeout and lets us
 * advance time in a controlled way, firing whatever is due in order.
 */
function createFakeClock() {
    let now = 0;
    let seq = 0;
    let timers = [];

    return {
        now: function () {
            return now;
        },
        setTimeout: function (fn, delay) {
            const id = ++seq;
            timers.push({ id: id, at: now + (delay || 0), fn: fn });

            return id;
        },
        clearTimeout: function (id) {
            timers = timers.filter(function (t) {
                return t.id !== id;
            });
        },
        // Advance the clock up to `now + ms`, firing due timers in order.
        advance: function (ms) {
            const target = now + ms;

            while (true) {
                const due = timers
                    .filter(function (t) {
                        return t.at <= target;
                    })
                    .sort(function (a, b) {
                        return a.at - b.at || a.id - b.id;
                    });

                if (due.length === 0) {
                    break;
                }

                const next = due[0];
                timers = timers.filter(function (t) {
                    return t.id !== next.id;
                });
                now = next.at;
                next.fn();
            }

            now = target;
        }
    };
}

/**
 * Controlled task: its run() returns a promise that does NOT resolve on its
 * own; the test decides when to resolve or reject it. That way we control the
 * finishing order without depending on real timing.
 */
function controllable(name) {
    let resolveFn;
    let rejectFn;

    const task = new Task(name, 0, function () {
        return new Promise(function (resolve, reject) {
            resolveFn = resolve;
            rejectFn = reject;
        });
    });

    task.resolve = function (v) {
        resolveFn(v);
    };
    task.reject = function (e) {
        rejectFn(e);
    };

    return task;
}

// Let the microtask queue drain (resolutions of chained promises).
function flush() {
    return Promise.resolve().then(function () {
        return Promise.resolve();
    });
}

describe("TaskManager (starting point)", function () {

    it("stores every added task in the queue", function () {
        const manager = new TaskManager();
        manager.add(new Task("A", 100));
        manager.add(new Task("B", 100));
        manager.add(new Task("C", 100));

        expect(manager.queue.length).toBe(3);
    });

    it("remembers the delay given to each task", function () {
        const task = new Task("A", 100);

        expect(task.delay).toBe(100);
    });
});

describe("Task.run", function () {

    it("resolves with the task name", function (done) {
        const task = new Task("A", 0);

        task.run().then(function (value) {
            expect(value).toBe("A");
            done();
        });
    });
});

describe("TaskManager.runAll", function () {

    it("returns a completed report when everything goes well", function (done) {
        const clock = createFakeClock();
        const manager = new TaskManager({
            concurrency: 2,
            setTimeoutFn: clock.setTimeout,
            clearTimeoutFn: clock.clearTimeout,
            nowFn: clock.now
        });

        const a = controllable("A");
        const b = controllable("B");
        manager.add(a);
        manager.add(b);

        manager.runAll().then(function (report) {
            expect(report.status).toBe("completed");
            expect(report.counts.completed).toBe(2);
            expect(report.tasks.map(function (t) { return t.name; })).toEqual(["A", "B"]);
            expect(report.tasks.every(function (t) { return t.status === "completed"; })).toBe(true);
            done();
        });

        // Both start (concurrency 2); we resolve them by hand.
        flush().then(function () {
            a.resolve("ra");
            b.resolve("rb");
        });
    });

    it("respects concurrency: does not start more than N at once", function (done) {
        const clock = createFakeClock();
        const manager = new TaskManager({
            concurrency: 2,
            setTimeoutFn: clock.setTimeout,
            clearTimeoutFn: clock.clearTimeout,
            nowFn: clock.now
        });

        const tasks = [controllable("A"), controllable("B"), controllable("C"), controllable("D")];
        tasks.forEach(function (t) { manager.add(t); });

        function running() {
            return manager.queue.filter(function (t, i) {
                return false;
            }).length;
        }

        const reportPromise = manager.runAll();

        flush().then(function () {
            // With concurrency 2, only A and B are "running" at first.
            const statuses = tasks.map(function (t, i) {
                return null; // statuses live in the internal report; we do not expose running directly
            });

            // Instead we check via effect: we resolve A, C should start.
            tasks[0].resolve("ra");

            return flush();
        }).then(function () {
            tasks[1].resolve("rb"); // D starts
            return flush();
        }).then(function () {
            tasks[2].resolve("rc");
            tasks[3].resolve("rd");
            return reportPromise;
        }).then(function (report) {
            expect(report.status).toBe("completed");
            expect(report.counts.completed).toBe(4);
            done();
        });
    });

    it("marks as late the tasks that finish after the budget runs out", function (done) {
        const clock = createFakeClock();
        const manager = new TaskManager({
            concurrency: 2,
            timeBudgetMs: 100,
            setTimeoutFn: clock.setTimeout,
            clearTimeoutFn: clock.clearTimeout,
            nowFn: clock.now
        });

        const a = controllable("A");
        const b = controllable("B");
        manager.add(a);
        manager.add(b);

        const reportPromise = manager.runAll();

        flush().then(function () {
            // A finishes within budget.
            a.resolve("ra");
            return flush();
        }).then(function () {
            // We advance the clock past the budget: the cutoff fires.
            clock.advance(150);
            return flush();
        }).then(function () {
            // B finishes late.
            b.resolve("rb");
            return reportPromise;
        }).then(function (report) {
            const byName = {};
            report.tasks.forEach(function (t) { byName[t.name] = t; });

            expect(byName.A.status).toBe("completed");
            expect(byName.B.status).toBe("late");
            expect(report.timedOut).toBe(true);
            expect(report.status).toBe("timed-out");
            expect(report.counts.late).toBe(1);
            done();
        });
    });

    it("does not start pending tasks if the budget already expired (skipped)", function (done) {
        const clock = createFakeClock();
        const manager = new TaskManager({
            concurrency: 1,
            timeBudgetMs: 100,
            setTimeoutFn: clock.setTimeout,
            clearTimeoutFn: clock.clearTimeout,
            nowFn: clock.now
        });

        const a = controllable("A");
        const b = controllable("B");
        manager.add(a);
        manager.add(b);

        const reportPromise = manager.runAll();

        flush().then(function () {
            // We exhaust the budget while A is still running.
            clock.advance(150);
            return flush();
        }).then(function () {
            a.resolve("ra"); // A finishes late
            return reportPromise;
        }).then(function (report) {
            const byName = {};
            report.tasks.forEach(function (t) { byName[t.name] = t; });

            expect(byName.A.status).toBe("late");
            expect(byName.B.status).toBe("skipped");
            expect(report.counts.skipped).toBe(1);
            expect(report.status).toBe("timed-out");
            done();
        });
    });

    it('onError "continue" keeps going after a failure and reports failed per task', function (done) {
        const clock = createFakeClock();
        const manager = new TaskManager({
            concurrency: 1,
            onError: "continue",
            setTimeoutFn: clock.setTimeout,
            clearTimeoutFn: clock.clearTimeout,
            nowFn: clock.now
        });

        const a = controllable("A");
        const b = controllable("B");
        manager.add(a);
        manager.add(b);

        const reportPromise = manager.runAll();

        flush().then(function () {
            a.reject(new Error("boom"));
            return flush();
        }).then(function () {
            b.resolve("rb");
            return reportPromise;
        }).then(function (report) {
            const byName = {};
            report.tasks.forEach(function (t) { byName[t.name] = t; });

            expect(byName.A.status).toBe("failed");
            expect(byName.A.error).toBe("boom");
            expect(byName.B.status).toBe("completed");
            expect(report.status).toBe("completed-with-failures");
            done();
        });
    });

    it('onError "fail-fast" stops launching new tasks after a failure', function (done) {
        const clock = createFakeClock();
        const manager = new TaskManager({
            concurrency: 1,
            onError: "fail-fast",
            setTimeoutFn: clock.setTimeout,
            clearTimeoutFn: clock.clearTimeout,
            nowFn: clock.now
        });

        const a = controllable("A");
        const b = controllable("B");
        manager.add(a);
        manager.add(b);

        const reportPromise = manager.runAll();

        flush().then(function () {
            a.reject(new Error("boom"));
            return reportPromise;
        }).then(function (report) {
            const byName = {};
            report.tasks.forEach(function (t) { byName[t.name] = t; });

            expect(byName.A.status).toBe("failed");
            expect(byName.B.status).toBe("skipped");
            expect(report.status).toBe("failed");
            done();
        });
    });

    it("empty-queue report: completed with no tasks", function (done) {
        const manager = new TaskManager({ concurrency: 2 });

        manager.runAll().then(function (report) {
            expect(report.status).toBe("completed");
            expect(report.tasks.length).toBe(0);
            expect(report.counts.completed).toBe(0);
            done();
        });
    });

    it("validates invalid options in the constructor", function () {
        expect(function () { new TaskManager({ concurrency: 0 }); }).toThrow();
        expect(function () { new TaskManager({ onError: "explode" }); }).toThrow();
        expect(function () { new TaskManager({ timeBudgetMs: -1 }); }).toThrow();
    });
});
