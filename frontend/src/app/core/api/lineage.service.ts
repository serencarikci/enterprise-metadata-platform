import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { LineageGraph } from '../models/api.models';

@Injectable({ providedIn: 'root' })
export class LineageService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiUrl}/lineage`;

  getAssetGraph(assetType: string, assetId: string, scanId?: string): Observable<LineageGraph> {
    let params = new HttpParams();
    if (scanId) params = params.set('scan_id', scanId);
    return this.http.get<LineageGraph>(`${this.base}/assets/${assetType}/${assetId}`, { params });
  }
}
