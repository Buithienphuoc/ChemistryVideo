import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { interval, startWith, switchMap } from 'rxjs';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { JobStatus, Topic, VideoJob, VideoService } from './video.service';

const STAGES: JobStatus[] = ['queued', 'planning', 'rendering', 'narrating', 'composing', 'validating', 'completed'];

const STAGE_LABEL: Record<JobStatus, string> = {
  queued: 'Queued',
  planning: 'Writing script',
  rendering: 'Drawing scenes',
  narrating: 'Recording voice',
  composing: 'Editing video',
  validating: 'Quality check',
  completed: 'Ready',
  failed: 'Failed',
};

@Component({
  selector: 'app-root',
  imports: [FormsModule, DatePipe, DecimalPipe],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  private api = inject(VideoService);
  private destroyRef = inject(DestroyRef);

  protected readonly stages = STAGES;
  protected readonly label = STAGE_LABEL;
  protected readonly topics = signal<Topic[]>([]);
  protected readonly jobs = signal<VideoJob[]>([]);
  protected readonly selectedId = signal<string | null>(null);
  protected readonly query = signal('');
  protected readonly submitting = signal(false);
  protected readonly apiError = signal<string | null>(null);

  protected readonly selected = computed(() => {
    const id = this.selectedId();
    return this.jobs().find((j) => j.id === id) ?? null;
  });

  constructor() {
    this.api.topics().subscribe({ next: (t) => this.topics.set(t), error: () => this.apiError.set('Cannot reach the API on port 8000. Is the backend running?') });
    interval(1500)
      .pipe(startWith(0), switchMap(() => this.api.list()), takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (jobs) => {
          this.apiError.set(null);
          this.jobs.set(jobs);
          if (!this.selectedId() && jobs.length) this.selectedId.set(jobs[0].id);
        },
        error: () => this.apiError.set('Cannot reach the API on port 8000. Is the backend running?'),
      });
  }

  protected pick(t: Topic): void { this.query.set(t.example_query); }

  protected submit(): void {
    const q = this.query().trim();
    if (q.length < 3) return;
    this.submitting.set(true);
    this.api.create(q).subscribe({
      next: (job) => {
        this.jobs.update((js) => [job, ...js]);
        this.selectedId.set(job.id);
        this.query.set('');
        this.submitting.set(false);
      },
      error: () => { this.apiError.set('Could not create the request.'); this.submitting.set(false); },
    });
  }

  protected stageState(job: VideoJob, stage: JobStatus): 'done' | 'active' | 'todo' | 'failed' {
    if (job.status === 'failed') {
      const reached = job.history.some((h) => h.status === stage);
      const last = job.history.filter((h) => h.status !== 'failed').at(-1)?.status;
      if (stage === last) return 'failed';
      return reached ? 'done' : 'todo';
    }
    const cur = STAGES.indexOf(job.status);
    const i = STAGES.indexOf(stage);
    if (job.status === 'completed' || i < cur) return 'done';
    return i === cur ? 'active' : 'todo';
  }
}
