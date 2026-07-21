import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpRequest } from '@angular/common/http';
import { authInterceptor } from './auth.interceptor';
import { AuthService } from './auth.service';

describe('authInterceptor', () => {
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), AuthService],
    });
    localStorage.setItem('emp_access_token', 'test-token');
  });

  afterEach(() => localStorage.clear());

  it('adds Authorization header when token present', () => {
    const next = jasmine.createSpy('next').and.callFake((req: HttpRequest<unknown>) => req);
    TestBed.runInInjectionContext(() => {
      authInterceptor(new HttpRequest('GET', '/api/v1/dashboard'), next);
    });
    const passed = next.calls.mostRecent().args[0] as HttpRequest<unknown>;
    expect(passed.headers.get('Authorization')).toBe('Bearer test-token');
  });
});
