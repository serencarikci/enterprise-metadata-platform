import { Component, inject, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { DataSourcesService } from '../../core/api/data-sources.service';
import { DataSource } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';
import { EmptyStateComponent } from '../../shared/empty-state.component';

@Component({
  selector: 'app-data-sources-list',
  standalone: true,
  imports: [RouterLink, MatButtonModule, LoadingComponent, EmptyStateComponent],
  template: `
    <div class="page-header">
      <h1>Data Sources</h1>
      <a mat-flat-button color="primary" routerLink="/data-sources/new">New data source</a>
    </div>
    @if (loading) {
      <app-loading />
    } @else if (!items.length) {
      <app-empty-state title="No data sources" description="Create a connection to start scanning metadata." />
    } @else {
      <table class="data-table panel">
        <thead>
          <tr>
            <th>Name</th>
            <th>Type</th>
            <th>Host</th>
            <th>Status</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          @for (ds of items; track ds.id) {
            <tr>
              <td><a [routerLink]="['/data-sources', ds.id]">{{ ds.name }}</a></td>
              <td>{{ ds.database_type }}</td>
              <td>{{ ds.host }}:{{ ds.port }}</td>
              <td>{{ ds.status }}</td>
              <td><a [routerLink]="['/data-sources', ds.id, 'edit']">Edit</a></td>
            </tr>
          }
        </tbody>
      </table>
    }
  `,
})
export class DataSourcesListComponent implements OnInit {
  private readonly api = inject(DataSourcesService);
  items: DataSource[] = [];
  loading = true;

  ngOnInit(): void {
    this.api.list().subscribe({
      next: (page) => {
        this.items = page.items;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }
}
