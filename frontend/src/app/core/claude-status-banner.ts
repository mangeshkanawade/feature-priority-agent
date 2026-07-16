import { Component, inject } from '@angular/core';

import { SystemStatusService } from './system-status';

/** Shown on every page (mounted once in app.html) whenever Claude is
 * unreachable - e.g. the Anthropic API key expired or rotated. Data from
 * the last successful pipeline run is still fully visible in Backlog,
 * Roadmap, and History; this just tells the user why nothing new is
 * being generated right now. */
@Component({
  selector: 'app-claude-status-banner',
  imports: [],
  templateUrl: './claude-status-banner.html',
  host: { class: 'block' },
})
export class ClaudeStatusBanner {
  protected readonly systemStatus = inject(SystemStatusService);
}
