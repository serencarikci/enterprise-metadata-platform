import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatSelectModule } from '@angular/material/select';
import { MetadataService } from '../../core/api/metadata.service';
import { SearchResult } from '../../core/models/api.models';

@Component({
  selector: 'app-search',
  standalone: true,
  imports: [
    RouterLink,
    ReactiveFormsModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatSelectModule,
  ],
  template: `
    <div class="page-header"><h1>Search metadata</h1></div>
    <form class="panel row" [formGroup]="form" (ngSubmit)="search()">
      <mat-form-field appearance="outline" class="grow">
        <mat-label>Query</mat-label>
        <input matInput formControlName="q" />
      </mat-form-field>
      <mat-form-field appearance="outline">
        <mat-label>Asset type</mat-label>
        <mat-select formControlName="assetType">
          <mat-option value="">Any</mat-option>
          <mat-option value="TABLE">Table</mat-option>
          <mat-option value="COLUMN">Column</mat-option>
          <mat-option value="SCHEMA">Schema</mat-option>
        </mat-select>
      </mat-form-field>
      <button mat-flat-button color="primary" type="submit">Search</button>
    </form>
    <table class="data-table panel">
      @for (r of results; track r.asset_id) {
        <tr>
          <td>{{ r.asset_type }}</td>
          <td>
            @if (r.asset_type === 'TABLE') {
              <a [routerLink]="['/tables', r.asset_id]">{{ r.path }}</a>
            } @else if (r.asset_type === 'COLUMN') {
              <a [routerLink]="['/columns', r.asset_id]">{{ r.path }}</a>
            } @else {
              {{ r.path }}
            }
          </td>
          <td>{{ r.description }}</td>
        </tr>
      }
    </table>
  `,
  styles: `
    .row {
      display: flex;
      gap: 1rem;
      align-items: flex-start;
      flex-wrap: wrap;
    }
    .grow {
      flex: 1;
      min-width: 200px;
    }
  `,
})
export class SearchComponent {
  private readonly meta = inject(MetadataService);
  private readonly fb = inject(FormBuilder);
  results: SearchResult[] = [];
  readonly form = this.fb.nonNullable.group({ q: '', assetType: '' });

  search(): void {
    const { q, assetType } = this.form.getRawValue();
    if (!q.trim()) return;
    this.meta.search(q.trim(), 1, 100, assetType || undefined).subscribe((p) => (this.results = p.items));
  }
}
