import { Component, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth';

@Component({
  selector: 'app-register',
  imports: [RouterLink],
  templateUrl: './register.html',
})
export class Register {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  readonly fullName = signal('');
  readonly email = signal('');
  readonly password = signal('');
  readonly busy = signal(false);
  readonly errorMessage = signal<string | null>(null);

  submit(): void {
    const full_name = this.fullName().trim();
    const email = this.email().trim();
    const password = this.password();
    if (!full_name || !email || !password) return;

    if (password.length < 8) {
      this.errorMessage.set('Password must be at least 8 characters.');
      return;
    }

    this.busy.set(true);
    this.errorMessage.set(null);
    this.auth.register({ full_name, email, password }).subscribe({
      next: () => this.router.navigate(['/dashboard']),
      error: (err) => {
        this.busy.set(false);
        const detail = (err as { error?: { detail?: string } })?.error?.detail;
        this.errorMessage.set(detail ?? 'Could not create your account.');
      },
    });
  }
}
