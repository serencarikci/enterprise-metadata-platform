import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { GlossaryTerm, Tag } from '../models/api.models';

@Injectable({ providedIn: 'root' })
export class TagsService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiUrl}/tags`;

  list(): Observable<Tag[]> {
    return this.http.get<Tag[]>(this.base);
  }

  create(body: { name: string; description?: string; tag_type?: string }): Observable<Tag> {
    return this.http.post<Tag>(this.base, body);
  }
}

@Injectable({ providedIn: 'root' })
export class GlossaryService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiUrl}/glossary`;

  list(): Observable<GlossaryTerm[]> {
    return this.http.get<GlossaryTerm[]>(this.base);
  }

  create(body: { name: string; definition: string; owner?: string; status?: string }): Observable<GlossaryTerm> {
    return this.http.post<GlossaryTerm>(this.base, body);
  }
}
