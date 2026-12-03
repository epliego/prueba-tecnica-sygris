/*
 * Tests that ship with the module. `pnpm test` runs them.
 */

const mod = require("../src/taskManager.js");
const Task = mod.Task;
const TaskManager = mod.TaskManager;

describe("TaskManager", function () {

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
