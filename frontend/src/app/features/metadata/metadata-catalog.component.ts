import { Component, inject, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { ScansService } from '../../core/api/scans.service';
import { MetadataService } from '../../core/api/metadata.service';
import { SchemaAsset, TableAsset } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-metadata-catalog',
  standalone: true,
  imports: [RouterLink, ReactiveFormsModule, MatFormFieldModule, MatSelectModule, LoadingComponent],
  template: `
    <div class="page-header"><h1>Metadata catalog</h1></div>
    <form class="panel" [formGroup]="form">
      <mat-form-field appearance="outline">
        <mat-label>Scan</mat-label>
        <mat-select formControlName="scanId" (selectionChange)="onScanChange()">
          @for (s of scans; track s.id) {
            <mat-option [value]="s.id">{{ s.created_at }} — {{ s.status }}</mat-option>
          }
        </mat-select>
      </mat-form-field>
      <mat-form-field appearance="outline">
        <mat-label>Schema</mat-label>
        <mat-select formControlName="schemaId" (selectionChange)="loadTables()">
          <mat-option value="">All schemas</mat-option>
          @for (sch of schemas; track sch.id) {
            <mat-option [value]="sch.id">{{ sch.name }}</mat-option>
          }
        </mat-select>
      </mat-form-field>
    </form>
    @if (loading) {
      <app-loading />
    } @else {
      <table class="data-table panel">
        <thead>
          <tr>
            <th>Schema</th>
            <th>Table</th>
            <th>Type</th>
            <th>Rows (est.)</th>
          </tr>
        </thead>
        <tbody>
          @for (t of tables; track t.id) {
            <tr>
              <td>{{ t.schema_name }}</td>
              <td><a [routerLink]="['/tables', t.id]">{{ t.name }}</a></td>
              <td>{{ t.asset_type }}</td>
              <td>{{ t.estimated_row_count ?? '—' }}</td>
            </tr>
          }
        </tbody>
      </table>
    }
  `,
})
export class MetadataCatalogComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly scansApi = inject(ScansService);
  private readonly meta = inject(MetadataService);

  scans: { id: string; created_at: string; status: string }[] = [];
  schemas: SchemaAsset[] = [];
  tables: TableAsset[] = [];
  loading = false;

  readonly form = this.fb.nonNullable.group({ scanId: '', schemaId: '' });

  ngOnInit(): void {
    this.scansApi.list(1, 50).subscribe((p) => {
      this.scans = p.items.map((s) => ({ id: s.id, created_at: s.created_at, status: s.status }));
      if (this.scans.length) {
        this.form.patchValue({ scanId: this.scans[0].id });
        this.onScanChange();
      }
    });
  }

  onScanChange(): void {
    const scanId = this.form.value.scanId;
    if (!scanId) return;
    this.meta.listSchemas(scanId).subscribe((p) => {
      this.schemas = p.items;
      this.form.patchValue({ schemaId: '' });
      this.loadTables();
    });
  }

  loadTables(): void {
    const scanId = this.form.value.scanId;
    if (!scanId) return;
    this.loading = true;
    const schemaId = this.form.value.schemaId || undefined;
    this.meta.listTables(scanId, 1, 200, schemaId).subscribe({
      next: (p) => {
        this.tables = p.items;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }
}
