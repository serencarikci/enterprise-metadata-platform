import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { ProfilingService } from '../../core/api/profiling.service';
import { ScansService } from '../../core/api/scans.service';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-profiling',
  standalone: true,
  imports: [ReactiveFormsModule, MatFormFieldModule, MatInputModule, MatButtonModule, LoadingComponent],
  template: `
    <div class="page-header"><h1>Data profiling</h1></div>
    <form class="panel row" [formGroup]="form" (ngSubmit)="start()">
      <mat-form-field appearance="outline" class="grow">
        <mat-label>Table ID</mat-label>
        <input matInput formControlName="tableId" placeholder="UUID from catalog" />
      </mat-form-field>
      <mat-form-field appearance="outline">
        <mat-label>Sample size</mat-label>
        <input matInput type="number" formControlName="sampleSize" />
      </mat-form-field>
      <button mat-flat-button color="primary" type="submit">Start profile</button>
    </form>
    @if (message) {
      <div class="success-banner">{{ message }}</div>
    }
    @if (loading) {
      <app-loading />
    }
    @if (columns.length) {
      <table class="data-table panel">
        <thead>
          <tr>
            <th>Column</th>
            <th>Null %</th>
            <th>Distinct</th>
          </tr>
        </thead>
        @for (c of columns; track c.id) {
          <tr>
            <td>{{ c.column_id }}</td>
            <td>{{ c.null_percentage }}</td>
            <td>{{ c.distinct_count }}</td>
          </tr>
        }
      </table>
    }
  `,
  styles: `
    .row {
      display: flex;
      gap: 1rem;
      flex-wrap: wrap;
    }
    .grow {
      flex: 1;
      min-width: 240px;
    }
  `,
})
export class ProfilingComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly profiling = inject(ProfilingService);
  private readonly scansApi = inject(ScansService);

  message = '';
  loading = false;
  columns: import('../../core/models/api.models').ColumnProfile[] = [];
  readonly form = this.fb.nonNullable.group({ tableId: '', sampleSize: 10000 });

  ngOnInit(): void {
    this.scansApi.list(1, 20).subscribe();
  }

  start(): void {
    const { tableId, sampleSize } = this.form.getRawValue();
    if (!tableId) return;
    this.loading = true;
    this.profiling.startProfile(tableId, sampleSize).subscribe({
      next: (exec) => {
        this.message = `Profile started: ${exec.id} (${exec.status})`;
        this.pollProfile(exec.id);
      },
      error: () => (this.loading = false),
    });
  }

  private pollProfile(id: string): void {
    const tick = (): void => {
      this.profiling.getProfile(id).subscribe({
        next: (p) => {
          if (p.status === 'COMPLETED') {
            this.profiling.getProfileColumns(id).subscribe((cols) => {
              this.columns = cols;
              this.loading = false;
            });
          } else if (p.status === 'FAILED') {
            this.message = p.error_message ?? 'Profile failed';
            this.loading = false;
          } else {
            setTimeout(tick, 2000);
          }
        },
      });
    };
    tick();
  }
}
