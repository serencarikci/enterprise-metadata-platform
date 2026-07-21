import { DatePipe } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { AuditService } from '../../core/api/ops.service';
import { AuditLog } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-audit-logs',
  standalone: true,
  imports: [DatePipe, LoadingComponent],
  template: `
    <div class="page-header"><h1>Audit logs</h1></div>
    @if (loading) {
      <app-loading />
    } @else {
      <table class="data-table panel">
        <thead>
          <tr>
            <th>Time</th>
            <th>Action</th>
            <th>Resource</th>
            <th>User</th>
          </tr>
        </thead>
        @for (log of logs; track log.id) {
          <tr>
            <td>{{ log.created_at | date: 'short' }}</td>
            <td>{{ log.action }}</td>
            <td>{{ log.resource_type }} {{ log.resource_id }}</td>
            <td>{{ log.user_id }}</td>
          </tr>
        }
      </table>
    }
  `,
})
export class AuditLogsComponent implements OnInit {
  private readonly audit = inject(AuditService);
  logs: AuditLog[] = [];
  loading = true;

  ngOnInit(): void {
    this.audit.list().subscribe({
      next: (p) => {
        this.logs = p.items;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }
}
