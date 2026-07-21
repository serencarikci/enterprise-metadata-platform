import { Component, inject, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { MetadataService } from '../../core/api/metadata.service';
import { ColumnAsset } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-sensitive-data',
  standalone: true,
  imports: [RouterLink, LoadingComponent],
  template: `
    <div class="page-header"><h1>Sensitive data</h1></div>
    @if (loading) {
      <app-loading />
    } @else {
      <table class="data-table panel">
        <thead>
          <tr>
            <th>Column</th>
            <th>Type</th>
            <th>Confidence</th>
            <th>Confirmed</th>
          </tr>
        </thead>
        @for (c of columns; track c.id) {
          <tr>
            <td><a [routerLink]="['/columns', c.id]">{{ c.name }}</a></td>
            <td>{{ c.sensitivity_type }}</td>
            <td>{{ c.sensitivity_confidence }}</td>
            <td>{{ c.sensitivity_confirmed }}</td>
          </tr>
        }
      </table>
    }
  `,
})
export class SensitiveDataComponent implements OnInit {
  private readonly meta = inject(MetadataService);
  columns: ColumnAsset[] = [];
  loading = true;

  ngOnInit(): void {
    this.meta.listSensitive(1, 200).subscribe({
      next: (p) => {
        this.columns = p.items;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }
}
