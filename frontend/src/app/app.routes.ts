import { Routes } from '@angular/router';

import { Backlog } from './features/backlog/backlog';
import { Customers } from './features/customers/customers';
import { Dashboard } from './features/dashboard/dashboard';
import { History } from './features/history/history';
import { Landing } from './features/landing/landing';
import { RoadmapPage } from './features/roadmap/roadmap';

export const routes: Routes = [
  { path: '', component: Landing },
  { path: 'dashboard', component: Dashboard },
  { path: 'backlog', component: Backlog },
  { path: 'roadmap', component: RoadmapPage },
  { path: 'customers', component: Customers },
  { path: 'history', component: History },
  { path: '**', redirectTo: '' },
];
