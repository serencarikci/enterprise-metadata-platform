import { DatePipe } from '@angular/common';
import { Component, inject, OnDestroy, OnInit } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { interval, Subscription, switchMap, takeWhile } from 'rxjs';
import { DataSourcesService } from '../../core/api/data-sources.service';
import { ScansService } from '../../core/api/scans.service';
import { DataSource, Scan, ScanStatus } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-data-source-detail',
  standalone: true,
  imports: [RouterLink, MatButtonModule, LoadingComponent, DatePipe],
  template: `
    @if (loading) {
      <app-loading />
    } @else if (ds) {
      <div class="page-header">
        <h1>{{ ds.name }}</h1>
        <div>
          <button mat-stroked-button (click)="testConnection()" [disabled]="testing">Test connection</button>
          <button mat-flat-button color="primary" (click)="startScan()" [disabled]="scanning">Start scan</button>
          <a mat-button [routerLink]="['/data-sources', ds.id, 'edit']">Edit</a>
        </div>
      </div>
      @if (testMessage) {
        <div [class]="testOk ? 'success-banner' : 'error-banner'">{{ testMessage }}</div>
      }
      <div class="panel">
        <p><strong>Type:</strong> {{ ds.database_type }} · {{ ds.host }}:{{ ds.port }}/{{ ds.database_name }}</p>
        <p><strong>Status:</strong> {{ ds.status }}</p>
      </div>
      @if (activeScan) {
        <div class="panel">
          <h3>Active scan</h3>
          <p>Status: {{ scanStatus?.status ?? activeScan.status }}</p>
          @if (scanStatus) {
            <p>
              Schemas: {{ scanStatus.discovered_schema_count }} · Tables: {{ scanStatus.discovered_table_count }} ·
              Columns: {{ scanStatus.discovered_column_count }}
            </p>
          }
        </div>
      }
      <h3>Recent scans</h3>
      <table class="data-table panel">
        <thead>
          <tr>
            <th>Created</th>
            <th>Status</th>
            <th>Tables</th>
          </tr>
        </thead>
        <tbody>
          @for (s of scans; track s.id) {
            <tr>
              <td>{{ s.created_at | date: 'short' }}</td>
              <td>{{ s.status }}</td>
              <td>{{ s.discovered_table_count }}</td>
            </tr>
          }
        </tbody>
      </table>
    }
  `,
})
export class DataSourceDetailComponent implements OnInit, OnDestroy {
  private readonly route = inject(ActivatedRoute);
  private readonly dsApi = inject(DataSourcesService);
  private readonly scansApi = inject(ScansService);
  private pollSub?: Subscription;

  ds: DataSource | null = null;
  scans: Scan[] = [];
  loading = true;
  testing = false;
  scanning = false;
  testMessage = '';
  testOk = false;
  activeScan: Scan | null = null;
  scanStatus: ScanStatus | null = null;

  ngOnInit(): void {
    const id = this.route.snapshot.paramMap.get('id')!;
    this.dsApi.get(id).subscribe({
      next: (ds) => {
        this.ds = ds;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
    this.scansApi.listForSource(id).subscribe((p) => (this.scans = p.items));
  }

  ngOnDestroy(): void {
    this.pollSub?.unsubscribe();
  }

  testConnection(): void {
    if (!this.ds) return;
    this.testing = true;
    this.dsApi.testConnection(this.ds.id).subscribe({
      next: (r) => {
        this.testOk = r.success;
        this.testMessage = r.message ?? (r.success ? 'OK' : 'Failed');
        this.testing = false;
      },
      error: () => {
        this.testMessage = 'Test failed';
        this.testing = false;
      },
    });
  }

  startScan(): void {
    if (!this.ds) return;
    this.scanning = true;
    this.scansApi.start(this.ds.id).subscribe({
      next: (scan) => {
        this.activeScan = scan;
        this.scans = [scan, ...this.scans];
        this.pollScan(scan.id);
        this.scanning = false;
      },
      error: () => (this.scanning = false),
    });
  }

  private pollScan(scanId: string): void {
    this.pollSub?.unsubscribe();
    this.pollSub = interval(2000)
      .pipe(
        switchMap(() => this.scansApi.getStatus(scanId)),
        takeWhile((s) => s.status === 'PENDING' || s.status === 'RUNNING', true),
      )
      .subscribe((status) => {
        this.scanStatus = status;
        if (status.status === 'COMPLETED' || status.status === 'FAILED') {
          this.scansApi.listForSource(this.ds!.id).subscribe((p) => (this.scans = p.items));
        }
      });
  }
}
