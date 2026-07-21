import { Component, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatButtonModule } from '@angular/material/button';
import { ExportsService } from '../../core/api/exports.service';
import { ExportJob } from '../../core/models/api.models';

@Component({
  selector: 'app-exports',
  standalone: true,
  imports: [ReactiveFormsModule, MatFormFieldModule, MatInputModule, MatSelectModule, MatButtonModule],
  template: `
    <div class="page-header"><h1>Exports</h1></div>
    <form class="panel" [formGroup]="form" (ngSubmit)="create()">
      <mat-form-field appearance="outline" class="full">
        <mat-label>Scan ID</mat-label>
        <input matInput formControlName="scan_id" />
      </mat-form-field>
      <mat-form-field appearance="outline">
        <mat-label>Format</mat-label>
        <mat-select formControlName="format">
          <mat-option value="CSV">CSV</mat-option>
          <mat-option value="JSON">JSON</mat-option>
        </mat-select>
      </mat-form-field>
      <button mat-flat-button color="primary" type="submit">Create data dictionary</button>
    </form>
    @if (job) {
      <div class="panel">
        <p>Job {{ job.id }} — {{ job.status }}</p>
        @if (job.status === 'COMPLETED') {
          <button mat-stroked-button type="button" (click)="download()">Download export</button>
        }
      </div>
    }
  `,
  styles: `.full { width: 100%; display: block; }`,
})
export class ExportsComponent {
  private readonly exportsApi = inject(ExportsService);
  private readonly http = inject(HttpClient);
  private readonly fb = inject(FormBuilder);

  job: ExportJob | null = null;
  readonly form = this.fb.nonNullable.group({ scan_id: '', format: 'CSV' });

  create(): void {
    const { scan_id, format } = this.form.getRawValue();
    if (!scan_id) return;
    this.exportsApi.createDataDictionary(scan_id, format).subscribe({
      next: (j) => {
        this.job = j;
        this.poll(j.id);
      },
    });
  }

  download(): void {
    if (!this.job) return;
    const url = this.exportsApi.downloadUrl(this.job.id);
    this.http.get(url, { responseType: 'blob' }).subscribe((blob) => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = this.job?.file_name ?? 'export.csv';
      a.click();
      URL.revokeObjectURL(a.href);
    });
  }

  private poll(id: string): void {
    const tick = (): void => {
      this.exportsApi.get(id).subscribe((j) => {
        this.job = j;
        if (j.status !== 'COMPLETED' && j.status !== 'FAILED') {
          setTimeout(tick, 2000);
        }
      });
    };
    tick();
  }
}
