import { Component, inject, OnInit } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { MatSidenavModule } from '@angular/material/sidenav';
import { MatListModule } from '@angular/material/list';
import { MatToolbarModule } from '@angular/material/toolbar';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { AsyncPipe } from '@angular/common';
import { AuthService } from '../core/auth/auth.service';

interface NavItem {
  label: string;
  path: string;
  icon: string;
}

@Component({
  selector: 'app-main-layout',
  standalone: true,
  imports: [
    RouterOutlet,
    RouterLink,
    RouterLinkActive,
    MatSidenavModule,
    MatListModule,
    MatToolbarModule,
    MatIconModule,
    MatButtonModule,
    AsyncPipe,
  ],
  template: `
    <mat-sidenav-container class="shell">
      <mat-sidenav mode="side" opened class="sidenav">
        <div class="brand">
          <mat-icon>hub</mat-icon>
          <span>Metadata Platform</span>
        </div>
        <mat-nav-list>
          @for (item of nav; track item.path) {
            <a mat-list-item [routerLink]="item.path" routerLinkActive="active">
              <mat-icon matListItemIcon>{{ item.icon }}</mat-icon>
              <span matListItemTitle>{{ item.label }}</span>
            </a>
          }
        </mat-nav-list>
      </mat-sidenav>
      <mat-sidenav-content>
        <mat-toolbar class="toolbar">
          <span class="spacer"></span>
          @if (auth.user$ | async; as user) {
            <span class="user">{{ user.full_name }} ({{ user.role }})</span>
          }
          <button mat-icon-button (click)="auth.logout()" aria-label="Logout">
            <mat-icon>logout</mat-icon>
          </button>
        </mat-toolbar>
        <main class="content">
          <router-outlet />
        </main>
      </mat-sidenav-content>
    </mat-sidenav-container>
  `,
  styles: `
    .shell {
      height: 100vh;
      background: transparent;
    }
    .sidenav {
      width: 270px;
      background: #ffffff;
      color: #1f2937;
      border-right: 2px solid #fce7f3;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      padding: 1.25rem 1rem;
      font-weight: 800;
      font-size: 1.05rem;
      border-bottom: 2px solid #fce7f3;
      color: #e11d48;
    }
    .brand mat-icon {
      color: #7c3aed;
    }
    a.mat-mdc-list-item {
      border-radius: 12px;
      margin: 0.15rem 0.5rem;
      font-weight: 700;
    }
    a.mat-mdc-list-item:nth-child(6n + 1) {
      color: #e11d48;
    }
    a.mat-mdc-list-item:nth-child(6n + 2) {
      color: #ea580c;
    }
    a.mat-mdc-list-item:nth-child(6n + 3) {
      color: #0d9488;
    }
    a.mat-mdc-list-item:nth-child(6n + 4) {
      color: #0284c7;
    }
    a.mat-mdc-list-item:nth-child(6n + 5) {
      color: #7c3aed;
    }
    a.mat-mdc-list-item:nth-child(6n + 6) {
      color: #c026d3;
    }
    a.active {
      background: #fff1f2;
    }
    .toolbar {
      position: sticky;
      top: 0;
      z-index: 10;
      background: #ffffff !important;
      color: #7c3aed !important;
      border-bottom: 2px solid #fce7f3;
    }
    .spacer {
      flex: 1;
    }
    .user {
      font-size: 0.875rem;
      margin-right: 0.5rem;
      font-weight: 700;
      color: #0d9488;
    }
    .content {
      padding: 1.5rem;
      max-width: 1400px;
      margin: 0 auto;
    }
  `,
})
export class MainLayoutComponent implements OnInit {
  readonly auth = inject(AuthService);

  readonly nav: NavItem[] = [
    { label: 'Dashboard', path: '/dashboard', icon: 'dashboard' },
    { label: 'Data Sources', path: '/data-sources', icon: 'storage' },
    { label: 'Scans', path: '/scans', icon: 'radar' },
    { label: 'Metadata Catalog', path: '/metadata', icon: 'menu_book' },
    { label: 'Schema Browser', path: '/schemas', icon: 'account_tree' },
    { label: 'Search', path: '/search', icon: 'search' },
    { label: 'ER Diagram', path: '/er-diagram', icon: 'device_hub' },
    { label: 'Profiling', path: '/profiling', icon: 'analytics' },
    { label: 'Quality Dashboard', path: '/quality', icon: 'verified' },
    { label: 'Quality Rules', path: '/quality/rules', icon: 'rule' },
    { label: 'Comparisons', path: '/comparisons', icon: 'compare_arrows' },
    { label: 'Lineage', path: '/lineage', icon: 'share' },
    { label: 'Sensitive Data', path: '/sensitive', icon: 'shield' },
    { label: 'Tags', path: '/tags', icon: 'label' },
    { label: 'Glossary', path: '/glossary', icon: 'library_books' },
    { label: 'Exports', path: '/exports', icon: 'download' },
    { label: 'Audit Logs', path: '/audit-logs', icon: 'history' },
    { label: 'Users', path: '/users', icon: 'group' },
    { label: 'System Status', path: '/system', icon: 'monitor_heart' },
  ];

  ngOnInit(): void {
    this.auth.hydrateFromStorage();
  }
}
