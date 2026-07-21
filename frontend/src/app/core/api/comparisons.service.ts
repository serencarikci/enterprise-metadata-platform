import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { Comparison, SchemaChange } from '../models/api.models';

@Injectable({ providedIn: 'root' })
export class ComparisonsService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiUrl}/comparisons`;

  create(body: { data_source_id: string; source_scan_id: string; target_scan_id: string }): Observable<Comparison> {
    return this.http.post<Comparison>(this.base, body);
  }

  get(id: string): Observable<Comparison> {
    return this.http.get<Comparison>(`${this.base}/${id}`);
  }

  listChanges(comparisonId: string, severity?: string): Observable<SchemaChange[]> {
    let params = new HttpParams();
    if (severity) params = params.set('severity', severity);
    return this.http.get<SchemaChange[]>(`${this.base}/${comparisonId}/changes`, { params });
  }
}
