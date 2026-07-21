import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ExportJob } from '../models/api.models';

@Injectable({ providedIn: 'root' })
export class ExportsService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiUrl}/exports`;

  createDataDictionary(scanId: string, format = 'CSV', dataSourceId?: string): Observable<ExportJob> {
    return this.http.post<ExportJob>(`${this.base}/data-dictionary`, {
      scan_id: scanId,
      format,
      data_source_id: dataSourceId ?? null,
    });
  }

  get(exportId: string): Observable<ExportJob> {
    return this.http.get<ExportJob>(`${this.base}/${exportId}`);
  }

  downloadUrl(exportId: string): string {
    return `${environment.apiUrl}/exports/${exportId}/download`;
  }
}
