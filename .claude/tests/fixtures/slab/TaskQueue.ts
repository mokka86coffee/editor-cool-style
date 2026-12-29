import { Clock } from '../util/clock';
import { Emitter } from '../util/emitter';
import type { Task, TaskState } from './types';
import { QueueReport } from './QueueReport';

export class TaskQueue {
    private tasks = new Map<string, Task>();
    private order: string[] = [];
    private running = 0;
    readonly events = new Emitter<TaskState>();

    constructor(private clock: Clock, private limit = 4, private report?: QueueReport) {
        this.tick = this.tick.bind(this);
    }

    get size(): number {
        return this.order.length;
    }

    add(task: Task): string {
        const id = task.id || this.nextId();
        this.tasks.set(id, { ...task, id, state: 'wait', at: this.clock.now() });
        this.order.push(id);
        this.tell(id);
        this.tick();
        return id;
    }

    cancel(id: string): boolean {
        const task = this.tasks.get(id);
        if (!task || task.state === 'done') return false;
        task.state = 'cancel';
        this.drop(id);
        this.tell(id);
        return true;
    }

    isBusy(): boolean {
        return this.running >= this.limit;
    }

    private nextId(): string {
        return 't' + (this.tasks.size + 1) + '-' + this.clock.now().toString(36);
    }

    private tick() {
        while (!this.isBusy()) {
            const id = this.order.find(x => this.tasks.get(x)!.state === 'wait');
            if (!id) return;
            this.run(id);
        }
    }

    private async run(id: string) {
        const task = this.tasks.get(id)!;
        task.state = 'run';
        this.running++;
        this.tell(id);
        try {
            task.result = await task.work();
            task.state = 'done';
        } catch (e) {
            task.error = String(e);
            task.state = 'fail';
        }
        this.running--;
        this.finish(id);
    }

    private finish(id: string) {
        const task = this.tasks.get(id)!;
        task.took = this.clock.now() - task.at;
        if (this.report) this.report.push(task);
        this.drop(id);
        this.tell(id);
        this.tick();
    }

    private drop(id: string) {
        const i = this.order.indexOf(id);
        if (i >= 0) this.order.splice(i, 1);
    }

    private tell(id: string) {
        const task = this.tasks.get(id);
        if (task) this.events.emit(task.state, task);
    }
}
