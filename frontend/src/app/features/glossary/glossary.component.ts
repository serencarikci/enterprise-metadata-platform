import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { GlossaryService } from '../../core/api/tags-glossary.service';
import { GlossaryTerm } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-glossary',
  standalone: true,
  imports: [ReactiveFormsModule, MatFormFieldModule, MatInputModule, MatButtonModule, LoadingComponent],
  template: `
    <div class="page-header"><h1>Business glossary</h1></div>
    <form class="panel" [formGroup]="form" (ngSubmit)="create()">
      <mat-form-field appearance="outline" class="full">
        <mat-label>Term</mat-label>
        <input matInput formControlName="name" />
      </mat-form-field>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Definition</mat-label>
        <textarea matInput rows="3" formControlName="definition"></textarea>
      </mat-form-field>
      <button mat-flat-button color="primary" type="submit">Add term</button>
    </form>
    @if (loading) {
      <app-loading />
    } @else {
      @for (term of terms; track term.id) {
        <div class="panel">
          <h3>{{ term.name }} <small>({{ term.status }})</small></h3>
          <p>{{ term.definition }}</p>
        </div>
      }
    }
  `,
  styles: `.full { width: 100%; display: block; }`,
})
export class GlossaryComponent implements OnInit {
  private readonly glossary = inject(GlossaryService);
  private readonly fb = inject(FormBuilder);
  terms: GlossaryTerm[] = [];
  loading = true;
  readonly form = this.fb.nonNullable.group({ name: '', definition: '' });

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.glossary.list().subscribe({
      next: (t) => {
        this.terms = t;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }

  create(): void {
    const v = this.form.getRawValue();
    if (!v.name || !v.definition) return;
    this.glossary.create(v).subscribe(() => {
      this.form.reset();
      this.load();
    });
  }
}
