import { CurrencyPipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';

import {
  categoryClasses,
  complexityClasses,
  scoreBorderClasses,
  scoreTextClasses,
  sourceChannelClasses,
  statusClasses,
} from '../../core/badges';
import { Api } from '../../core/api';
import { FeatureStatus, Roadmap } from '../../core/models';

@Component({
  selector: 'app-roadmap',
  imports: [CurrencyPipe],
  templateUrl: './roadmap.html',
})
export class RoadmapPage {
  private readonly api = inject(Api);

  readonly roadmap = signal<Roadmap | null>(null);
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);
  readonly totalFeatureCount = signal(0);
  readonly exportingCsv = signal(false);
  readonly exportingJson = signal(false);

  readonly selectedSprint = signal<number | null>(null);
  readonly selectedCategory = signal<string | null>(null);
  readonly selectedComplexity = signal<string | null>(null);
  readonly selectedStatus = signal<FeatureStatus | null>(null);

  readonly scheduledCount = computed(() => this.roadmap()?.items.length ?? 0);

  readonly categories = computed(() => [
    ...new Set((this.roadmap()?.items ?? []).map((i) => i.feature.category).filter((c): c is string => !!c)),
  ]);
  readonly complexities = computed(() =>
    ['Low', 'Medium', 'High', 'Very High'].filter((c) => (this.roadmap()?.items ?? []).some((i) => i.feature.complexity === c)),
  );
  readonly statuses = computed(() => [...new Set((this.roadmap()?.items ?? []).map((i) => i.feature.status))]);

  protected readonly categoryClasses = categoryClasses;
  protected readonly complexityClasses = complexityClasses;
  protected readonly scoreTextClasses = scoreTextClasses;
  protected readonly scoreBorderClasses = scoreBorderClasses;
  protected readonly statusClasses = statusClasses;
  protected readonly sourceChannelClasses = sourceChannelClasses;

  constructor() {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set(null);
    this.api.getLatestRoadmap().subscribe({
      next: (roadmap) => {
        this.roadmap.set(roadmap);
        this.loading.set(false);
      },
      error: () => {
        this.roadmap.set(null);
        this.error.set('No roadmap yet - load data and run the pipeline from the Dashboard tab first.');
        this.loading.set(false);
      },
    });
    this.api.listFeatures().subscribe({
      next: (features) => this.totalFeatureCount.set(features.length),
      error: () => this.totalFeatureCount.set(0),
    });
  }

  sprintNumbers(): number[] {
    const roadmap = this.roadmap();
    if (!roadmap) return [];
    return [...new Set(roadmap.items.map((item) => item.sprint_number))].sort((a, b) => a - b);
  }

  itemsForSprint(sprintNumber: number) {
    return (this.roadmap()?.items ?? []).filter(
      (item) =>
        item.sprint_number === sprintNumber &&
        (!this.selectedCategory() || item.feature.category === this.selectedCategory()) &&
        (!this.selectedComplexity() || item.feature.complexity === this.selectedComplexity()) &&
        (!this.selectedStatus() || item.feature.status === this.selectedStatus()),
    );
  }

  /** Claude's own free-text sprint_name, shown only as a secondary subtitle - and only
   * when it says something more than the generic "Sprint N" label already shown. */
  sprintLabel(sprintNumber: number): string | null {
    const raw = this.itemsForSprint(sprintNumber)[0]?.sprint_name?.trim() ?? '';
    return raw && raw !== `Sprint ${sprintNumber}` ? raw : null;
  }

  isUpNext(sprintNumber: number): boolean {
    const numbers = this.sprintNumbers();
    return numbers.length > 0 && sprintNumber === Math.min(...numbers);
  }

  /** At-a-glance totals for a sprint's header - total ACV at stake and a
   * shorthand complexity mix (e.g. "2 Low, 1 High") so a PM can gauge a
   * column's weight without opening every card. */
  sprintStats(sprintNumber: number): { totalAcv: number; complexityMix: string } {
    const items = this.itemsForSprint(sprintNumber);
    const totalAcv = items.reduce((sum, item) => sum + (item.feature.total_annual_contract_value ?? 0), 0);

    const counts = new Map<string, number>();
    for (const item of items) {
      const complexity = item.feature.complexity ?? 'Unknown';
      counts.set(complexity, (counts.get(complexity) ?? 0) + 1);
    }
    const order = ['Low', 'Medium', 'High', 'Very High'];
    const complexityMix = [...counts.entries()]
      .sort((a, b) => order.indexOf(a[0]) - order.indexOf(b[0]))
      .map(([complexity, count]) => `${count} ${complexity}`)
      .join(', ');

    return { totalAcv, complexityMix };
  }

  selectSprint(n: number): void {
    this.selectedSprint.set(this.selectedSprint() === n ? null : n);
  }

  toggleCategory(c: string): void {
    this.selectedCategory.set(this.selectedCategory() === c ? null : c);
  }

  toggleComplexity(c: string): void {
    this.selectedComplexity.set(this.selectedComplexity() === c ? null : c);
  }

  toggleStatus(s: FeatureStatus): void {
    this.selectedStatus.set(this.selectedStatus() === s ? null : s);
  }

  exportCsv(): void {
    this.exportingCsv.set(true);
    this.api.exportRoadmapJiraCsv().subscribe({
      next: (res) => this.downloadBlob(res, 'roadmap-jira-import.csv'),
      error: () => this.exportingCsv.set(false),
      complete: () => this.exportingCsv.set(false),
    });
  }

  exportJson(): void {
    this.exportingJson.set(true);
    this.api.exportRoadmapJiraJson().subscribe({
      next: (res) => this.downloadBlob(res, 'roadmap-export.json'),
      error: () => this.exportingJson.set(false),
      complete: () => this.exportingJson.set(false),
    });
  }

  private downloadBlob(response: { body: Blob | null; headers: { get(name: string): string | null } }, fallbackName: string): void {
    const blob = response.body;
    if (!blob) return;
    const disposition = response.headers.get('content-disposition');
    const match = disposition?.match(/filename="?([^"]+)"?/);
    const filename = match?.[1] ?? fallbackName;
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
  }
}
