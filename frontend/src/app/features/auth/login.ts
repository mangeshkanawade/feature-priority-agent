import { Component, computed, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth';
import { Spinner } from '../../core/spinner';

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

@Component({
  selector: 'app-login',
  imports: [RouterLink, Spinner],
  templateUrl: './login.html',
})
export class Login {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  readonly email = signal('');
  readonly password = signal('');
  readonly showPassword = signal(false);
  readonly busy = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly touched = signal(false);

  readonly emailValid = computed(() => EMAIL_PATTERN.test(this.email().trim()));
  readonly canSubmit = computed(() => this.emailValid() && this.password().length > 0 && !this.busy());

  submit(): void {
    this.touched.set(true);
    if (!this.canSubmit()) return;

    this.busy.set(true);
    this.errorMessage.set(null);
    this.auth.login({ email: this.email().trim(), password: this.password() }).subscribe({
      next: () => this.router.navigate(['/dashboard']),
      error: (err) => {
        this.busy.set(false);
        const detail = (err as { error?: { detail?: string } })?.error?.detail;
        this.errorMessage.set(detail ?? 'Invalid email or password.');
      },
    });
  }
}
