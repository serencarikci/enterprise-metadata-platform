import { HttpParams } from '@angular/common/http';

export function pageParams(page = 1, pageSize = 20, extra?: Record<string, string | number | boolean>): HttpParams {
  let params = new HttpParams().set('page', page).set('page_size', pageSize);
  if (extra) {
    for (const [k, v] of Object.entries(extra)) {
      if (v !== undefined && v !== null && v !== '') {
        params = params.set(k, String(v));
      }
    }
  }
  return params;
}
