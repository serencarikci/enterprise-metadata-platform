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
  selector: 'app-schema-browser',
  standalone: true,
  imports: [RouterLink, ReactiveFormsModule, MatFormFieldModule, MatSelectModule, LoadingComponent],
  template: `
    <div class="page-header"><h1>Schema browser</h1></div>
    <form class="panel" [formGroup]="form">
      <mat-form-field appearance="outline">
        <mat-label>Scan</mat-label>
        <mat-select formControlName="scanId" (selectionChange)="loadSchemas()">
          @for (s of scans; track s.id) {
            <mat-option [value]="s.id">{{ s.status }} · {{ s.created_at }}</mat-option>
          }
        </mat-select>
      </mat-form-field>
    </form>
    @if (loading) {
      <app-loading />
    } @else {
      <div class="schema-grid">
        @for (sch of schemas; track sch.id) {
          <div class="panel schema-card">
            <h3>{{ sch.name }}</h3>
            <p>{{ sch.description || 'No description' }}</p>
            <button type="button" class="link" (click)="selectSchema(sch.id)">View tables ({{ tableCount(sch.id) }})</button>
            @if (selectedSchema === sch.id) {
              <ul>
                @for (t of schemaTables; track t.id) {
                  <li><a [routerLink]="['/tables', t.id]">{{ t.name }}</a></li>
                }
              </ul>
            }
          </div>
        }
      </div>
    }
  `,
  styles: `
    .schema-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
      gap: 1rem;
    }
    .schema-card h3 {
      margin: 0 0 0.5rem;
    }
    .link {
      background: none;
      border: none;
      color: var(--emp-primary);
      cursor: pointer;
      padding: 0;
    }
  `,
})
export class SchemaBrowserComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly scansApi = inject(ScansService);
  private readonly meta = inject(MetadataService);

  scans: { id: string; created_at: string; status: string }[] = [];
  schemas: SchemaAsset[] = [];
  allTables: TableAsset[] = [];
  schemaTables: TableAsset[] = [];
  selectedSchema = '';
  loading = false;
  readonly form = this.fb.nonNullable.group({ scanId: '' });

  ngOnInit(): void {
    this.scansApi.list(1, 50).subscribe((p) => {
      this.scans = p.items.map((s) => ({ id: s.id, created_at: s.created_at, status: s.status }));
      if (this.scans.length) {
        this.form.patchValue({ scanId: this.scans[0].id });
        this.loadSchemas();
      }
    });
  }

  loadSchemas(): void {
    const scanId = this.form.value.scanId;
    if (!scanId) return;
    this.loading = true;
    this.meta.listSchemas(scanId, 1, 500).subscribe({
      next: (p) => {
        this.schemas = p.items;
        this.meta.listTables(scanId, 1, 500).subscribe((tp) => {
          this.allTables = tp.items;
          this.loading = false;
        });
      },
      error: () => (this.loading = false),
    });
  }

  tableCount(schemaId: string): number {
    return this.allTables.filter((t) => t.schema_id === schemaId).length;
  }

  selectSchema(schemaId: string): void {
    this.selectedSchema = schemaId;
    this.schemaTables = this.allTables.filter((t) => t.schema_id === schemaId);
  }
}
