import { Routes } from '@angular/router';
import { authGuard } from './core/auth/auth.guard';

export const routes: Routes = [
  {
    path: 'login',
    loadComponent: () =>
      import('./features/login/login.component').then((m) => m.LoginComponent),
  },
  {
    path: '',
    canActivate: [authGuard],
    loadComponent: () =>
      import('./layouts/main-layout.component').then((m) => m.MainLayoutComponent),
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
      {
        path: 'dashboard',
        loadComponent: () =>
          import('./features/dashboard/dashboard.component').then((m) => m.DashboardComponent),
      },
      {
        path: 'data-sources',
        loadComponent: () =>
          import('./features/data-sources/data-sources-list.component').then(
            (m) => m.DataSourcesListComponent,
          ),
      },
      {
        path: 'data-sources/new',
        loadComponent: () =>
          import('./features/data-sources/data-source-form.component').then(
            (m) => m.DataSourceFormComponent,
          ),
      },
      {
        path: 'data-sources/:id/edit',
        loadComponent: () =>
          import('./features/data-sources/data-source-form.component').then(
            (m) => m.DataSourceFormComponent,
          ),
      },
      {
        path: 'data-sources/:id',
        loadComponent: () =>
          import('./features/data-sources/data-source-detail.component').then(
            (m) => m.DataSourceDetailComponent,
          ),
      },
      {
        path: 'scans',
        loadComponent: () =>
          import('./features/scans/scans.component').then((m) => m.ScansComponent),
      },
      {
        path: 'metadata',
        loadComponent: () =>
          import('./features/metadata/metadata-catalog.component').then(
            (m) => m.MetadataCatalogComponent,
          ),
      },
      {
        path: 'schemas',
        loadComponent: () =>
          import('./features/schema-browser/schema-browser.component').then(
            (m) => m.SchemaBrowserComponent,
          ),
      },
      {
        path: 'tables/:id',
        loadComponent: () =>
          import('./features/table-detail/table-detail.component').then(
            (m) => m.TableDetailComponent,
          ),
      },
      {
        path: 'columns/:id',
        loadComponent: () =>
          import('./features/column-detail/column-detail.component').then(
            (m) => m.ColumnDetailComponent,
          ),
      },
      {
        path: 'search',
        loadComponent: () =>
          import('./features/search/search.component').then((m) => m.SearchComponent),
      },
      {
        path: 'er-diagram',
        loadComponent: () =>
          import('./features/er-diagram/er-diagram.component').then((m) => m.ErDiagramComponent),
      },
      {
        path: 'profiling',
        loadComponent: () =>
          import('./features/profiling/profiling.component').then((m) => m.ProfilingComponent),
      },
      {
        path: 'quality',
        loadComponent: () =>
          import('./features/quality/quality-dashboard.component').then(
            (m) => m.QualityDashboardComponent,
          ),
      },
      {
        path: 'quality/rules',
        loadComponent: () =>
          import('./features/quality/quality-rules.component').then((m) => m.QualityRulesComponent),
      },
      {
        path: 'comparisons',
        loadComponent: () =>
          import('./features/comparisons/comparisons.component').then((m) => m.ComparisonsComponent),
      },
      {
        path: 'lineage',
        loadComponent: () =>
          import('./features/lineage/lineage.component').then((m) => m.LineageComponent),
      },
      {
        path: 'sensitive',
        loadComponent: () =>
          import('./features/sensitive-data/sensitive-data.component').then(
            (m) => m.SensitiveDataComponent,
          ),
      },
      {
        path: 'tags',
        loadComponent: () =>
          import('./features/tags/tags.component').then((m) => m.TagsComponent),
      },
      {
        path: 'glossary',
        loadComponent: () =>
          import('./features/glossary/glossary.component').then((m) => m.GlossaryComponent),
      },
      {
        path: 'exports',
        loadComponent: () =>
          import('./features/exports/exports.component').then((m) => m.ExportsComponent),
      },
      {
        path: 'audit-logs',
        loadComponent: () =>
          import('./features/audit-logs/audit-logs.component').then((m) => m.AuditLogsComponent),
      },
      {
        path: 'users',
        loadComponent: () =>
          import('./features/users/users.component').then((m) => m.UsersComponent),
      },
      {
        path: 'system',
        loadComponent: () =>
          import('./features/system-status/system-status.component').then(
            (m) => m.SystemStatusComponent,
          ),
      },
    ],
  },
  { path: '**', redirectTo: 'dashboard' },
];
