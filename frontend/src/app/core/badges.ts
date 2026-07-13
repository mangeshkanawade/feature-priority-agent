// Tailwind scans for literal class-name strings, so every combination is
// spelled out in full below rather than built with string interpolation.

import { FeatureStatus } from './models';

const CATEGORY_CLASSES: Record<string, string> = {
  'UI Enhancement': 'bg-violet-50 text-violet-700 dark:bg-violet-500/10 dark:text-violet-400',
  Reporting: 'bg-sky-50 text-sky-700 dark:bg-sky-500/10 dark:text-sky-400',
  Authentication: 'bg-amber-50 text-amber-700 dark:bg-amber-500/10 dark:text-amber-400',
  Workflow: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-400',
  Performance: 'bg-rose-50 text-rose-700 dark:bg-rose-500/10 dark:text-rose-400',
  Localization: 'bg-teal-50 text-teal-700 dark:bg-teal-500/10 dark:text-teal-400',
};

const DEFAULT_CATEGORY_CLASSES = 'bg-slate-100 text-slate-700 dark:bg-slate-500/10 dark:text-slate-400';

export function categoryClasses(category: string | null): string {
  if (!category) return DEFAULT_CATEGORY_CLASSES;
  return CATEGORY_CLASSES[category] ?? DEFAULT_CATEGORY_CLASSES;
}

const COMPLEXITY_CLASSES: Record<string, string> = {
  Low: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-400',
  Medium: 'bg-amber-50 text-amber-700 dark:bg-amber-500/10 dark:text-amber-400',
  High: 'bg-orange-50 text-orange-700 dark:bg-orange-500/10 dark:text-orange-400',
  'Very High': 'bg-rose-50 text-rose-700 dark:bg-rose-500/10 dark:text-rose-400',
};

const DEFAULT_COMPLEXITY_CLASSES = 'bg-slate-100 text-slate-700 dark:bg-slate-500/10 dark:text-slate-400';

export function complexityClasses(complexity: string | null): string {
  if (!complexity) return DEFAULT_COMPLEXITY_CLASSES;
  return COMPLEXITY_CLASSES[complexity] ?? DEFAULT_COMPLEXITY_CLASSES;
}

export function scoreBarClasses(score: number | null): string {
  const value = score ?? 0;
  if (value >= 80) return 'bg-emerald-500';
  if (value >= 60) return 'bg-amber-500';
  if (value >= 40) return 'bg-orange-500';
  return 'bg-rose-500';
}

export function scoreBorderClasses(score: number | null): string {
  const value = score ?? 0;
  if (value >= 80) return 'border-l-emerald-500';
  if (value >= 60) return 'border-l-amber-500';
  if (value >= 40) return 'border-l-orange-500';
  return 'border-l-rose-500';
}

export function scoreTextClasses(score: number | null): string {
  const value = score ?? 0;
  if (value >= 80) return 'text-emerald-600 dark:text-emerald-400';
  if (value >= 60) return 'text-amber-600 dark:text-amber-400';
  if (value >= 40) return 'text-orange-600 dark:text-orange-400';
  return 'text-rose-600 dark:text-rose-400';
}

const TIER_CLASSES: Record<string, string> = {
  Enterprise: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-400',
  'Mid-Market': 'bg-sky-50 text-sky-700 dark:bg-sky-500/10 dark:text-sky-400',
  'Free Tier': 'bg-slate-100 text-slate-700 dark:bg-slate-500/10 dark:text-slate-400',
};

const DEFAULT_TIER_CLASSES = 'bg-slate-100 text-slate-700 dark:bg-slate-500/10 dark:text-slate-400';

export function tierClasses(tier: string | null): string {
  if (!tier) return DEFAULT_TIER_CLASSES;
  return TIER_CLASSES[tier] ?? DEFAULT_TIER_CLASSES;
}

export const SCORE_FACTOR_LABELS: Record<string, string> = {
  request_count: 'Request Count',
  customer_revenue: 'Customer Revenue',
  business_impact: 'Business Impact',
  customer_sentiment: 'Customer Sentiment',
  development_effort: 'Development Effort',
};

// request_count/customer_revenue/development_effort are computed straight from data
// (a fixed formula or lookup table) - only business_impact and customer_sentiment are
// Claude's qualitative judgment call. Surfaced in the UI so it's clear which sub-scores
// are reproducible math vs. an LLM assessment.
export const SCORE_FACTOR_SOURCE: Record<string, 'Claude' | 'Data'> = {
  request_count: 'Data',
  customer_revenue: 'Data',
  business_impact: 'Claude',
  customer_sentiment: 'Claude',
  development_effort: 'Data',
};

// Reuses the exact same 80/60/40 thresholds as scoreBarClasses/scoreTextClasses
// above, so this tier badge can never visually contradict the score coloring.
export type PriorityTier = 'Build Now' | 'Next Up' | 'Later' | 'Reconsider';

const PRIORITY_TIER_CLASSES: Record<PriorityTier, string> = {
  'Build Now':
    'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-400 dark:ring-emerald-500/20',
  'Next Up':
    'bg-amber-50 text-amber-700 ring-1 ring-amber-200 dark:bg-amber-500/10 dark:text-amber-400 dark:ring-amber-500/20',
  Later:
    'bg-orange-50 text-orange-700 ring-1 ring-orange-200 dark:bg-orange-500/10 dark:text-orange-400 dark:ring-orange-500/20',
  Reconsider:
    'bg-rose-50 text-rose-700 ring-1 ring-rose-200 dark:bg-rose-500/10 dark:text-rose-400 dark:ring-rose-500/20',
};

export function priorityTier(score: number | null): PriorityTier {
  const value = score ?? 0;
  if (value >= 80) return 'Build Now';
  if (value >= 60) return 'Next Up';
  if (value >= 40) return 'Later';
  return 'Reconsider';
}

export function priorityTierClasses(score: number | null): string {
  return PRIORITY_TIER_CLASSES[priorityTier(score)];
}

const STATUS_CLASSES: Record<FeatureStatus, string> = {
  Backlog: 'bg-slate-100 text-slate-600 dark:bg-slate-500/10 dark:text-slate-400',
  Planned: 'bg-sky-50 text-sky-700 dark:bg-sky-500/10 dark:text-sky-400',
  'In Progress': 'bg-indigo-50 text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-400',
  Shipped: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-400',
  "Won't Do": 'bg-slate-200 text-slate-500 line-through dark:bg-slate-800 dark:text-slate-500',
};

export function statusClasses(status: FeatureStatus): string {
  return STATUS_CLASSES[status];
}

export function isDimmedStatus(status: FeatureStatus): boolean {
  return status === 'Shipped' || status === "Won't Do";
}

export const NOT_SCHEDULED_CLASSES = 'text-slate-400 ring-1 ring-slate-200 dark:text-slate-500 dark:ring-slate-700';

const SOURCE_CHANNEL_CLASSES: Record<string, string> = {
  Email: 'bg-sky-50 text-sky-700 dark:bg-sky-500/10 dark:text-sky-400',
  Jira: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-400',
  Support: 'bg-amber-50 text-amber-700 dark:bg-amber-500/10 dark:text-amber-400',
  Sales: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-400',
  UAT: 'bg-rose-50 text-rose-700 dark:bg-rose-500/10 dark:text-rose-400',
  'Manual Entry': 'bg-slate-100 text-slate-700 dark:bg-slate-500/10 dark:text-slate-400',
};

const DEFAULT_SOURCE_CHANNEL_CLASSES = 'bg-slate-100 text-slate-700 dark:bg-slate-500/10 dark:text-slate-400';

export function sourceChannelClasses(channel: string): string {
  return SOURCE_CHANNEL_CLASSES[channel] ?? DEFAULT_SOURCE_CHANNEL_CLASSES;
}

const CONNECTION_STATE_DOT_CLASSES: Record<string, string> = {
  ok: 'bg-emerald-500',
  error: 'bg-rose-500',
  checking: 'animate-pulse bg-slate-300 dark:bg-slate-600',
};

export function connectionStateDotClasses(state: string): string {
  return CONNECTION_STATE_DOT_CLASSES[state] ?? CONNECTION_STATE_DOT_CLASSES['checking'];
}
