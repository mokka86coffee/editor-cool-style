import { formatMs } from '../util/text';
import type { Task } from './types';

export class QueueReport {
    private rows: Task[] = [];
    private slowest = 0;
    private failed = 0;

    constructor(private keep = 200) {}

    push(task: Task) {
        this.rows.push(task);
        if (this.rows.length > this.keep) this.rows.shift();
        if (task.state === 'fail') this.failed++;
        this.slowest = Math.max(this.slowest, task.took || 0);
    }

    get count(): number {
        return this.rows.length;
    }

    average(): number {
        if (!this.rows.length) return 0;
        let sum = 0;
        for (const row of this.rows) sum += row.took || 0;
        return sum / this.rows.length;
    }

    failures(): Task[] {
        return this.rows.filter(row => row.state === 'fail');
    }

    summary(): string {
        const parts = [
            'задач: ' + this.count,
            'в среднем: ' + formatMs(this.average()),
            'самая долгая: ' + formatMs(this.slowest),
        ];
        if (this.failed) parts.push('ошибок: ' + this.failed);
        return parts.join(', ');
    }

    lines(max = 10): string[] {
        return this.rows.slice(-max).map(row => this.line(row));
    }

    private line(row: Task): string {
        const mark = row.state === 'fail' ? '✗' : '✓';
        return mark + ' ' + row.id + ' ' + formatMs(row.took || 0);
    }

    reset() {
        this.rows = [];
        this.slowest = 0;
        this.failed = 0;
    }
}
