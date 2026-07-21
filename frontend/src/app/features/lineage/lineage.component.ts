import { Component, ElementRef, inject, viewChild } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatButtonModule } from '@angular/material/button';
import { LineageService } from '../../core/api/lineage.service';
import { renderCytoscapeGraph } from '../../shared/cytoscape.util';

@Component({
  selector: 'app-lineage',
  standalone: true,
  imports: [ReactiveFormsModule, MatFormFieldModule, MatInputModule, MatSelectModule, MatButtonModule],
  template: `
    <div class="page-header"><h1>Data lineage</h1></div>
    <form class="panel row" [formGroup]="form" (ngSubmit)="load()">
      <mat-form-field appearance="outline">
        <mat-label>Asset type</mat-label>
        <mat-select formControlName="assetType">
          <mat-option value="TABLE">TABLE</mat-option>
          <mat-option value="COLUMN">COLUMN</mat-option>
        </mat-select>
      </mat-form-field>
      <mat-form-field appearance="outline" class="grow">
        <mat-label>Asset ID</mat-label>
        <input matInput formControlName="assetId" />
      </mat-form-field>
      <button mat-flat-button color="primary" type="submit">Load graph</button>
    </form>
    <div #cyHost class="cy-container"></div>
  `,
  styles: `
    .row {
      display: flex;
      gap: 1rem;
      flex-wrap: wrap;
    }
    .grow {
      flex: 1;
      min-width: 240px;
    }
  `,
})
export class LineageComponent {
  private readonly lineage = inject(LineageService);
  private readonly fb = inject(FormBuilder);
  readonly cyHost = viewChild<ElementRef<HTMLElement>>('cyHost');

  readonly form = this.fb.nonNullable.group({
    assetType: 'TABLE',
    assetId: '',
  });

  load(): void {
    const { assetType, assetId } = this.form.getRawValue();
    const host = this.cyHost()?.nativeElement;
    if (!assetId || !host) return;
    this.lineage.getAssetGraph(assetType, assetId).subscribe({
      next: (g) => {
        if (!g.nodes?.length) return;
        renderCytoscapeGraph(
          host,
          g.nodes.map((n) => ({ id: n.id, label: n.display_name ?? n.id })),
          g.edges.map((e) => ({ source: e.source, target: e.target, label: e.lineage_type })),
        );
      },
    });
  }
}
