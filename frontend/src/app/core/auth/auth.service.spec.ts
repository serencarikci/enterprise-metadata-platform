import { TestBed } from '@angular/core/testing';
import { HttpClientTestingModule, HttpTestingController } from '@angular/common/http/testing';
import { Router } from '@angular/router';
import { AuthService } from './auth.service';
import { environment } from '../../../environments/environment';

describe('AuthService', () => {
  let service: AuthService;
  let http: HttpTestingController;
  let router: jasmine.SpyObj<Router>;

  beforeEach(() => {
    router = jasmine.createSpyObj('Router', ['navigate']);
    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule],
      providers: [AuthService, { provide: Router, useValue: router }],
    });
    service = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
    localStorage.clear();
  });

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  it('stores tokens on login', () => {
    service.login('a@b.com', 'secret').subscribe();
    const req = http.expectOne(`${environment.apiUrl}/auth/login`);
    expect(req.request.method).toBe('POST');
    req.flush({ access_token: 'at', refresh_token: 'rt', token_type: 'bearer' });
    const me = http.expectOne(`${environment.apiUrl}/auth/me`);
    me.flush({ id: '1', email: 'a@b.com', full_name: 'A', role: 'ADMIN', is_active: true, created_at: '' });
    expect(localStorage.getItem('emp_access_token')).toBe('at');
    expect(service.isAuthenticated).toBeTrue();
  });

  it('clears storage on logout', () => {
    localStorage.setItem('emp_access_token', 'x');
    service.logout();
    expect(localStorage.getItem('emp_access_token')).toBeNull();
    expect(router.navigate).toHaveBeenCalledWith(['/login']);
  });
});
