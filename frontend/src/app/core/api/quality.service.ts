import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { Page, QualityDashboard, QualityExecution, QualityRule } from '../models/api.models';
import { pageParams } from './api-params';

@Injectable({ providedIn: 'root' })
export class QualityService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiUrl}/quality`;

  listRules(page = 1, pageSize = 50): Observable<Page<QualityRule>> {
    return this.http.get<Page<QualityRule>>(`${this.base}/rules`, { params: pageParams(page, pageSize) });
  }

  createRule(body: Record<string, unknown>): Observable<QualityRule> {
    return this.http.post<QualityRule>(`${this.base}/rules`, body);
  }

  deleteRule(id: string): Observable<void> {
    return this.http.delete<void>(`${this.base}/rules/${id}`);
  }

  executeRule(id: string): Observable<QualityExecution> {
    return this.http.post<QualityExecution>(`${this.base}/rules/${id}/execute`, {});
  }

  getDashboard(): Observable<QualityDashboard> {
    return this.http.get<QualityDashboard>(`${this.base}/dashboard`);
  }
}
