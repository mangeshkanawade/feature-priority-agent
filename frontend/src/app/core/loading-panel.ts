import { Component, computed, input } from '@angular/core';

// Staggered widths so skeleton rows read as placeholder text of varying length
// rather than identical repeated boxes.
const TITLE_WIDTHS = ['w-3/4', 'w-1/2', 'w-2/3'];
const SUBTITLE_WIDTHS = ['w-1/3', 'w-1/2', 'w-2/5'];

/** Full-panel "AI is working" loader - a centered icon, heading/subtext, a
 * progress bar (indeterminate when `progress` is null), and skeleton rows
 * hinting at the content about to appear. Used for anything Claude-driven
 * (pipeline runs, first-load fetches) instead of a bare spinner. */
@Component({
  selector: 'app-loading-panel',
  imports: [],
  templateUrl: './loading-panel.html',
  // Custom elements default to display:inline, which breaks the parent's
  // space-y-* margin-top spacing between this and its siblings.
  host: { class: 'block' },
})
export class LoadingPanel {
  readonly title = input.required<string>();
  readonly subtitle = input<string | null>(null);
  readonly progress = input<number | null>(null);
  readonly skeletonRows = input<number>(0);

  protected readonly rows = computed(() => Array.from({ length: this.skeletonRows() }, (_, i) => i));

  protected titleWidth(i: number): string {
    return TITLE_WIDTHS[i % TITLE_WIDTHS.length];
  }

  protected subtitleWidth(i: number): string {
    return SUBTITLE_WIDTHS[i % SUBTITLE_WIDTHS.length];
  }
}
