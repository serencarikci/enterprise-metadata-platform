import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { AuthService } from '../../core/auth/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [ReactiveFormsModule, MatCardModule, MatFormFieldModule, MatInputModule, MatButtonModule],
  template: `
    <div class="login-page">
      <mat-card>
        <mat-card-header>
          <mat-card-title>Enterprise Metadata Platform</mat-card-title>
          <mat-card-subtitle>Sign in to continue</mat-card-subtitle>
        </mat-card-header>
        <mat-card-content>
          @if (error) {
            <div class="error-banner">{{ error }}</div>
          }
          <form [formGroup]="form" (ngSubmit)="submit()">
            <mat-form-field appearance="outline" class="full">
              <mat-label>Email</mat-label>
              <input matInput type="email" formControlName="email" />
            </mat-form-field>
            <mat-form-field appearance="outline" class="full">
              <mat-label>Password</mat-label>
              <input matInput type="password" formControlName="password" />
            </mat-form-field>
            <button mat-flat-button color="primary" type="submit" [disabled]="form.invalid || loading">
              {{ loading ? 'Signing in…' : 'Sign in' }}
            </button>
          </form>
        </mat-card-content>
      </mat-card>
    </div>
  `,
  styles: `
    .login-page {
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: 1.5rem;
      background-color: #ffffff;
      background-image:
        radial-gradient(circle at 15% 20%, rgba(225, 29, 72, 0.12), transparent 32%),
        radial-gradient(circle at 85% 15%, rgba(14, 165, 233, 0.14), transparent 30%),
        radial-gradient(circle at 70% 80%, rgba(124, 58, 237, 0.12), transparent 34%),
        radial-gradient(circle at 25% 85%, rgba(234, 88, 12, 0.1), transparent 28%);
    }
    mat-card {
      width: 100%;
      max-width: 420px;
      padding: 0.5rem 0.25rem 0.75rem;
      border: 2px solid #fce7f3;
      border-radius: 22px !important;
      box-shadow: 0 16px 40px rgba(225, 29, 72, 0.1) !important;
      font-family: 'Nunito', sans-serif !important;
    }
    mat-card-header {
      display: block;
      margin-bottom: 1.25rem;
      padding: 1.25rem 1.25rem 0 !important;
    }
    mat-card-title {
      font-family: 'Nunito', sans-serif !important;
      font-weight: 800 !important;
      font-size: 1.4rem !important;
      line-height: 1.35 !important;
      margin: 0 0 0.75rem !important;
      background: linear-gradient(90deg, #e11d48, #ea580c, #7c3aed);
      -webkit-background-clip: text;
      background-clip: text;
      color: transparent !important;
    }
    mat-card-subtitle {
      font-family: 'Nunito', sans-serif !important;
      color: #0d9488 !important;
      font-weight: 700 !important;
      font-size: 1rem !important;
      line-height: 1.4 !important;
      margin: 0 !important;
    }
    mat-card-content {
      padding: 0 1.25rem 1.25rem !important;
    }
    form {
      display: flex;
      flex-direction: column;
      gap: 0.35rem;
      margin-top: 0.5rem;
    }
    .full {
      width: 100%;
      display: block;
    }
    .mat-mdc-form-field {
      margin-bottom: 0.35rem;
    }
    button {
      width: 100%;
      margin-top: 0.85rem;
      border-radius: 999px !important;
      font-family: 'Nunito', sans-serif !important;
      font-weight: 800 !important;
    }
  `,
})
export class LoginComponent {
  private readonly fb = inject(FormBuilder);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  loading = false;
  error = '';

  readonly form = this.fb.nonNullable.group({
    email: ['admin@example.com', [Validators.required, Validators.email]],
    password: ['Admin123!', Validators.required],
  });

  submit(): void {
    if (this.form.invalid) return;
    this.loading = true;
    this.error = '';
    const { email, password } = this.form.getRawValue();
    this.auth.login(email, password).subscribe({
      next: () => void this.router.navigate(['/dashboard']),
      error: (err) => {
        this.error = err.error?.message ?? 'Login failed';
        this.loading = false;
      },
      complete: () => (this.loading = false),
    });
  }
}
