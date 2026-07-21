import { DecimalPipe } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { MatTabsModule } from '@angular/material/tabs';
import { MatButtonModule } from '@angular/material/button';
import { forkJoin } from 'rxjs';
import { MetadataService } from '../../core/api/metadata.service';
import { ProfilingService } from '../../core/api/profiling.service';
import { QualityService } from '../../core/api/quality.service';
import {
  ColumnAsset,
  ConstraintAsset,
  IndexAsset,
  Relationship,
  TableAsset,
  ProfileExecution,
  ColumnProfile,
  QualityRule,
} from '../../core/models/api.models';
import { LineageService } from '../../core/api/lineage.service';
import { LoadingComponent } from '../../shared/loading.component';
import { renderCytoscapeGraph } from '../../shared/cytoscape.util';

@Component({
  selector: 'app-table-detail',
  standalone: true,
  imports: [RouterLink, MatTabsModule, MatButtonModule, LoadingComponent, DecimalPipe],
  template: `
    @if (loading) {
      <app-loading />
    } @else if (table) {
      <div class="page-header">
        <h1>{{ table.schema_name }}.{{ table.name }}</h1>
        <button mat-stroked-button (click)="runProfile()" [disabled]="profileRunning">Run profiling</button>
      </div>
      <mat-tab-group>
        <mat-tab label="Columns">
          <table class="data-table panel">
            <thead>
              <tr>
                <th>#</th>
                <th>Name</th>
                <th>Type</th>
                <th>Nullable</th>
                <th>Flags</th>
              </tr>
            </thead>
            <tbody>
              @for (c of columns; track c.id) {
                <tr>
                  <td>{{ c.ordinal_position }}</td>
                  <td><a [routerLink]="['/columns', c.id]">{{ c.name }}</a></td>
                  <td>{{ c.native_data_type }}</td>
                  <td>{{ c.nullable ? 'Yes' : 'No' }}</td>
                  <td>
                    @if (c.is_primary_key) {
                      PK
                    }
                    @if (c.is_foreign_key) {
                      FK
                    }
                    @if (c.is_sensitive) {
                      Sensitive
                    }
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </mat-tab>
        <mat-tab label="Relationships">
          <table class="data-table panel">
            @for (r of relationships; track r.id) {
              <tr>
                <td>{{ r.relationship_type }}</td>
                <td>{{ r.foreign_key_name }}</td>
                <td>{{ r.source_table_id }} → {{ r.target_table_id }}</td>
              </tr>
            }
          </table>
        </mat-tab>
        <mat-tab label="Indexes">
          <table class="data-table panel">
            @for (i of indexes; track i.id) {
              <tr>
                <td>{{ i.name }}</td>
                <td>{{ i.is_unique ? 'Unique' : 'Non-unique' }}</td>
                <td>{{ i.definition }}</td>
              </tr>
            }
          </table>
        </mat-tab>
        <mat-tab label="Constraints">
          <table class="data-table panel">
            @for (c of constraints; track c.id) {
              <tr>
                <td>{{ c.name }}</td>
                <td>{{ c.constraint_type }}</td>
                <td>{{ c.definition }}</td>
              </tr>
            }
          </table>
        </mat-tab>
        <mat-tab label="Profiling">
          @if (profiles.length) {
            @for (p of profiles; track p.id) {
              <div class="panel">
                <p>Profile {{ p.id }} — {{ p.status }} (sample {{ p.sample_size }})</p>
              </div>
            }
            @if (columnProfiles.length) {
              <table class="data-table panel">
                <thead>
                  <tr>
                    <th>Column</th>
                    <th>Null %</th>
                    <th>Distinct</th>
                    <th>Category</th>
                  </tr>
                </thead>
                @for (cp of columnProfiles; track cp.id) {
                  <tr>
                    <td>{{ cp.column_id }}</td>
                    <td>{{ cp.null_percentage | number: '1.1-1' }}%</td>
                    <td>{{ cp.distinct_count }}</td>
                    <td>{{ cp.detected_data_category }}</td>
                  </tr>
                }
              </table>
            }
          } @else {
            <p class="panel">No profiles yet.</p>
          }
        </mat-tab>
        <mat-tab label="Quality">
          <table class="data-table panel">
            <thead>
              <tr>
                <th>Name</th>
                <th>Type</th>
                <th>Severity</th>
                <th>Active</th>
              </tr>
            </thead>
            @for (q of qualityRules; track q.id) {
              <tr>
                <td>{{ q.name }}</td>
                <td>{{ q.rule_type }}</td>
                <td>{{ q.severity }}</td>
                <td>{{ q.is_active ? 'Yes' : 'No' }}</td>
              </tr>
            }
          </table>
        </mat-tab>
        <mat-tab label="Lineage">
          <div class="cy-container panel" #lineageCy></div>
        </mat-tab>
      </mat-tab-group>
    }
  `,
})
export class TableDetailComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly meta = inject(MetadataService);
  private readonly profilingApi = inject(ProfilingService);
  private readonly lineage = inject(LineageService);
  private readonly qualityApi = inject(QualityService);

  table: TableAsset | null = null;
  columns: ColumnAsset[] = [];
  relationships: Relationship[] = [];
  indexes: IndexAsset[] = [];
  constraints: ConstraintAsset[] = [];
  profiles: ProfileExecution[] = [];
  columnProfiles: ColumnProfile[] = [];
  qualityRules: QualityRule[] = [];
  loading = true;
  profileRunning = false;

  ngOnInit(): void {
    const id = this.route.snapshot.paramMap.get('id')!;
    forkJoin({
      table: this.meta.getTable(id),
      columns: this.meta.listColumns(id),
      rels: this.meta.listRelationships(id),
      idx: this.meta.listIndexes(id),
      cons: this.meta.listConstraints(id),
      profiles: this.profilingApi.listTableProfiles(id),
    }).subscribe({
      next: (res) => {
        this.table = res.table;
        this.columns = res.columns.items;
        this.relationships = res.rels;
        this.indexes = res.idx;
        this.constraints = res.cons;
        this.profiles = res.profiles;
        const completed = res.profiles.find((p) => p.status === 'COMPLETED');
        if (completed) {
          this.profilingApi.getProfileColumns(completed.id).subscribe((cp) => (this.columnProfiles = cp));
        }
        this.loading = false;
        this.qualityApi.listRules(1, 200).subscribe((p) => {
          this.qualityRules = p.items.filter((r) => r.table_id === id);
        });
        setTimeout(() => this.loadLineage(id), 200);
      },
      error: () => (this.loading = false),
    });
  }

  runProfile(): void {
    if (!this.table) return;
    this.profileRunning = true;
    this.profilingApi.startProfile(this.table.id).subscribe({
      next: (p) => {
        this.profiles = [p, ...this.profiles];
        this.profileRunning = false;
      },
      error: () => (this.profileRunning = false),
    });
  }

  private loadLineage(tableId: string): void {
    this.lineage.getAssetGraph('TABLE', tableId).subscribe({
      next: (g) => {
        const el = document.querySelector('app-table-detail .cy-container') as HTMLElement | null;
        if (!el || !g.nodes?.length) return;
        renderCytoscapeGraph(
          el,
          g.nodes.map((n) => ({ id: n.id, label: n.display_name ?? n.id })),
          g.edges.map((e) => ({ source: e.source, target: e.target, label: e.lineage_type })),
        );
      },
    });
  }
}
