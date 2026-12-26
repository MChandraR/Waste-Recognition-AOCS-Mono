const API_BASE = import.meta.env.VITE_API_BASE || '';

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem('aocs_token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...getAuthHeaders(),
      ...(options.headers || {}),
    },
  });

  if (!res.ok) {
    if (res.status === 401) {
      localStorage.removeItem('aocs_token');
      window.dispatchEvent(new CustomEvent('aocs:session-expired'));
    }
    const text = await res.text().catch(() => '');
    throw new Error(text || `HTTP ${res.status}`);
  }
  const json = await res.json();
  return (json && typeof json === 'object' && 'data' in json && json.data !== undefined && json.data !== null
    ? json.data
    : json) as T;
}

export async function fetchAocsRounds(search = '', limit = 50): Promise<AOCSRoundResponse[]> {
  const params = new URLSearchParams();
  if (search.trim()) params.set('search', search.trim());
  params.set('limit', String(limit));
  return request<AOCSRoundResponse[]>(`/api/aocs/rounds?${params.toString()}`);
}

export interface AOCSRoundDetails {
  round: AOCSRoundResponse;
  training_sessions: Record<string, unknown>[];
  global_weights: Record<string, unknown>[];
  model_evaluations: Record<string, unknown>[];
}

export async function fetchAocsRoundDetails(roundId: string): Promise<AOCSRoundDetails> {
  return request<AOCSRoundDetails>(`/api/aocs/round/${encodeURIComponent(roundId)}/details`);
}

export async function updateAocsRoundName(
  roundId: string,
  roundName: string
): Promise<AOCSRoundResponse> {
  return request<AOCSRoundResponse>(`/api/aocs/round/${encodeURIComponent(roundId)}/name`, {
    method: 'PUT',
    body: JSON.stringify({ round_name: roundName }),
  });
}

export interface BackgroundJobInfo {
  job_id: string;
  job_type: 'AGGREGATION' | 'EVALUATION';
  status: 'running' | 'completed' | 'failed';
  progress_percent?: number;
  current_step?: string;
  estimated_remaining_seconds?: number | null;
  already_running?: boolean;
  message?: string;
  result?: Record<string, unknown> | null;
  error?: string | null;
}

export async function fetchJobStatus(jobId: string): Promise<BackgroundJobInfo> {
  return request<BackgroundJobInfo>(`/api/jobs/${jobId}`);
}

export async function fetchActiveJobs(): Promise<BackgroundJobInfo[]> {
  return request<BackgroundJobInfo[]>('/api/jobs/active');
}

export interface MobileLogItem {
  _id: string;
  log_type: 'CRASH' | 'ERROR';
  message: string;
  stack_trace?: string | null;
  device_info?: Record<string, unknown>;
  app_version?: string | null;
  user_id?: string | null;
  screen?: string | null;
  client_timestamp?: number;
  created_at: number;
}

export async function fetchMobileLogs(limit = 100): Promise<MobileLogItem[]> {
  return request<MobileLogItem[]>(`/api/logs/mobile?limit=${limit}`);
}

export interface AOCSClientStat {
  user_id?: string;
  client_id?: string;
  username?: string;
  norm?: number;
  update_norm?: number;
  weighted_norm?: number;
  weight?: number;
  client_weight?: number;
  probability?: number;
  sampling_prob?: number;
  sampling_random_draw?: number;
  sampling_seed?: number | null;
  p_i?: number;
  selected?: boolean;
  uploaded?: boolean;
  weight_uploaded?: boolean;
  data_count?: number;
  num_sample?: number;
  model_version?: number | string;
  updated_at?: string;
}

export interface AOCSCalibrationStep {
  iteration?: number;
  I_k?: number;
  P_k?: number;
  C_k?: number;
}

export interface AOCSRoundResponse {
  round_id?: string;
  round_number?: number;
  round?: number;
  current_round?: number;
  model_version?: number | string;
  status?: string;
  expected_batch_size?: number;
  j_max?: number;
  eta_g?: number;
  total_participants?: number;
  total_clients?: number;
  selected_count?: number;
  uploaded_weight_count?: number;
  u_total?: number;
  calibration_history?: AOCSCalibrationStep[];
  participants?: AOCSClientStat[];
  clients?: AOCSClientStat[];
  client_norms?: AOCSClientStat[];
  [key: string]: unknown;
}

export interface AOCSConfig {
  enable_aocs?: boolean;
  expected_batch_size?: number;
  j_max?: number;
  eta_g?: number;
  auto_update_model?: boolean;
  bypass_aocs_weight_upload?: boolean;
  [key: string]: unknown;
}

export interface GlobalModelInfo {
  model_version?: number | string;
  version?: number | string;
  accuracy?: number;
  loss?: number;
  updated_at?: string;
  [key: string]: unknown;
}

export interface ModelEvaluationItem {
  accuracy: number[];
  error_rate: number[];
  recall: number[];
  precision: number[];
  f1_score: number[];
  loss: number;
  confusion_matrix: number[][];
  model_version: string;
  created_at: number;
}

export interface UserItem {
  id: string;
  username: string;
  email: string;
  role: string;
  is_assigned: boolean;
}

export interface CreateUserPayload {
  username: string;
  password: string;
  email: string;
  role: string;
  is_assigned: boolean;
}

export interface UpdateUserPayload {
  id: string;
  username: string;
  password: string;
  email: string;
  role: string;
  is_assigned: boolean;
}

export const api = {
  login: (username: string, password: string) =>
    request<{
      authToken?: string;
      access_token?: string;
      token?: string;
      userId?: string;
      expiresAt?: number;
    }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),

  getCurrentRound: () => request<AOCSRoundResponse>('/api/aocs/round/current'),

  getAocsStatus: () => request<Record<string, unknown>>('/api/aocs/status'),

  getAocsConfig: () => request<AOCSConfig>('/api/aocs/config'),

  updateAocsConfig: (config: AOCSConfig) =>
    request<AOCSConfig>('/api/aocs/config', {
      method: 'PUT',
      body: JSON.stringify(config),
    }),

  triggerSelection: (expectedBatchSize?: number) =>
    request<Record<string, unknown>>('/api/aocs/round/select', {
      method: 'POST',
      body: JSON.stringify(
        expectedBatchSize ? { expected_batch_size: expectedBatchSize } : {},
      ),
    }),

  getModelInfo: () => request<GlobalModelInfo>('/api/model/info'),

  getModelWeights: () => request<{ weights?: unknown[]; data?: unknown[] }>('/api/model/weights'),

  triggerAggregation: () => request<Record<string, unknown>>('/api/model/update'),

  evaluateModel: () => request<Record<string, unknown>>('/api/model/evaluate'),

  getEvaluationResults: () => request<ModelEvaluationItem[]>('/api/model/evaluation'),
  resetRound: () =>
    request<Record<string, unknown>>('/api/aocs/round/reset', {
      method: 'POST',
    }),

  getUsers: () => request<UserItem[]>('/api/users'),

  createUser: (payload: CreateUserPayload) =>
    request<UserItem>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateUser: (payload: UpdateUserPayload) =>
    request<UserItem>('/api/users', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  deleteUser: (id: string) =>
    request<Record<string, unknown>>(
      `/api/users?id=${encodeURIComponent(id)}`,
      { method: 'DELETE' },
    ),

  removeAocsParticipant: (userId: string, roundId?: string) => {
    const query = roundId ? `?round_id=${encodeURIComponent(roundId)}` : '';
    return request<AOCSRoundResponse>(
      `/api/aocs/round/participant/${encodeURIComponent(userId)}${query}`,
      { method: 'DELETE' },
    );
  },
};
