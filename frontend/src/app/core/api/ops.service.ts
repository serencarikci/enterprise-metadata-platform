import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { AuditLog, Page, User } from '../models/api.models';
import { pageParams } from './api-params';

@Injectable({ providedIn: 'root' })
export class AuditService {
  private readonly http = inject(HttpClient);

  list(page = 1, pageSize = 50): Observable<Page<AuditLog>> {
    return this.http.get<Page<AuditLog>>(`${environment.apiUrl}/audit-logs`, {
      params: pageParams(page, pageSize),
    });
  }
}

@Injectable({ providedIn: 'root' })
export class UsersService {
  private readonly http = inject(HttpClient);

  list(): Observable<User[]> {
    return this.http.get<User[]>(`${environment.apiUrl}/users`);
  }
}

@Injectable({ providedIn: 'root' })
export class HealthService {
  private readonly http = inject(HttpClient);

  health(): Observable<{ status: string; service?: string }> {
    return this.http.get<{ status: string; service?: string }>(`${environment.apiUrl}/health`);
  }

  readiness(): Observable<{ status: string }> {
    return this.http.get<{ status: string }>(`${environment.apiUrl}/health/readiness`);
  }

  liveness(): Observable<{ status: string }> {
    return this.http.get<{ status: string }>(`${environment.apiUrl}/health/liveness`);
  }
}
