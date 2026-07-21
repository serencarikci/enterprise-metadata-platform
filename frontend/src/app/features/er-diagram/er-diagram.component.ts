import { Component, ElementRef, inject, OnInit, viewChild } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { MatButtonModule } from '@angular/material/button';
import { forkJoin } from 'rxjs';
import { ScansService } from '../../core/api/scans.service';
import { MetadataService } from '../../core/api/metadata.service';
import { Relationship } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';
import { renderCytoscapeGraph } from '../../shared/cytoscape.util';

@Component({
  selector: 'app-er-diagram',
  standalone: true,
  imports: [ReactiveFormsModule, MatFormFieldModule, MatSelectModule, MatButtonModule, LoadingComponent],
  template: `
    <div class="page-header"><h1>ER diagram</h1></div>
    <form class="panel row" [formGroup]="form">
      <mat-form-field appearance="outline">
        <mat-label>Scan</mat-label>
        <mat-select formControlName="scanId">
          @for (s of scans; track s.id) {
            <mat-option [value]="s.id">{{ s.status }} · {{ s.created_at }}</mat-option>
          }
        </mat-select>
      </mat-form-field>
      <button mat-flat-button color="primary" type="button" (click)="render()">Load diagram</button>
    </form>
    @if (loading) {
      <app-loading />
    }
    <div #cyHost class="cy-container"></div>
  `,
  styles: `.row { display: flex; gap: 1rem; align-items: center; }`,
})
export class ErDiagramComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly scansApi = inject(ScansService);
  private readonly meta = inject(MetadataService);
  readonly cyHost = viewChild<ElementRef<HTMLElement>>('cyHost');

  scans: { id: string; created_at: string; status: string }[] = [];
  loading = false;
  readonly form = this.fb.nonNullable.group({ scanId: '' });

  ngOnInit(): void {
    this.scansApi.list(1, 50).subscribe((p) => {
      this.scans = p.items.map((s) => ({ id: s.id, created_at: s.created_at, status: s.status }));
      if (this.scans.length) this.form.patchValue({ scanId: this.scans[0].id });
    });
  }

  render(): void {
    const scanId = this.form.value.scanId;
    const host = this.cyHost()?.nativeElement;
    if (!scanId || !host) return;
    this.loading = true;
    this.meta.listTables(scanId, 1, 200).subscribe({
      next: (page) => {
        const tables = page.items;
        if (!tables.length) {
          this.loading = false;
          return;
        }
        forkJoin(tables.map((t) => this.meta.listRelationships(t.id))).subscribe({
          next: (relLists) => {
            const tableMap = new Map(tables.map((t) => [t.id, t]));
            const edges: { source: string; target: string; label?: string }[] = [];
            const seen = new Set<string>();
            relLists.flat().forEach((r: Relationship) => {
              const key = `${r.source_table_id}-${r.target_table_id}`;
              if (!seen.has(key)) {
                seen.add(key);
                edges.push({
                  source: r.source_table_id,
                  target: r.target_table_id,
                  label: r.foreign_key_name ?? 'FK',
                });
              }
            });
            const nodeIds = new Set<string>();
            edges.forEach((e) => {
              nodeIds.add(e.source);
              nodeIds.add(e.target);
            });
            tables.forEach((t) => nodeIds.add(t.id));
            const nodes = [...nodeIds].map((id) => {
              const t = tableMap.get(id);
              return { id, label: t ? `${t.schema_name}.${t.name}` : id.slice(0, 8) };
            });
            renderCytoscapeGraph(host, nodes, edges);
            this.loading = false;
          },
          error: () => (this.loading = false),
        });
      },
      error: () => (this.loading = false),
    });
  }
}
