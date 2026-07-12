import { Routes } from '@angular/router';

import { authGuard } from './core/auth-guard';
import { About } from './features/about/about';
import { Backlog } from './features/backlog/backlog';
import { Login } from './features/auth/login';
import { Register } from './features/auth/register';
import { Customers } from './features/customers/customers';
import { Dashboard } from './features/dashboard/dashboard';
import { Help } from './features/help/help';
import { Landing } from './features/landing/landing';
import { RoadmapPage } from './features/roadmap/roadmap';

export const routes: Routes = [
  { path: '', component: Landing },
  { path: 'login', component: Login },
  { path: 'register', component: Register },
  { path: 'dashboard', component: Dashboard, canActivate: [authGuard] },
  { path: 'backlog', component: Backlog, canActivate: [authGuard] },
  { path: 'roadmap', component: RoadmapPage, canActivate: [authGuard] },
  { path: 'customers', component: Customers, canActivate: [authGuard] },
  { path: 'help', component: Help, canActivate: [authGuard] },
  { path: 'about', component: About, canActivate: [authGuard] },
  { path: '**', redirectTo: '' },
];
