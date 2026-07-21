import { Component, inject, OnInit } from '@angular/core';
import { HealthService } from '../../core/api/ops.service';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-system-status',
  standalone: true,
  imports: [LoadingComponent],
  template: `
    <div class="page-header"><h1>System status</h1></div>
    @if (loading) {
      <app-loading />
    } @else {
      <div class="card-grid">
        <div class="stat-card">
          <div class="label">Health</div>
          <div class="value">{{ health?.status }}</div>
          <small>{{ health?.service }}</small>
        </div>
        <div class="stat-card">
          <div class="label">Liveness</div>
          <div class="value">{{ liveness?.status }}</div>
        </div>
        <div class="stat-card">
          <div class="label">Readiness</div>
          <div class="value">{{ readiness?.status }}</div>
        </div>
      </div>
    }
  `,
  styles: `small { color: var(--emp-muted); } .value { font-size: 1.25rem; }`,
})
export class SystemStatusComponent implements OnInit {
  private readonly healthApi = inject(HealthService);
  health: { status: string; service?: string } | null = null;
  liveness: { status: string } | null = null;
  readiness: { status: string } | null = null;
  loading = true;

  ngOnInit(): void {
    this.healthApi.health().subscribe((h) => (this.health = h));
    this.healthApi.liveness().subscribe((l) => (this.liveness = l));
    this.healthApi.readiness().subscribe({
      next: (r) => {
        this.readiness = r;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }
}
