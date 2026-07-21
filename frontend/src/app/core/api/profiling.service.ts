import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ColumnProfile, ProfileExecution } from '../models/api.models';

@Injectable({ providedIn: 'root' })
export class ProfilingService {
  private readonly http = inject(HttpClient);
  private readonly base = environment.apiUrl;

  startProfile(tableId: string, sampleSize = 10000): Observable<ProfileExecution> {
    return this.http.post<ProfileExecution>(`${this.base}/tables/${tableId}/profiles`, { sample_size: sampleSize });
  }

  getProfile(profileId: string): Observable<ProfileExecution> {
    return this.http.get<ProfileExecution>(`${this.base}/profiles/${profileId}`);
  }

  listTableProfiles(tableId: string): Observable<ProfileExecution[]> {
    return this.http.get<ProfileExecution[]>(`${this.base}/tables/${tableId}/profiles`);
  }

  getProfileColumns(profileId: string): Observable<ColumnProfile[]> {
    return this.http.get<ColumnProfile[]>(`${this.base}/profiles/${profileId}/columns`);
  }
}
