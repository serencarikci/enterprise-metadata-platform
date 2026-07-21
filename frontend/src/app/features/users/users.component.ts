import { DatePipe } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { UsersService } from '../../core/api/ops.service';
import { User } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-users',
  standalone: true,
  imports: [DatePipe, LoadingComponent],
  template: `
    <div class="page-header"><h1>Users</h1></div>
    @if (loading) {
      <app-loading />
    } @else if (error) {
      <div class="error-banner">{{ error }}</div>
    } @else {
      <table class="data-table panel">
        <thead>
          <tr>
            <th>Name</th>
            <th>Email</th>
            <th>Role</th>
            <th>Active</th>
            <th>Created</th>
          </tr>
        </thead>
        @for (u of users; track u.id) {
          <tr>
            <td>{{ u.full_name }}</td>
            <td>{{ u.email }}</td>
            <td>{{ u.role }}</td>
            <td>{{ u.is_active }}</td>
            <td>{{ u.created_at | date: 'short' }}</td>
          </tr>
        }
      </table>
    }
  `,
})
export class UsersComponent implements OnInit {
  private readonly usersApi = inject(UsersService);
  users: User[] = [];
  loading = true;
  error = '';

  ngOnInit(): void {
    this.usersApi.list().subscribe({
      next: (u) => {
        this.users = u;
        this.loading = false;
      },
      error: (e) => {
        this.error = e.error?.message ?? 'Unable to load users (admin role required)';
        this.loading = false;
      },
    });
  }
}
