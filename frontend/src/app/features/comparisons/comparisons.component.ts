import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { ComparisonsService } from '../../core/api/comparisons.service';
import { DataSourcesService } from '../../core/api/data-sources.service';
import { ScansService } from '../../core/api/scans.service';
import { Comparison, SchemaChange, Scan } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-comparisons',
  standalone: true,
  imports: [ReactiveFormsModule, MatFormFieldModule, MatInputModule, MatButtonModule, LoadingComponent],
  template: `
    <div class="page-header"><h1>Schema comparisons</h1></div>
    <form class="panel" [formGroup]="form" (ngSubmit)="create()">
      <mat-form-field appearance="outline" class="full">
        <mat-label>Data source ID</mat-label>
        <input matInput formControlName="data_source_id" />
      </mat-form-field>
      <p class="hint">Pick from data sources: @for (ds of dataSources; track ds.id) { {{ ds.name }} = {{ ds.id }}; }</p>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Source scan ID</mat-label>
        <input matInput formControlName="source_scan_id" />
      </mat-form-field>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Target scan ID</mat-label>
        <input matInput formControlName="target_scan_id" />
      </mat-form-field>
      <button mat-flat-button color="primary" type="submit">Run comparison</button>
    </form>
    <form class="panel row" [formGroup]="lookup" (ngSubmit)="loadChanges()">
      <mat-form-field appearance="outline" class="grow">
        <mat-label>Comparison ID</mat-label>
        <input matInput formControlName="comparisonId" />
      </mat-form-field>
      <button mat-stroked-button type="submit">Load changes</button>
    </form>
    @if (comparison) {
      <div class="panel">Status: {{ comparison.status }}</div>
    }
    @if (loading) {
      <app-loading />
    }
    <table class="data-table panel">
      @for (c of changes; track c.id) {
        <tr>
          <td>{{ c.severity }}</td>
          <td>{{ c.change_type }}</td>
          <td>{{ c.asset_path }}</td>
          <td>{{ c.previous_value }} → {{ c.current_value }}</td>
        </tr>
      }
    </table>
  `,
  styles: `
    .full {
      width: 100%;
      display: block;
    }
    .row {
      display: flex;
      gap: 1rem;
    }
    .grow {
      flex: 1;
    }
    .hint {
      font-size: 0.8rem;
      color: var(--emp-muted);
    }
  `,
})
export class ComparisonsComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly cmp = inject(ComparisonsService);
  private readonly dsApi = inject(DataSourcesService);
  private readonly scansApi = inject(ScansService);

  dataSources: { id: string; name: string }[] = [];
  scans: Scan[] = [];
  comparison: Comparison | null = null;
  changes: SchemaChange[] = [];
  loading = false;

  readonly form = this.fb.nonNullable.group({
    data_source_id: '',
    source_scan_id: '',
    target_scan_id: '',
  });
  readonly lookup = this.fb.nonNullable.group({ comparisonId: '' });

  ngOnInit(): void {
    this.dsApi.list().subscribe((p) => (this.dataSources = p.items));
    this.scansApi.list(1, 100).subscribe((p) => (this.scans = p.items));
  }

  create(): void {
    const body = this.form.getRawValue();
    this.cmp.create(body).subscribe({
      next: (c) => {
        this.comparison = c;
        this.lookup.patchValue({ comparisonId: c.id });
        this.pollComparison(c.id);
      },
    });
  }

  loadChanges(): void {
    const id = this.lookup.value.comparisonId;
    if (!id) return;
    this.loading = true;
    this.cmp.get(id).subscribe((c) => (this.comparison = c));
    this.cmp.listChanges(id).subscribe({
      next: (ch) => {
        this.changes = ch;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }

  private pollComparison(id: string): void {
    const tick = (): void => {
      this.cmp.get(id).subscribe((c) => {
        this.comparison = c;
        if (c.status === 'COMPLETED') {
          this.cmp.listChanges(id).subscribe((ch) => (this.changes = ch));
        } else if (c.status !== 'FAILED') {
          setTimeout(tick, 2000);
        }
      });
    };
    tick();
  }
}
