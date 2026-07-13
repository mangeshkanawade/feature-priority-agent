import { Injectable, inject, signal } from '@angular/core';
import { interval } from 'rxjs';

import { Api } from './api';

export type ConnectionState = 'checking' | 'ok' | 'error';

const POLL_INTERVAL_MS = 45_000;

@Injectable({ providedIn: 'root' })
export class SystemStatusService {
  private readonly api = inject(Api);

  readonly apiStatus = signal<ConnectionState>('checking');
  readonly anthropicStatus = signal<ConnectionState>('checking');
  readonly lastCheckedAt = signal<Date | null>(null);

  constructor() {
    this.check();
    interval(POLL_INTERVAL_MS).subscribe(() => this.check());
  }

  check(): void {
    this.api.getHealth().subscribe({
      next: (health) => {
        this.apiStatus.set('ok');
        this.anthropicStatus.set(health.anthropic === 'ok' ? 'ok' : 'error');
        this.lastCheckedAt.set(new Date());
      },
      error: () => {
        // The backend itself didn't respond at all - both are unknown-bad.
        this.apiStatus.set('error');
        this.anthropicStatus.set('error');
        this.lastCheckedAt.set(new Date());
      },
    });
  }
}
