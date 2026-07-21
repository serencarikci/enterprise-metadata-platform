import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { BehaviorSubject, Observable, tap } from 'rxjs';
import { environment } from '../../../environments/environment';
import { TokenResponse, User } from '../models/api.models';

const ACCESS_KEY = 'emp_access_token';
const REFRESH_KEY = 'emp_refresh_token';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);
  private readonly currentUser$ = new BehaviorSubject<User | null>(null);

  readonly user$ = this.currentUser$.asObservable();

  get accessToken(): string | null {
    return localStorage.getItem(ACCESS_KEY);
  }

  get isAuthenticated(): boolean {
    return !!this.accessToken;
  }

  login(email: string, password: string): Observable<TokenResponse> {
    return this.http
      .post<TokenResponse>(`${environment.apiUrl}/auth/login`, { email, password })
      .pipe(
        tap((tokens) => {
          localStorage.setItem(ACCESS_KEY, tokens.access_token);
          localStorage.setItem(REFRESH_KEY, tokens.refresh_token);
        }),
        tap(() => this.loadMe().subscribe()),
      );
  }

  loadMe(): Observable<User> {
    return this.http.get<User>(`${environment.apiUrl}/auth/me`).pipe(
      tap((user) => this.currentUser$.next(user)),
    );
  }

  logout(): void {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    this.currentUser$.next(null);
    void this.router.navigate(['/login']);
  }

  hydrateFromStorage(): void {
    if (this.accessToken) {
      this.loadMe().subscribe({ error: () => this.logout() });
    }
  }
}
