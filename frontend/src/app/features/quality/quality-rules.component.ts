import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatButtonModule } from '@angular/material/button';
import { QualityService } from '../../core/api/quality.service';
import { QualityRule } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-quality-rules',
  standalone: true,
  imports: [
    ReactiveFormsModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatButtonModule,
    LoadingComponent,
  ],
  template: `
    <div class="page-header"><h1>Quality rules</h1></div>
    <form class="panel" [formGroup]="createForm" (ngSubmit)="create()">
      <h3>Create rule</h3>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Name</mat-label>
        <input matInput formControlName="name" />
      </mat-form-field>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Rule type</mat-label>
        <mat-select formControlName="rule_type">
          <mat-option value="NOT_NULL">NOT_NULL</mat-option>
          <mat-option value="UNIQUE">UNIQUE</mat-option>
          <mat-option value="ROW_COUNT">ROW_COUNT</mat-option>
          <mat-option value="CUSTOM_SQL">CUSTOM_SQL</mat-option>
        </mat-select>
      </mat-form-field>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Table ID (optional)</mat-label>
        <input matInput formControlName="table_id" />
      </mat-form-field>
      <button mat-flat-button color="primary" type="submit">Create</button>
    </form>
    @if (loading) {
      <app-loading />
    } @else {
      <table class="data-table panel">
        <thead>
          <tr>
            <th>Name</th>
            <th>Type</th>
            <th>Severity</th>
            <th>Active</th>
            <th></th>
          </tr>
        </thead>
        @for (r of rules; track r.id) {
          <tr>
            <td>{{ r.name }}</td>
            <td>{{ r.rule_type }}</td>
            <td>{{ r.severity }}</td>
            <td>{{ r.is_active }}</td>
            <td>
              <button mat-button type="button" (click)="execute(r.id)">Execute</button>
              <button mat-button type="button" (click)="remove(r.id)">Delete</button>
            </td>
          </tr>
        }
      </table>
    }
  `,
  styles: `.full { width: 100%; display: block; }`,
})
export class QualityRulesComponent implements OnInit {
  private readonly quality = inject(QualityService);
  private readonly fb = inject(FormBuilder);
  rules: QualityRule[] = [];
  loading = true;
  readonly createForm = this.fb.nonNullable.group({
    name: '',
    rule_type: 'NOT_NULL',
    table_id: '',
  });

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.quality.listRules().subscribe({
      next: (p) => {
        this.rules = p.items;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }

  create(): void {
    const raw = this.createForm.getRawValue();
    const body: Record<string, unknown> = {
      name: raw.name,
      rule_type: raw.rule_type,
      configuration: {},
      severity: 'WARNING',
      is_active: true,
    };
    if (raw.table_id) body['table_id'] = raw.table_id;
    this.quality.createRule(body).subscribe(() => {
      this.createForm.reset({ rule_type: 'NOT_NULL' });
      this.load();
    });
  }

  execute(id: string): void {
    this.quality.executeRule(id).subscribe(() => alert('Execution queued'));
  }

  remove(id: string): void {
    this.quality.deleteRule(id).subscribe(() => this.load());
  }
}
