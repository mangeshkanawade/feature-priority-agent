import { HttpClient, HttpEvent, HttpResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../environments/environment';
import {
  AdoConnectInput,
  AuthResponse,
  AuthUser,
  CustomerCreateInput,
  CustomerDetail,
  CustomerUpdateInput,
  DashboardSummary,
  Feature,
  FeatureDetail,
  FeatureStatus,
  HealthStatus,
  IntegrationOut,
  JiraConnectInput,
  LoginInput,
  ManualRequestInput,
  PipelineRunDetail,
  PipelineRunResult,
  PipelineRunSummary,
  RawRequest,
  RegisterInput,
  Roadmap,
  SyncResult,
} from './models';

@Injectable({
  providedIn: 'root',
})
export class Api {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = environment.apiBaseUrl;

  getHealth(): Observable<HealthStatus> {
    return this.http.get<HealthStatus>(`${this.baseUrl}/health`);
  }

  login(payload: LoginInput): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.baseUrl}/auth/login`, payload);
  }

  register(payload: RegisterInput): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.baseUrl}/auth/register`, payload);
  }

  getCurrentUser(): Observable<AuthUser> {
    return this.http.get<AuthUser>(`${this.baseUrl}/auth/me`);
  }

  listRequests(): Observable<RawRequest[]> {
    return this.http.get<RawRequest[]>(`${this.baseUrl}/requests`);
  }

  addManualRequest(payload: ManualRequestInput): Observable<RawRequest> {
    return this.http.post<RawRequest>(`${this.baseUrl}/requests`, payload);
  }

  addBulkRequests(payload: { text: string; source?: string }): Observable<{ inserted: number }> {
    return this.http.post<{ inserted: number }>(`${this.baseUrl}/requests/bulk-paste`, payload);
  }

  loadSampleData(): Observable<{ inserted: number }> {
    return this.http.post<{ inserted: number }>(`${this.baseUrl}/requests/sample-data`, {});
  }

  uploadCsv(file: File): Observable<{ inserted: number }> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post<{ inserted: number }>(`${this.baseUrl}/requests/upload`, formData);
  }

  /** Same endpoint, but streams HttpEvents (including UploadProgress) so the caller
   * can render a real percentage instead of an indeterminate spinner. */
  uploadCsvWithProgress(file: File): Observable<HttpEvent<{ inserted: number }>> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post<{ inserted: number }>(`${this.baseUrl}/requests/upload`, formData, {
      reportProgress: true,
      observe: 'events',
    });
  }

  listFeatures(): Observable<Feature[]> {
    return this.http.get<Feature[]>(`${this.baseUrl}/features`);
  }

  getFeature(id: number): Observable<FeatureDetail> {
    return this.http.get<FeatureDetail>(`${this.baseUrl}/features/${id}`);
  }

  updateFeatureStatus(id: number, status: FeatureStatus): Observable<Feature> {
    return this.http.patch<Feature>(`${this.baseUrl}/features/${id}/status`, { status });
  }

  runPipeline(): Observable<PipelineRunResult> {
    return this.http.post<PipelineRunResult>(`${this.baseUrl}/features/run-pipeline`, {});
  }

  getLatestRoadmap(): Observable<Roadmap> {
    return this.http.get<Roadmap>(`${this.baseUrl}/roadmap/latest`);
  }

  exportRoadmapJiraCsv(): Observable<HttpResponse<Blob>> {
    return this.http.get(`${this.baseUrl}/roadmap/latest/export/jira.csv`, {
      responseType: 'blob',
      observe: 'response',
    });
  }

  exportRoadmapJiraJson(): Observable<HttpResponse<Blob>> {
    return this.http.get(`${this.baseUrl}/roadmap/latest/export/jira.json`, {
      responseType: 'blob',
      observe: 'response',
    });
  }

  exportBacklogJiraCsv(): Observable<HttpResponse<Blob>> {
    return this.http.get(`${this.baseUrl}/features/export/jira.csv`, {
      responseType: 'blob',
      observe: 'response',
    });
  }

  exportBacklogJiraJson(): Observable<HttpResponse<Blob>> {
    return this.http.get(`${this.baseUrl}/features/export/jira.json`, {
      responseType: 'blob',
      observe: 'response',
    });
  }

  getDashboardSummary(): Observable<DashboardSummary> {
    return this.http.get<DashboardSummary>(`${this.baseUrl}/dashboard/summary`);
  }

  listCustomers(): Observable<CustomerDetail[]> {
    return this.http.get<CustomerDetail[]>(`${this.baseUrl}/customers`);
  }

  updateCustomer(id: number, payload: CustomerUpdateInput): Observable<CustomerDetail> {
    return this.http.patch<CustomerDetail>(`${this.baseUrl}/customers/${id}`, payload);
  }

  clearAllData(): Observable<{ status: string }> {
    return this.http.post<{ status: string }>(`${this.baseUrl}/admin/clear-all-data`, {});
  }

  createCustomer(payload: CustomerCreateInput): Observable<CustomerDetail> {
    return this.http.post<CustomerDetail>(`${this.baseUrl}/customers`, payload);
  }

  listIntegrations(): Observable<IntegrationOut[]> {
    return this.http.get<IntegrationOut[]>(`${this.baseUrl}/integrations`);
  }

  connectJira(payload: JiraConnectInput): Observable<IntegrationOut> {
    return this.http.post<IntegrationOut>(`${this.baseUrl}/integrations/jira/connect`, payload);
  }

  connectAdo(payload: AdoConnectInput): Observable<IntegrationOut> {
    return this.http.post<IntegrationOut>(`${this.baseUrl}/integrations/ado/connect`, payload);
  }

  syncIntegration(id: number): Observable<SyncResult> {
    return this.http.post<SyncResult>(`${this.baseUrl}/integrations/${id}/sync`, {});
  }

  disconnectIntegration(id: number): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/integrations/${id}`);
  }

  listPipelineRuns(): Observable<PipelineRunSummary[]> {
    return this.http.get<PipelineRunSummary[]>(`${this.baseUrl}/history`);
  }

  getPipelineRun(id: number): Observable<PipelineRunDetail> {
    return this.http.get<PipelineRunDetail>(`${this.baseUrl}/history/${id}`);
  }
}
