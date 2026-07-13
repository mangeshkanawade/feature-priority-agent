import { Component, computed, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth';
import { Spinner } from '../../core/spinner';

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD_LENGTH = 8;

@Component({
  selector: 'app-register',
  imports: [RouterLink, Spinner],
  templateUrl: './register.html',
})
export class Register {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  readonly fullName = signal('');
  readonly email = signal('');
  readonly password = signal('');
  readonly showPassword = signal(false);
  readonly busy = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly touched = signal(false);

  readonly emailValid = computed(() => EMAIL_PATTERN.test(this.email().trim()));
  readonly passwordValid = computed(() => this.password().length >= MIN_PASSWORD_LENGTH);
  readonly canSubmit = computed(
    () => this.fullName().trim().length > 0 && this.emailValid() && this.passwordValid() && !this.busy(),
  );

  submit(): void {
    this.touched.set(true);
    if (!this.canSubmit()) return;

    this.busy.set(true);
    this.errorMessage.set(null);
    this.auth.register({ full_name: this.fullName().trim(), email: this.email().trim(), password: this.password() }).subscribe({
      next: () => this.router.navigate(['/dashboard']),
      error: (err) => {
        this.busy.set(false);
        const detail = (err as { error?: { detail?: string } })?.error?.detail;
        this.errorMessage.set(detail ?? 'Could not create your account.');
      },
    });
  }
}
