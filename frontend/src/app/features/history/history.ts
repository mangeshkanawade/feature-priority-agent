import { DatePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';

import { Api } from '../../core/api';
import { categoryClasses, complexityClasses, scoreTextClasses } from '../../core/badges';
import { LoadingPanel } from '../../core/loading-panel';
import { PipelineRunDetail, PipelineRunSummary } from '../../core/models';

@Component({
  selector: 'app-history',
  imports: [DatePipe, LoadingPanel],
  templateUrl: './history.html',
})
export class History {
  private readonly api = inject(Api);

  readonly runs = signal<PipelineRunSummary[]>([]);
  readonly loading = signal(true);
  readonly expandedId = signal<number | null>(null);
  readonly runDetails = signal<Record<number, PipelineRunDetail>>({});
  readonly loadingDetailId = signal<number | null>(null);

  protected readonly categoryClasses = categoryClasses;
  protected readonly complexityClasses = complexityClasses;
  protected readonly scoreTextClasses = scoreTextClasses;

  constructor() {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.api.listPipelineRuns().subscribe({
      next: (runs) => {
        this.runs.set(runs);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  toggleExpanded(id: number): void {
    const next = this.expandedId() === id ? null : id;
    this.expandedId.set(next);
    if (next !== null && !this.runDetails()[next]) {
      this.loadingDetailId.set(next);
      this.api.getPipelineRun(next).subscribe({
        next: (detail) => {
          this.runDetails.update((m) => ({ ...m, [next]: detail }));
          this.loadingDetailId.set(null);
        },
        error: () => this.loadingDetailId.set(null),
      });
    }
  }
}
