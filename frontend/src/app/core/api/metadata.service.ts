import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  ColumnAsset,
  ConstraintAsset,
  IndexAsset,
  Page,
  Relationship,
  SchemaAsset,
  SearchResult,
  TableAsset,
} from '../models/api.models';
import { pageParams } from './api-params';

@Injectable({ providedIn: 'root' })
export class MetadataService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiUrl}/metadata`;

  listSchemas(scanId: string, page = 1, pageSize = 100): Observable<Page<SchemaAsset>> {
    return this.http.get<Page<SchemaAsset>>(`${this.base}/scans/${scanId}/schemas`, {
      params: pageParams(page, pageSize),
    });
  }

  listTables(
    scanId: string,
    page = 1,
    pageSize = 100,
    schemaId?: string,
    q?: string,
  ): Observable<Page<TableAsset>> {
    const extra: Record<string, string> = {};
    if (schemaId) extra['schema_id'] = schemaId;
    if (q) extra['q'] = q;
    return this.http.get<Page<TableAsset>>(`${this.base}/scans/${scanId}/tables`, {
      params: pageParams(page, pageSize, extra),
    });
  }

  getTable(tableId: string): Observable<TableAsset> {
    return this.http.get<TableAsset>(`${this.base}/tables/${tableId}`);
  }

  listColumns(tableId: string, page = 1, pageSize = 200): Observable<Page<ColumnAsset>> {
    return this.http.get<Page<ColumnAsset>>(`${this.base}/tables/${tableId}/columns`, {
      params: pageParams(page, pageSize),
    });
  }

  getColumn(columnId: string): Observable<ColumnAsset> {
    return this.http.get<ColumnAsset>(`${this.base}/columns/${columnId}`);
  }

  listRelationships(tableId: string): Observable<Relationship[]> {
    return this.http.get<Relationship[]>(`${this.base}/tables/${tableId}/relationships`);
  }

  listIndexes(tableId: string): Observable<IndexAsset[]> {
    return this.http.get<IndexAsset[]>(`${this.base}/tables/${tableId}/indexes`);
  }

  listConstraints(tableId: string): Observable<ConstraintAsset[]> {
    return this.http.get<ConstraintAsset[]>(`${this.base}/tables/${tableId}/constraints`);
  }

  search(q: string, page = 1, pageSize = 50, assetType?: string, sensitiveOnly = false): Observable<Page<SearchResult>> {
    const extra: Record<string, string | boolean> = { q };
    if (assetType) extra['asset_type'] = assetType;
    if (sensitiveOnly) extra['sensitive_only'] = true;
    return this.http.get<Page<SearchResult>>(`${this.base}/search`, { params: pageParams(page, pageSize, extra) });
  }

  listSensitive(page = 1, pageSize = 50): Observable<Page<ColumnAsset>> {
    return this.http.get<Page<ColumnAsset>>(`${this.base}/sensitive`, { params: pageParams(page, pageSize) });
  }

  confirmSensitivity(columnId: string, confirmed: boolean, sensitivityType?: string): Observable<ColumnAsset> {
    return this.http.post<ColumnAsset>(`${this.base}/columns/${columnId}/sensitivity`, {
      confirmed,
      sensitivity_type: sensitivityType ?? null,
    });
  }
}
