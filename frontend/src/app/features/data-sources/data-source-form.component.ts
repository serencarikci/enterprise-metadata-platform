import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatButtonModule } from '@angular/material/button';
import { DataSourcesService } from '../../core/api/data-sources.service';

@Component({
  selector: 'app-data-source-form',
  standalone: true,
  imports: [
    ReactiveFormsModule,
    RouterLink,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatCheckboxModule,
    MatButtonModule,
  ],
  template: `
    <div class="page-header">
      <h1>{{ editId ? 'Edit' : 'New' }} data source</h1>
      <a mat-button routerLink="/data-sources">Back</a>
    </div>
    @if (error) {
      <div class="error-banner">{{ error }}</div>
    }
    <form class="panel" [formGroup]="form" (ngSubmit)="save()">
      <mat-form-field appearance="outline" class="full">
        <mat-label>Name</mat-label>
        <input matInput formControlName="name" />
      </mat-form-field>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Description</mat-label>
        <textarea matInput formControlName="description"></textarea>
      </mat-form-field>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Database type</mat-label>
        <mat-select formControlName="database_type">
          @for (t of dbTypes; track t) {
            <mat-option [value]="t">{{ t }}</mat-option>
          }
        </mat-select>
      </mat-form-field>
      <div class="row">
        <mat-form-field appearance="outline">
          <mat-label>Host</mat-label>
          <input matInput formControlName="host" />
        </mat-form-field>
        <mat-form-field appearance="outline">
          <mat-label>Port</mat-label>
          <input matInput type="number" formControlName="port" />
        </mat-form-field>
      </div>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Database name</mat-label>
        <input matInput formControlName="database_name" />
      </mat-form-field>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Username</mat-label>
        <input matInput formControlName="username" />
      </mat-form-field>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Password</mat-label>
        <input matInput type="password" formControlName="password" />
      </mat-form-field>
      <mat-checkbox formControlName="ssl_enabled">SSL enabled</mat-checkbox>
      <div class="actions">
        <button mat-flat-button color="primary" type="submit" [disabled]="form.invalid || saving">Save</button>
      </div>
    </form>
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
    .actions {
      margin-top: 1rem;
    }
  `,
})
export class DataSourceFormComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly api = inject(DataSourcesService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);

  editId: string | null = null;
  saving = false;
  error = '';
  readonly dbTypes = ['POSTGRESQL', 'MYSQL', 'ORACLE', 'SQLSERVER'];

  readonly form = this.fb.nonNullable.group({
    name: ['', Validators.required],
    description: [''],
    database_type: ['POSTGRESQL', Validators.required],
    host: ['localhost', Validators.required],
    port: [5432, Validators.required],
    database_name: ['', Validators.required],
    username: ['', Validators.required],
    password: [''],
    ssl_enabled: [false],
  });

  ngOnInit(): void {
    this.editId = this.route.snapshot.paramMap.get('id');
    if (this.editId && this.route.snapshot.url.some((s) => s.path === 'edit')) {
      this.api.get(this.editId).subscribe({
        next: (ds) => {
          this.form.patchValue({
            name: ds.name,
            description: ds.description ?? '',
            database_type: ds.database_type,
            host: ds.host,
            port: ds.port,
            database_name: ds.database_name,
            username: ds.username,
            ssl_enabled: ds.ssl_enabled,
          });
        },
      });
    } else if (this.editId) {
      this.editId = null;
    }
  }

  save(): void {
    if (this.form.invalid) return;
    this.saving = true;
    this.error = '';
    const raw = this.form.getRawValue();
    const body: Record<string, unknown> = { ...raw };
    if (this.editId && !raw.password) delete body['password'];

    const req = this.editId ? this.api.update(this.editId, body) : this.api.create(body);
    req.subscribe({
      next: (ds) => void this.router.navigate(['/data-sources', ds.id]),
      error: (e) => {
        this.error = e.error?.message ?? 'Save failed';
        this.saving = false;
      },
      complete: () => (this.saving = false),
    });
  }
}
