import { Component, inject, OnInit } from '@angular/core';
import { DecimalPipe, SlicePipe } from '@angular/common';
import { DashboardService } from '../../core/api/dashboard.service';
import { DashboardStats } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [DecimalPipe, SlicePipe, LoadingComponent],
  template: `
    <div class="page-header"><h1>Dashboard</h1></div>
    @if (loading) {
      <app-loading />
    } @else if (stats) {
      <div class="card-grid">
        <div class="stat-card"><div class="label">Data Sources</div><div class="value">{{ stats.data_source_count }}</div></div>
        <div class="stat-card"><div class="label">Tables</div><div class="value">{{ stats.discovered_table_count }}</div></div>
        <div class="stat-card"><div class="label">Columns</div><div class="value">{{ stats.discovered_column_count }}</div></div>
        <div class="stat-card"><div class="label">Sensitive Columns</div><div class="value">{{ stats.sensitive_column_count }}</div></div>
        <div class="stat-card"><div class="label">Avg Quality</div><div class="value">{{ stats.average_quality_score | number: '1.0-1' }}%</div></div>
        <div class="stat-card"><div class="label">Completed Scans</div><div class="value">{{ stats.latest_completed_scans }}</div></div>
      </div>

      <div class="panel">
        <h3>Scans over time</h3>
        @if (stats.scans_over_time.length) {
          <div class="bar-chart">
            @for (p of stats.scans_over_time; track p.date) {
              <div class="bar" [style.height.%]="barHeight(p.count, maxScanCount)">
                <span>{{ p.date | slice: 5:10 }}</span>
              </div>
            }
          </div>
        } @else {
          <p class="muted">No scan history yet.</p>
        }
      </div>

      <div class="panel">
        <h3>Quality score trend</h3>
        @if (stats.quality_score_trend.length) {
          <div class="bar-chart">
            @for (p of stats.quality_score_trend; track p.date) {
              <div class="bar" [style.height.%]="p.score">
                <span>{{ p.date | slice: 5:10 }}</span>
              </div>
            }
          </div>
        } @else {
          <p class="muted">No quality executions yet.</p>
        }
      </div>

      <div class="panel">
        <h3>Assets by database type</h3>
        <table class="data-table">
          @for (entry of dbTypeEntries; track entry[0]) {
            <tr>
              <td>{{ entry[0] }}</td>
              <td>{{ entry[1] }}</td>
            </tr>
          }
        </table>
      </div>
    }
  `,
  styles: `.muted { color: var(--emp-muted); } h3 { margin-top: 0; }`,
})
export class DashboardComponent implements OnInit {
  private readonly dashboard = inject(DashboardService);
  stats: DashboardStats | null = null;
  loading = true;
  dbTypeEntries: [string, number][] = [];
  maxScanCount = 1;

  ngOnInit(): void {
    this.dashboard.getStats().subscribe({
      next: (s) => {
        this.stats = s;
        this.dbTypeEntries = Object.entries(s.assets_by_database_type);
        this.maxScanCount = Math.max(1, ...s.scans_over_time.map((x) => x.count));
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }

  barHeight(value: number, max: number): number {
    return Math.max(8, (value / max) * 100);
  }
}
