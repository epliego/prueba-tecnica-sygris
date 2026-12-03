/*
 * Legacy task runner. It runs tasks asynchronously, but it does not behave the
 * way a serious runner should and it is missing capabilities the README asks
 * for. Run `node src/taskManager.js` to see what it currently does.
 */

function Task(name, delay) {
    this.name = name;
    this.delay = delay;
}

Task.prototype.run = function () {
    console.log("Task " + this.name + " started");
    return new Promise(function (resolve) {
        setTimeout(function () {
            console.log("Task " + this.name + " finished");
            resolve(this.name);
        }, this.delay);
    });
};

function TaskManager() {
    this.queue = [];
}

TaskManager.prototype.add = function (task) {
    this.queue.push(task);
};

TaskManager.prototype.runAll = function () {
    for (let i = 0; i < this.queue.length; i++) {
        this.queue[i].run().then(function () {
            // nothing
        });
    }
};

const manager = new TaskManager();
manager.add(new Task("A", 500));
manager.add(new Task("B", 500));
manager.add(new Task("C", 500));

manager.runAll();
