import { DatePipe } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { ScansService } from '../../core/api/scans.service';
import { DataSourcesService } from '../../core/api/data-sources.service';
import { Scan } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-scans',
  standalone: true,
  imports: [ReactiveFormsModule, MatFormFieldModule, MatSelectModule, DatePipe, LoadingComponent],
  template: `
    <div class="page-header"><h1>Metadata scans</h1></div>
    <form class="panel filters" [formGroup]="filter">
      <mat-form-field appearance="outline">
        <mat-label>Data source</mat-label>
        <mat-select formControlName="dataSourceId" (selectionChange)="load()">
          <mat-option value="">All</mat-option>
          @for (ds of dataSources; track ds.id) {
            <mat-option [value]="ds.id">{{ ds.name }}</mat-option>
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
            <th>Created</th>
            <th>Status</th>
            <th>Type</th>
            <th>Tables</th>
            <th>Columns</th>
          </tr>
        </thead>
        <tbody>
          @for (s of scans; track s.id) {
            <tr>
              <td>{{ s.created_at | date: 'short' }}</td>
              <td>{{ s.status }}</td>
              <td>{{ s.scan_type }}</td>
              <td>{{ s.discovered_table_count }}</td>
              <td>{{ s.discovered_column_count }}</td>
            </tr>
          }
        </tbody>
      </table>
    }
  `,
  styles: `.filters mat-form-field { min-width: 240px; }`,
})
export class ScansComponent implements OnInit {
  private readonly scansApi = inject(ScansService);
  private readonly dsApi = inject(DataSourcesService);
  private readonly fb = inject(FormBuilder);

  scans: Scan[] = [];
  dataSources: { id: string; name: string }[] = [];
  loading = true;
  readonly filter = this.fb.nonNullable.group({ dataSourceId: '' });

  ngOnInit(): void {
    this.dsApi.list().subscribe((p) => (this.dataSources = p.items));
    this.load();
  }

  load(): void {
    this.loading = true;
    const dsId = this.filter.value.dataSourceId || undefined;
    this.scansApi.list(1, 100, dsId).subscribe({
      next: (p) => {
        this.scans = p.items;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }
}
