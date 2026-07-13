import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { tap } from 'rxjs';

import { Api } from './api';
import { AuthResponse, AuthUser, LoginInput, RegisterInput } from './models';

const TOKEN_KEY = 'feature-priority-agent:token';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly api = inject(Api);
  private readonly router = inject(Router);

  readonly token = signal<string | null>(localStorage.getItem(TOKEN_KEY));
  readonly currentUser = signal<AuthUser | null>(null);
  readonly isAuthenticated = computed(() => this.token() !== null);

  /** True only while a stored token from a hard reload is still being verified
   * against /auth/me - lets the Dashboard greeting hide until we know who's logged in. */
  readonly initializing = signal(this.token() !== null);

  constructor() {
    if (this.token()) {
      this.api.getCurrentUser().subscribe({
        next: (user) => {
          this.currentUser.set(user);
          this.initializing.set(false);
        },
        error: (err) => {
          // Only a confirmed-invalid/expired token should sign the user out here.
          // A network blip, cold-start timeout, or transient 5xx must NOT wipe a
          // perfectly valid session just because this one background check failed.
          if (err.status === 401) {
            this.clearSession();
          }
          this.initializing.set(false);
        },
      });
    }
  }

  login(payload: LoginInput) {
    return this.api.login(payload).pipe(tap((res) => this.setSession(res)));
  }

  register(payload: RegisterInput) {
    return this.api.register(payload).pipe(tap((res) => this.setSession(res)));
  }

  logout(): void {
    this.clearSession();
    this.router.navigate(['/login']);
  }

  private setSession(res: AuthResponse): void {
    this.token.set(res.access_token);
    this.currentUser.set(res.user);
    localStorage.setItem(TOKEN_KEY, res.access_token);
  }

  private clearSession(): void {
    this.token.set(null);
    this.currentUser.set(null);
    localStorage.removeItem(TOKEN_KEY);
  }
}
