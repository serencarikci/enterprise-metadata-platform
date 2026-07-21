import { DecimalPipe } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { QualityService } from '../../core/api/quality.service';
import { QualityDashboard } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-quality-dashboard',
  standalone: true,
  imports: [RouterLink, DecimalPipe, LoadingComponent, MatButtonModule],
  template: `
    <div class="page-header">
      <h1>Quality dashboard</h1>
      <a mat-flat-button color="primary" routerLink="/quality/rules">Manage rules</a>
    </div>
    @if (loading) {
      <app-loading />
    } @else if (data) {
      <div class="card-grid">
        <div class="stat-card">
          <div class="label">Average score</div>
          <div class="value">{{ data.average_quality_score | number: '1.0-1' }}%</div>
        </div>
        <div class="stat-card">
          <div class="label">Active rules</div>
          <div class="value">{{ data.active_rules }}</div>
        </div>
      </div>
      <table class="data-table panel">
        <thead>
          <tr>
            <th>Execution</th>
            <th>Rule</th>
            <th>Score</th>
            <th>Status</th>
            <th>At</th>
          </tr>
        </thead>
        @for (e of data.recent_executions; track e.id) {
          <tr>
            <td>{{ e.id }}</td>
            <td>{{ e.rule_id }}</td>
            <td>{{ e.quality_score }}</td>
            <td>{{ e.status }}</td>
            <td>{{ e.executed_at }}</td>
          </tr>
        }
      </table>
    }
  `,
})
export class QualityDashboardComponent implements OnInit {
  private readonly quality = inject(QualityService);
  data: QualityDashboard | null = null;
  loading = true;

  ngOnInit(): void {
    this.quality.getDashboard().subscribe({
      next: (d) => {
        this.data = d;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }
}
