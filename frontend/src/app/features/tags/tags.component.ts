import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { TagsService } from '../../core/api/tags-glossary.service';
import { Tag } from '../../core/models/api.models';
import { LoadingComponent } from '../../shared/loading.component';

@Component({
  selector: 'app-tags',
  standalone: true,
  imports: [ReactiveFormsModule, MatFormFieldModule, MatInputModule, MatButtonModule, LoadingComponent],
  template: `
    <div class="page-header"><h1>Tags</h1></div>
    <form class="panel row" [formGroup]="form" (ngSubmit)="create()">
      <mat-form-field appearance="outline">
        <mat-label>Name</mat-label>
        <input matInput formControlName="name" />
      </mat-form-field>
      <mat-form-field appearance="outline">
        <mat-label>Description</mat-label>
        <input matInput formControlName="description" />
      </mat-form-field>
      <button mat-flat-button color="primary" type="submit">Add tag</button>
    </form>
    @if (loading) {
      <app-loading />
    } @else {
      <table class="data-table panel">
        @for (t of tagList; track t.id) {
          <tr>
            <td>{{ t.name }}</td>
            <td>{{ t.tag_type }}</td>
            <td>{{ t.description }}</td>
          </tr>
        }
      </table>
    }
  `,
  styles: `.row { display: flex; gap: 1rem; flex-wrap: wrap; }`,
})
export class TagsComponent implements OnInit {
  private readonly tagsApi = inject(TagsService);
  private readonly fb = inject(FormBuilder);
  tagList: Tag[] = [];
  loading = true;
  readonly form = this.fb.nonNullable.group({ name: '', description: '' });

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.tagsApi.list().subscribe({
      next: (t) => {
        this.tagList = t;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }

  create(): void {
    const v = this.form.getRawValue();
    if (!v.name) return;
    this.tagsApi.create(v).subscribe(() => {
      this.form.reset();
      this.load();
    });
  }
}
