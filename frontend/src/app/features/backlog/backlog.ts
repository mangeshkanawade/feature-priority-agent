import { CdkDragDrop, DragDropModule } from '@angular/cdk/drag-drop';
import { DatePipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { forkJoin } from 'rxjs';

import { Api } from '../../core/api';
import {
  categoryClasses,
  complexityClasses,
  isDimmedStatus,
  NOT_SCHEDULED_CLASSES,
  priorityTier,
  priorityTierClasses,
  scoreBarClasses,
  scoreTextClasses,
  SCORE_FACTOR_LABELS,
  SCORE_FACTOR_SOURCE,
  sourceChannelClasses,
  statusClasses,
} from '../../core/badges';
import { downloadBlob } from '../../core/download';

// Literal rotation classes for the scattered-note effect in the Chaos-to-Clarity
// panel - Tailwind's JIT scanner needs these spelled out, not built from an index.
const SCATTER_ROTATIONS = ['-rotate-2', 'rotate-1', '-rotate-1', 'rotate-2', '-rotate-3'];
import { LoadingPanel } from '../../core/loading-panel';
import { Feature, FeatureDetail, FeatureStatus, ScoreBreakdown, ScoreComponent } from '../../core/models';
import { ScoreRing } from '../../core/score-ring';
import { Spinner } from '../../core/spinner';

type SortKey = 'score' | 'requests' | 'acv';

const STATUS_OPTIONS: FeatureStatus[] = ['Backlog', 'Planned', 'In Progress', 'Shipped', "Won't Do"];

@Component({
  selector: 'app-backlog',
  imports: [DatePipe, DragDropModule, Spinner, ScoreRing, LoadingPanel],
  templateUrl: './backlog.html',
})
export class Backlog {
  private readonly api = inject(Api);
  private readonly route = inject(ActivatedRoute);

  readonly features = signal<Feature[]>([]);
  readonly loading = signal(true);
  readonly expandedId = signal<number | null>(null);
  readonly featureDetails = signal<Record<number, FeatureDetail>>({});
  readonly loadingDetailId = signal<number | null>(null);
  readonly highlightId = signal<number | null>(null);
  readonly scheduledFeatureIds = signal<Set<number>>(new Set());

  readonly chaosFeatures = signal<FeatureDetail[]>([]);
  readonly loadingChaos = signal(false);

  readonly searchText = signal('');
  readonly selectedCategory = signal<string | null>(null);
  readonly selectedComplexity = signal<string | null>(null);
  readonly sortBy = signal<SortKey>('score');
  readonly page = signal(1);
  readonly viewMode = signal<'table' | 'grid'>('table');
  readonly exportingCsv = signal(false);
  readonly exportingJson = signal(false);

  static readonly PAGE_SIZE = 20;

  protected readonly categoryClasses = categoryClasses;
  protected readonly complexityClasses = complexityClasses;
  protected readonly scoreBarClasses = scoreBarClasses;
  protected readonly scoreTextClasses = scoreTextClasses;
  protected readonly scoreFactorLabels = SCORE_FACTOR_LABELS;
  protected readonly scoreFactorSource = SCORE_FACTOR_SOURCE;
  protected readonly priorityTier = priorityTier;
  protected readonly priorityTierClasses = priorityTierClasses;
  protected readonly statusClasses = statusClasses;
  protected readonly isDimmedStatus = isDimmedStatus;
  protected readonly notScheduledClasses = NOT_SCHEDULED_CLASSES;
  protected readonly statusOptions = STATUS_OPTIONS;
  protected readonly sourceChannelClasses = sourceChannelClasses;

  /** Cycles through a fixed set of slight rotations so scattered-feedback notes
   * in the Chaos-to-Clarity panel look hand-tossed rather than grid-aligned. */
  scatterRotation(index: number): string {
    return SCATTER_ROTATIONS[index % SCATTER_ROTATIONS.length];
  }

  readonly categories = computed(() => [
    ...new Set(this.features().map((f) => f.category).filter((c): c is string => !!c)),
  ]);

  readonly complexities = computed(() =>
    ['Low', 'Medium', 'High', 'Very High'].filter((c) => this.features().some((f) => f.complexity === c)),
  );

  readonly filteredFeatures = computed(() => {
    const text = this.searchText().trim().toLowerCase();
    const category = this.selectedCategory();
    const complexity = this.selectedComplexity();

    let list = this.features().filter(
      (f) =>
        (!text || f.name.toLowerCase().includes(text)) &&
        (!category || f.category === category) &&
        (!complexity || f.complexity === complexity),
    );

    const sortKey = this.sortBy();
    list = [...list].sort((a, b) => {
      if (sortKey === 'requests') return b.request_count - a.request_count;
      if (sortKey === 'acv') return b.total_annual_contract_value - a.total_annual_contract_value;
      return (b.priority_score ?? 0) - (a.priority_score ?? 0);
    });

    return list;
  });

  readonly totalPages = computed(() => Math.max(1, Math.ceil(this.filteredFeatures().length / Backlog.PAGE_SIZE)));

  readonly pagedFeatures = computed(() => {
    const start = (this.page() - 1) * Backlog.PAGE_SIZE;
    return this.filteredFeatures().slice(start, start + Backlog.PAGE_SIZE);
  });

  constructor() {
    const highlightParam = this.route.snapshot.queryParamMap.get('highlight');
    const highlightFeatureId = highlightParam ? Number(highlightParam) : null;
    this.load(highlightFeatureId);
    this.loadScheduledFeatureIds();
  }

  load(highlightFeatureId: number | null = null): void {
    this.loading.set(true);
    this.api.listFeatures().subscribe({
      next: (features) => {
        this.features.set(features);
        this.loading.set(false);
        this.loadChaosClarity(features);

        if (highlightFeatureId !== null && features.some((f) => f.id === highlightFeatureId)) {
          this.expandedId.set(highlightFeatureId);
          this.ensureDetailLoaded(highlightFeatureId);
          this.highlightId.set(highlightFeatureId);
          this.jumpToPageContaining(highlightFeatureId);
          setTimeout(() => this.highlightId.set(null), 2000);
        }
      },
      error: () => this.loading.set(false),
    });
  }

  /** Weight is fixed and identical for every feature (see scoring.py), so
   * sorting the rings by weight surfaces the factors that actually moved the
   * needle first instead of whatever order the backend happened to emit. */
  sortedScoreBreakdown(breakdown: ScoreBreakdown): [string, ScoreComponent][] {
    return (Object.entries(breakdown) as [string, ScoreComponent][]).sort((a, b) => b[1].weight - a[1].weight);
  }

  /** Points this factor actually contributed to the final priority score
   * (weight x sub-score) - the number that matters more than the raw 0-100
   * sub-score, since a 100 at 10% weight moves the total less than a 60 at 30%. */
  scoreContribution(entry: ScoreComponent): number {
    return Math.round(entry.weight * entry.sub_score * 10) / 10;
  }

  toggleExpanded(id: number): void {
    const next = this.expandedId() === id ? null : id;
    this.expandedId.set(next);
    if (next !== null) {
      this.ensureDetailLoaded(next);
    }
  }

  toggleCategory(category: string): void {
    this.selectedCategory.set(this.selectedCategory() === category ? null : category);
    this.page.set(1);
  }

  toggleComplexity(complexity: string): void {
    this.selectedComplexity.set(this.selectedComplexity() === complexity ? null : complexity);
    this.page.set(1);
  }

  setSearchText(text: string): void {
    this.searchText.set(text);
    this.page.set(1);
  }

  setSortBy(sort: SortKey): void {
    this.sortBy.set(sort);
    this.page.set(1);
  }

  goToPage(page: number): void {
    this.page.set(Math.min(Math.max(1, page), this.totalPages()));
  }

  private jumpToPageContaining(featureId: number): void {
    const index = this.filteredFeatures().findIndex((f) => f.id === featureId);
    if (index === -1) return;
    this.page.set(Math.floor(index / Backlog.PAGE_SIZE) + 1);
  }

  exportCsv(): void {
    this.exportingCsv.set(true);
    this.api.exportBacklogJiraCsv().subscribe({
      next: (res) => downloadBlob(res, 'backlog-jira-import.csv'),
      error: () => this.exportingCsv.set(false),
      complete: () => this.exportingCsv.set(false),
    });
  }

  exportJson(): void {
    this.exportingJson.set(true);
    this.api.exportBacklogJiraJson().subscribe({
      next: (res) => downloadBlob(res, 'backlog-export.json'),
      error: () => this.exportingJson.set(false),
      complete: () => this.exportingJson.set(false),
    });
  }

  /** Grid view shows every filtered feature grouped by status (not paginated) -
   * the status columns are themselves a natural way to browse a smaller-scale
   * backlog, and pagination would fight the drag-and-drop interaction. */
  featuresForStatus(status: FeatureStatus): Feature[] {
    return this.filteredFeatures().filter((f) => f.status === status);
  }

  onCardDropped(event: CdkDragDrop<Feature[]>, newStatus: FeatureStatus): void {
    if (event.previousContainer === event.container) return;
    const feature = event.previousContainer.data[event.previousIndex];
    if (feature.status === newStatus) return;
    this.updateStatus(feature.id, newStatus);
  }

  updateStatus(id: number, status: FeatureStatus): void {
    const previous = this.features();
    this.features.update((list) => list.map((f) => (f.id === id ? { ...f, status } : f)));
    this.api.updateFeatureStatus(id, status).subscribe({
      next: () => {},
      error: () => this.features.set(previous),
    });
  }

  private loadScheduledFeatureIds(): void {
    this.api.getLatestRoadmap().subscribe({
      next: (roadmap) => this.scheduledFeatureIds.set(new Set(roadmap.items.map((i) => i.feature.id))),
      error: () => this.scheduledFeatureIds.set(new Set()),
    });
  }

  private ensureDetailLoaded(id: number): void {
    if (this.featureDetails()[id]) return;
    this.loadingDetailId.set(id);
    this.api.getFeature(id).subscribe({
      next: (detail) => {
        this.featureDetails.update((m) => ({ ...m, [id]: detail }));
        this.loadingDetailId.set(null);
      },
      error: () => this.loadingDetailId.set(null),
    });
  }

  private loadChaosClarity(features: Feature[]): void {
    const topByRequestCount = [...features].sort((a, b) => b.request_count - a.request_count).slice(0, 2);
    if (topByRequestCount.length === 0) {
      this.chaosFeatures.set([]);
      return;
    }
    this.loadingChaos.set(true);
    forkJoin(topByRequestCount.map((f) => this.api.getFeature(f.id))).subscribe({
      next: (details) => {
        this.chaosFeatures.set(details);
        this.loadingChaos.set(false);
      },
      error: () => this.loadingChaos.set(false),
    });
  }
}
