import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { Page, Scan, ScanStatus } from '../models/api.models';
import { pageParams } from './api-params';

@Injectable({ providedIn: 'root' })
export class ScansService {
  private readonly http = inject(HttpClient);
  private readonly base = environment.apiUrl;

  list(page = 1, pageSize = 50, dataSourceId?: string): Observable<Page<Scan>> {
    const extra = dataSourceId ? { data_source_id: dataSourceId } : undefined;
    return this.http.get<Page<Scan>>(`${this.base}/scans`, { params: pageParams(page, pageSize, extra) });
  }

  listForSource(dataSourceId: string, page = 1, pageSize = 50): Observable<Page<Scan>> {
    return this.http.get<Page<Scan>>(`${this.base}/data-sources/${dataSourceId}/scans`, {
      params: pageParams(page, pageSize),
    });
  }

  getStatus(scanId: string): Observable<ScanStatus> {
    return this.http.get<ScanStatus>(`${this.base}/scans/${scanId}/status`);
  }

  start(dataSourceId: string, scanType = 'FULL'): Observable<Scan> {
    return this.http.post<Scan>(`${this.base}/data-sources/${dataSourceId}/scans`, { scan_type: scanType });
  }
}
