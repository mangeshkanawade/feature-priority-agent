import { HttpEventType } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { Api } from '../../core/api';
import { AuthService } from '../../core/auth';
import { categoryClasses, scoreTextClasses } from '../../core/badges';
import { ConfirmDialogService } from '../../core/confirm-dialog';
import { LoadingPanel } from '../../core/loading-panel';
import { DashboardSummary, Feature } from '../../core/models';
import { Spinner } from '../../core/spinner';
import { QuadrantChart } from './quadrant-chart';

const PITCH_DISMISSED_KEY = 'feature-priority-agent:pitch-dismissed';

const PIPELINE_STEPS = [
  'Consolidating & Categorizing',
  'Assessing Business Impact & Effort',
  'Scoring',
  'Generating Recommendations',
  'Building Roadmap',
];

@Component({
  selector: 'app-dashboard',
  imports: [QuadrantChart, RouterLink, Spinner, LoadingPanel],
  templateUrl: './dashboard.html',
})
export class Dashboard {
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly auth = inject(AuthService);
  private readonly confirmDialog = inject(ConfirmDialogService);

  readonly greetingName = computed(() => {
    const user = this.auth.currentUser();
    if (!user) return '';
    return user.full_name?.split(' ')[0] || user.email;
  });

  readonly summary = signal<DashboardSummary | null>(null);
  readonly loadingSummary = signal(true);
  readonly busy = signal(false);
  readonly statusMessage = signal<string | null>(null);
  readonly errorMessage = signal<string | null>(null);
  readonly features = signal<Feature[]>([]);

  readonly pitchDismissed = signal(localStorage.getItem(PITCH_DISMISSED_KEY) === 'true');

  protected readonly pipelineSteps = PIPELINE_STEPS;
  protected readonly categoryClasses = categoryClasses;
  protected readonly scoreTextClasses = scoreTextClasses;
  readonly currentStepIndex = signal(-1);
  private pipelineTimer: ReturnType<typeof setInterval> | null = null;

  readonly uploadFileName = signal<string | null>(null);
  readonly uploadProgress = signal<number | null>(null);

  readonly showAddForm = signal(false);
  readonly addMode = signal<'single' | 'bulk'>('single');
  readonly sourceInput = signal('Manual Entry');
  readonly rawTextInput = signal('');
  readonly customerNameInput = signal('');
  readonly accountTierInput = signal('Free Tier');
  readonly acvInput = signal(0);
  readonly bulkText = signal('');
  readonly bulkSourceInput = signal('Manual Entry');
  readonly bulkLineCount = computed(() => this.bulkText().split('\n').filter((l) => l.trim().length > 0).length);

  readonly hasRun = computed(() => (this.summary()?.total_requests ?? 0) > 0);

  readonly pipelineRunning = computed(() => this.currentStepIndex() >= 0 && this.currentStepIndex() < this.pipelineSteps.length);
  readonly pipelineStepLabel = computed(() => this.pipelineSteps[this.currentStepIndex()] ?? '');
  readonly pipelineProgress = computed(() => (this.currentStepIndex() / this.pipelineSteps.length) * 100);

  readonly lastRunLabel = computed(() => {
    const raw = this.summary()?.last_run_at;
    if (!raw) return null;
    return new Date(raw).toLocaleString(undefined, {
      dateStyle: 'medium',
      timeStyle: 'short',
    });
  });

  constructor() {
    this.refreshSummary();
  }

  refreshSummary(): void {
    this.loadingSummary.set(true);
    this.api.getDashboardSummary().subscribe({
      next: (summary) => {
        this.summary.set(summary);
        this.loadingSummary.set(false);
        if (summary.unique_features > 0) {
          this.api.listFeatures().subscribe({
            next: (features) => this.features.set(features),
            error: () => this.features.set([]),
          });
        } else {
          this.features.set([]);
        }
      },
      error: () => {
        this.summary.set(null);
        this.loadingSummary.set(false);
        this.features.set([]);
      },
    });
  }

  dismissPitch(): void {
    this.pitchDismissed.set(true);
    localStorage.setItem(PITCH_DISMISSED_KEY, 'true');
  }

  onBubbleClicked(featureId: number): void {
    this.router.navigate(['/backlog'], { queryParams: { highlight: featureId } });
  }

  loadSampleData(): void {
    this.runAction('Loading sample data...', () =>
      this.api.loadSampleData().subscribe({
        next: (result) => this.finishAction(`Loaded ${result.inserted} sample requests.`),
        error: (err) => this.failAction(err),
      }),
    );
  }

  toggleAddForm(): void {
    this.showAddForm.update((v) => !v);
  }

  submitManualRequest(): void {
    const rawText = this.rawTextInput().trim();
    if (!rawText) return;

    this.runAction('Adding request...', () =>
      this.api
        .addManualRequest({
          source: this.sourceInput(),
          raw_text: rawText,
          customer_name: this.customerNameInput().trim() || undefined,
          account_tier: this.accountTierInput(),
          annual_contract_value: this.acvInput(),
        })
        .subscribe({
          next: () => {
            this.rawTextInput.set('');
            this.customerNameInput.set('');
            this.acvInput.set(0);
            this.showAddForm.set(false);
            this.finishAction('Request added - run the pipeline to fold it into the Backlog and Roadmap.');
          },
          error: (err) => this.failAction(err),
        }),
    );
  }

  submitBulkPaste(): void {
    const text = this.bulkText().trim();
    if (!text) return;

    this.runAction('Adding requests...', () =>
      this.api.addBulkRequests({ text, source: this.bulkSourceInput() }).subscribe({
        next: (result) => {
          this.bulkText.set('');
          this.showAddForm.set(false);
          this.finishAction(`Added ${result.inserted} requests - run the pipeline to fold them into the Backlog and Roadmap.`);
        },
        error: (err) => this.failAction(err),
      }),
    );
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;

    this.uploadFileName.set(file.name);
    this.uploadProgress.set(0);

    this.runAction(`Uploading ${file.name}...`, () =>
      this.api.uploadCsvWithProgress(file).subscribe({
        next: (event) => {
          if (event.type === HttpEventType.UploadProgress && event.total) {
            this.uploadProgress.set(Math.round((100 * event.loaded) / event.total));
          } else if (event.type === HttpEventType.Response) {
            const result = event.body!;
            this.uploadProgress.set(null);
            this.uploadFileName.set(null);
            this.finishAction(`Uploaded ${result.inserted} requests from ${file.name} - run the pipeline to fold them into the Backlog and Roadmap.`);
          }
        },
        error: (err) => {
          this.uploadProgress.set(null);
          this.uploadFileName.set(null);
          this.failAction(err);
        },
      }),
    );
    input.value = '';
  }

  runPipeline(): void {
    this.busy.set(true);
    this.statusMessage.set(null);
    this.errorMessage.set(null);
    this.currentStepIndex.set(0);

    // Advance on a timer but never let it reach the final step on its own - if the real
    // call takes longer than the timer, the UI just holds on the last label rather than
    // falsely showing 100% before the response actually lands.
    this.pipelineTimer = setInterval(() => {
      this.currentStepIndex.update((i) => Math.min(i + 1, this.pipelineSteps.length - 1));
    }, 1800);

    this.api.runPipeline().subscribe({
      next: (result) => {
        this.stopPipelineTimer();
        this.currentStepIndex.set(this.pipelineSteps.length);
        this.finishAction(`Pipeline complete - ${result.features_processed} features scored.`);
      },
      error: (err) => {
        this.stopPipelineTimer();
        this.currentStepIndex.set(-1);
        this.failAction(err);
      },
    });
  }

  async clearAllData(): Promise<void> {
    const confirmed = await this.confirmDialog.confirm({
      title: 'Clear all data?',
      message: 'This will permanently delete all requests, features, customers, and roadmaps. This cannot be undone.',
      confirmText: 'Clear All Data',
      danger: true,
    });
    if (!confirmed) return;

    this.runAction('Clearing all data...', () =>
      this.api.clearAllData().subscribe({
        next: () => this.finishAction('All data cleared.'),
        error: (err) => this.failAction(err),
      }),
    );
  }

  private stopPipelineTimer(): void {
    if (this.pipelineTimer) {
      clearInterval(this.pipelineTimer);
      this.pipelineTimer = null;
    }
  }

  private runAction(message: string, action: () => void): void {
    this.busy.set(true);
    this.statusMessage.set(message);
    this.errorMessage.set(null);
    action();
  }

  private finishAction(message: string): void {
    this.busy.set(false);
    this.currentStepIndex.set(-1);
    this.statusMessage.set(message);
    this.refreshSummary();
  }

  private failAction(err: unknown): void {
    this.busy.set(false);
    this.currentStepIndex.set(-1);
    this.statusMessage.set(null);
    const detail = (err as { error?: { detail?: string } })?.error?.detail;
    this.errorMessage.set(detail ?? 'Something went wrong. Is the backend running?');
  }
}
