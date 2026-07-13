import { Routes } from '@angular/router';

import { authGuard } from './core/auth-guard';
import { Backlog } from './features/backlog/backlog';
import { Login } from './features/auth/login';
import { Register } from './features/auth/register';
import { Customers } from './features/customers/customers';
import { Dashboard } from './features/dashboard/dashboard';
import { History } from './features/history/history';
import { Landing } from './features/landing/landing';
import { RoadmapPage } from './features/roadmap/roadmap';
import { Settings } from './features/settings/settings';

export const routes: Routes = [
  { path: '', component: Landing },
  { path: 'login', component: Login },
  { path: 'register', component: Register },
  { path: 'dashboard', component: Dashboard, canActivate: [authGuard] },
  { path: 'backlog', component: Backlog, canActivate: [authGuard] },
  { path: 'roadmap', component: RoadmapPage, canActivate: [authGuard] },
  { path: 'customers', component: Customers, canActivate: [authGuard] },
  { path: 'settings', component: Settings, canActivate: [authGuard] },
  { path: 'history', component: History, canActivate: [authGuard] },
  { path: '**', redirectTo: '' },
];
