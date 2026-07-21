import { Component, inject, OnInit } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { MetadataService } from '../../core/api/metadata.service';
import { ColumnAsset } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-column-detail',
  standalone: true,
  imports: [RouterLink, ReactiveFormsModule, MatButtonModule, MatFormFieldModule, MatSelectModule, LoadingComponent],
  template: `
    @if (loading) {
      <app-loading />
    } @else if (column) {
      <div class="page-header">
        <h1>Column: {{ column.name }}</h1>
        <a mat-button [routerLink]="['/tables', column.table_id]">Back to table</a>
      </div>
      <div class="panel">
        <p><strong>Type:</strong> {{ column.native_data_type }} ({{ column.normalized_data_type }})</p>
        <p><strong>Sensitive:</strong> {{ column.is_sensitive ? 'Yes' : 'No' }} — {{ column.sensitivity_type }}</p>
        <p>{{ column.description }}</p>
      </div>
      <form class="panel" [formGroup]="form" (ngSubmit)="confirm()">
        <h3>Confirm sensitivity</h3>
        <mat-form-field appearance="outline">
          <mat-label>Type</mat-label>
          <mat-select formControlName="sensitivity_type">
            <mat-option value="PII">PII</mat-option>
            <mat-option value="PHI">PHI</mat-option>
            <mat-option value="FINANCIAL">FINANCIAL</mat-option>
          </mat-select>
        </mat-form-field>
        <div>
          <button mat-stroked-button type="button" (click)="setConfirmed(true)">Mark sensitive</button>
          <button mat-button type="button" (click)="setConfirmed(false)">Clear</button>
        </div>
      </form>
    }
  `,
})
export class ColumnDetailComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly meta = inject(MetadataService);
  private readonly fb = inject(FormBuilder);

  column: ColumnAsset | null = null;
  loading = true;
  readonly form = this.fb.nonNullable.group({ sensitivity_type: 'PII' });

  ngOnInit(): void {
    const id = this.route.snapshot.paramMap.get('id')!;
    this.meta.getColumn(id).subscribe({
      next: (c) => {
        this.column = c;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }

  setConfirmed(confirmed: boolean): void {
    if (!this.column) return;
    this.meta.confirmSensitivity(this.column.id, confirmed, this.form.value.sensitivity_type).subscribe({
      next: (c) => (this.column = c),
    });
  }

  confirm(): void {
    this.setConfirmed(true);
  }
}
