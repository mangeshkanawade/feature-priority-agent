import { Component, input } from '@angular/core';

import { scoreTextClasses } from './badges';

@Component({
  selector: 'app-score-ring',
  imports: [],
  templateUrl: './score-ring.html',
})
export class ScoreRing {
  readonly value = input.required<number | null>();
  readonly size = input<number>(28);

  protected readonly scoreTextClasses = scoreTextClasses;

  protected get clamped(): number {
    return Math.max(0, Math.min(100, this.value() ?? 0));
  }
}
