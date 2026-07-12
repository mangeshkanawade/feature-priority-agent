import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

const PIPELINE_STEPS = [
  { title: 'Consolidate & Categorize', body: 'Claude reads every request and merges differently-worded duplicates into one canonical feature.' },
  { title: 'Assess Impact & Effort', body: 'Weighs business impact, customer sentiment, and implementation complexity for each feature.' },
  { title: 'Score & Prioritize', body: 'A transparent weighted formula ranks every feature - no black box.' },
  { title: 'Build the Roadmap', body: 'Generates a sprint-by-sprint plan with a plain-language recommendation for each item.' },
];

@Component({
  selector: 'app-landing',
  imports: [RouterLink],
  templateUrl: './landing.html',
})
export class Landing {
  protected readonly pipelineSteps = PIPELINE_STEPS;
}
