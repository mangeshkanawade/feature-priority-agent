import { Component, computed, input, output } from '@angular/core';

import { Feature } from '../../core/models';

interface Bubble {
  feature: Feature;
  x: number;
  y: number;
  r: number;
  fill: string;
}

// SVG `fill` needs an actual color value, not a Tailwind class string, so this is a
// small parallel map to badges.ts's categoryClasses() - same category keys/hue
// families, kept separate since categoryClasses() returns class names, not hex values.
const CATEGORY_FILL: Record<string, string> = {
  'UI Enhancement': '#7c3aed',
  Reporting: '#0284c7',
  Authentication: '#d97706',
  Workflow: '#4f46e5',
  Performance: '#e11d48',
  Localization: '#0d9488',
};
const DEFAULT_FILL = '#64748b';

function bubbleColor(category: string | null): string {
  if (!category) return DEFAULT_FILL;
  return CATEGORY_FILL[category] ?? DEFAULT_FILL;
}

// Fixed ordinal effort position per complexity tier - guarantees clean quadrant
// separation regardless of jitter (rather than deriving from score_breakdown's
// development_effort sub_score, which would need re-normalizing to a 0-100 X axis).
const EFFORT_X: Record<string, number> = { Low: 12.5, Medium: 37.5, High: 62.5, 'Very High': 87.5 };

const MIN_RADIUS = 6;
const MAX_RADIUS = 22;
const ACV_SATURATION = 500_000;

@Component({
  selector: 'app-quadrant-chart',
  imports: [],
  templateUrl: './quadrant-chart.html',
})
export class QuadrantChart {
  readonly features = input.required<Feature[]>();
  readonly bubbleClicked = output<number>();

  readonly bubbles = computed<Bubble[]>(() =>
    this.features()
      .filter((f) => f.complexity && f.business_impact_score !== null)
      .map((f) => {
        const baseX = EFFORT_X[f.complexity!] ?? 50;
        // Deterministic pseudo-jitter (no Math.random - stable across change-detection
        // cycles) so same-complexity bubbles don't perfectly stack on the X axis.
        const jitter = ((f.id * 37) % 9) - 4;
        const x = Math.max(4, Math.min(96, baseX + jitter));
        const y = 100 - (f.business_impact_score ?? 0);
        const acvRatio = Math.min(1, f.total_annual_contract_value / ACV_SATURATION);
        const r = MIN_RADIUS + Math.sqrt(acvRatio) * (MAX_RADIUS - MIN_RADIUS);
        return { feature: f, x, y, r, fill: bubbleColor(f.category) };
      }),
  );

  onBubbleClick(id: number): void {
    this.bubbleClicked.emit(id);
  }
}
