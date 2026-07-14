import { DatePipe } from '@angular/common';
import { Component, EventEmitter, Output, computed, inject, signal } from '@angular/core';

import { Api } from '../../core/api';
import { ConfirmDialogService } from '../../core/confirm-dialog';
import { IntegrationOut } from '../../core/models';
import { Spinner } from '../../core/spinner';

@Component({
  selector: 'app-integrations-panel',
  imports: [DatePipe, Spinner],
  templateUrl: './integrations-panel.html',
  // Custom elements default to display:inline, which breaks the parent's
  // space-y-* margin-top spacing between this and its siblings.
  host: { class: 'block' },
})
export class IntegrationsPanel {
  private readonly api = inject(Api);
  private readonly confirmDialog = inject(ConfirmDialogService);

  @Output() readonly imported = new EventEmitter<void>();

  readonly integrations = signal<IntegrationOut[]>([]);
  readonly loading = signal(true);
  readonly showJiraForm = signal(false);
  readonly showAdoForm = signal(false);
  readonly connecting = signal(false);
  readonly syncingId = signal<number | null>(null);
  readonly errorMessage = signal<string | null>(null);
  readonly statusMessage = signal<string | null>(null);

  readonly jiraBaseUrl = signal('');
  readonly jiraEmail = signal('');
  readonly jiraApiToken = signal('');
  readonly jiraProjectKey = signal('');

  readonly adoOrgUrl = signal('');
  readonly adoProject = signal('');
  readonly adoToken = signal('');

  readonly jiraIntegration = computed(() => this.integrations().find((i) => i.provider === 'Jira'));
  readonly adoIntegration = computed(() => this.integrations().find((i) => i.provider === 'Azure DevOps'));

  constructor() {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.api.listIntegrations().subscribe({
      next: (integrations) => {
        this.integrations.set(integrations);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  connectJira(): void {
    this.errorMessage.set(null);
    this.connecting.set(true);
    this.api
      .connectJira({
        base_url: this.jiraBaseUrl().trim(),
        email: this.jiraEmail().trim(),
        api_token: this.jiraApiToken().trim(),
        project_key: this.jiraProjectKey().trim(),
      })
      .subscribe({
        next: () => {
          this.connecting.set(false);
          this.showJiraForm.set(false);
          this.jiraBaseUrl.set('');
          this.jiraEmail.set('');
          this.jiraApiToken.set('');
          this.jiraProjectKey.set('');
          this.load();
        },
        error: (err) => this.failConnect(err),
      });
  }

  connectAdo(): void {
    this.errorMessage.set(null);
    this.connecting.set(true);
    this.api
      .connectAdo({
        org_url: this.adoOrgUrl().trim(),
        project: this.adoProject().trim(),
        personal_access_token: this.adoToken().trim(),
      })
      .subscribe({
        next: () => {
          this.connecting.set(false);
          this.showAdoForm.set(false);
          this.adoOrgUrl.set('');
          this.adoProject.set('');
          this.adoToken.set('');
          this.load();
        },
        error: (err) => this.failConnect(err),
      });
  }

  sync(integration: IntegrationOut): void {
    this.statusMessage.set(null);
    this.errorMessage.set(null);
    this.syncingId.set(integration.id);
    this.api.syncIntegration(integration.id).subscribe({
      next: (result) => {
        this.syncingId.set(null);
        this.statusMessage.set(
          `Imported ${result.inserted} new request(s) from ${integration.provider}` +
            (result.skipped_duplicates > 0 ? ` (${result.skipped_duplicates} already imported).` : '.'),
        );
        this.load();
        this.imported.emit();
      },
      error: (err) => {
        this.syncingId.set(null);
        this.errorMessage.set(this.extractError(err));
      },
    });
  }

  async disconnect(integration: IntegrationOut): Promise<void> {
    const confirmed = await this.confirmDialog.confirm({
      title: `Disconnect ${integration.provider}?`,
      message: 'You can reconnect any time.',
      confirmText: 'Disconnect',
      danger: true,
    });
    if (!confirmed) return;

    this.api.disconnectIntegration(integration.id).subscribe({
      next: () => this.load(),
      error: () => this.load(),
    });
  }

  private failConnect(err: unknown): void {
    this.connecting.set(false);
    this.errorMessage.set(this.extractError(err));
  }

  private extractError(err: unknown): string {
    const detail = (err as { error?: { detail?: string } })?.error?.detail;
    return detail ?? 'Something went wrong. Is the backend running?';
  }
}
