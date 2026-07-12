import { Component } from '@angular/core';

const SCORE_FACTORS = [
  { key: 'Request Count', weight: 30, detail: 'How many separate raw requests were consolidated into this feature. Saturates at 5+ requests.' },
  { key: 'Customer Revenue', weight: 25, detail: 'Total annual contract value across every customer who asked for it. Saturates at $500K.' },
  { key: 'Business Impact', weight: 20, detail: "Claude's assessment of strategic value - deal-blocking, retention risk, competitive necessity, and so on." },
  { key: 'Customer Sentiment', weight: 10, detail: 'How urgently or strongly the requests were phrased.' },
  { key: 'Development Effort', weight: 15, detail: 'Inverse of implementation complexity - Low complexity scores 100, Very High scores 15.' },
];

@Component({
  selector: 'app-about',
  imports: [],
  templateUrl: './about.html',
})
export class About {
  protected readonly scoreFactors = SCORE_FACTORS;
}
