import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ConnectionTestResult, DataSource, Page } from '../models/api.models';
import { pageParams } from './api-params';

@Injectable({ providedIn: 'root' })
export class DataSourcesService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiUrl}/data-sources`;

  list(page = 1, pageSize = 50): Observable<Page<DataSource>> {
    return this.http.get<Page<DataSource>>(this.base, { params: pageParams(page, pageSize) });
  }

  get(id: string): Observable<DataSource> {
    return this.http.get<DataSource>(`${this.base}/${id}`);
  }

  create(body: Record<string, unknown>): Observable<DataSource> {
    return this.http.post<DataSource>(this.base, body);
  }

  update(id: string, body: Record<string, unknown>): Observable<DataSource> {
    return this.http.put<DataSource>(`${this.base}/${id}`, body);
  }

  testConnection(id: string): Observable<ConnectionTestResult> {
    return this.http.post<ConnectionTestResult>(`${this.base}/${id}/test-connection`, {});
  }
}
