import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';

import { AuthService } from './auth';

// /auth/me is deliberately excluded even though it's a protected endpoint: it's
// a background session check on app load, and AuthService's own subscription
// already handles a confirmed-401 there - this interceptor reacting too would
// force a logout on any transient failure of that one check.
const AUTH_ENDPOINTS = ['/auth/login', '/auth/register', '/auth/me'];

export const authErrorInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);

  return next(req).pipe(
    catchError((err) => {
      const isAuthCall = AUTH_ENDPOINTS.some((path) => req.url.includes(path));
      if (err.status === 401 && !isAuthCall) {
        auth.logout();
      }
      return throwError(() => err);
    }),
  );
};
