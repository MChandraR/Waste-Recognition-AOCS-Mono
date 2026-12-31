import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  CheckCircle2,
  Cpu,
  Info,
  Layers,
  LogIn,
  LogOut,
  Play,
  RefreshCw,
  Settings,
  Sliders,
  Trash2,
  Users,
  X,
  Zap,
} from 'lucide-react';
import {
  api,
  type AOCSClientStat,
  type AOCSConfig,
  type AOCSRoundResponse,
  type BackgroundJobInfo,
  fetchActiveJobs,
  fetchJobStatus,
  updateAocsRoundName,
  type GlobalModelInfo,
  type ModelEvaluationItem,
} from './services/api';
import UserManagement from './components/UserManagement';
import MobileLogs from './components/MobileLogs';
import AOCSHistory from './components/AOCSHistory';

function extractClients(roundData: AOCSRoundResponse | null): AOCSClientStat[] {
  if (!roundData) return [];
  if (Array.isArray(roundData.participants)) return roundData.participants;
  if (Array.isArray(roundData.clients)) return roundData.clients;
  if (Array.isArray(roundData.client_norms)) return roundData.client_norms;
  return [];
}

function formatNumber(val: unknown, digits = 4): string {
  if (typeof val === 'number' && Number.isFinite(val)) {
    return val.toFixed(digits);
  }
  return '—';
}

export default function App() {
  const [roundData, setRoundData] = useState<AOCSRoundResponse | null>(null);
  const [modelInfo, setModelInfo] = useState<GlobalModelInfo | null>(null);
  const [config, setConfig] = useState<AOCSConfig>({});
  const [weightsCount, setWeightsCount] = useState<number>(0);
  const [evalList, setEvalList] = useState<ModelEvaluationItem[]>([]);
  const [selectedEvalIdx, setSelectedEvalIdx] = useState<number>(0);

  const [loading, setLoading] = useState<boolean>(false);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [showAuth, setShowAuth] = useState<boolean>(false);
  const [username, setUsername] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const [hasToken, setHasToken] = useState<boolean>(
    Boolean(localStorage.getItem('aocs_token')),
  );
  const [activeTab, setActiveTab] = useState<'monitoring' | 'users' | 'logs' | 'history'>('monitoring');
  const [trackedJob, setTrackedJob] = useState<BackgroundJobInfo | null>(null);
  const [activeLabelInfo, setActiveLabelInfo] = useState<string | null>(null);
  const [currentRoundNameInput, setCurrentRoundNameInput] = useState('');
  const [renamingCurrentRound, setRenamingCurrentRound] = useState(false);

  const WASTE_CLASS_LABELS = ['Plastik', 'Kertas', 'Kaca', 'Logam', 'Kardus', 'Lainnya'];
  const [selectedClientDetail, setSelectedClientDetail] =
    useState<AOCSClientStat | null>(null);
  const [removingParticipantId, setRemovingParticipantId] = useState<string | null>(null);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [roundRes, modelRes, configRes, weightsRes, evalRes] = await Promise.allSettled([
        api.getCurrentRound(),
        api.getModelInfo(),
        api.getAocsConfig(),
        api.getModelWeights(),
        api.getEvaluationResults(),
      ]);

      if (roundRes.status === 'fulfilled') setRoundData(roundRes.value);
      if (modelRes.status === 'fulfilled') setModelInfo(modelRes.value);
      if (configRes.status === 'fulfilled') setConfig(configRes.value);
      if (weightsRes.status === 'fulfilled') {
        const list = weightsRes.value.weights ?? weightsRes.value.data ?? [];
        setWeightsCount(Array.isArray(list) ? list.length : 0);
      }
      if (evalRes.status === 'fulfilled' && Array.isArray(evalRes.value)) {
        setEvalList(evalRes.value);
        setSelectedEvalIdx(Math.max(0, evalRes.value.length - 1));
      }

      const firstRejected = [roundRes, modelRes, configRes].find(
        (r) => r.status === 'rejected',
      ) as PromiseRejectedResult | undefined;
      if (firstRejected) {
        setError(firstRejected.reason?.message || 'Failed to load some endpoints');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  useEffect(() => {
    const handleSessionExpired = () => {
      localStorage.removeItem('aocs_token');
      setHasToken(false);
      setShowAuth(true);
      setError('Session expired. Please sign in again.');
    };
    window.addEventListener('aocs:session-expired', handleSessionExpired);
    return () => {
      window.removeEventListener('aocs:session-expired', handleSessionExpired);
    };
  }, []);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionLoading('login');
    setError(null);
    try {
      const res = await api.login(username, password);
      const token = res.authToken || res.access_token || res.token;
      if (token) {
        localStorage.setItem('aocs_token', token);
        setHasToken(true);
        setShowAuth(false);
        setNotice('Authenticated successfully.');
        fetchAll();
      } else {
        setError('No token returned from /api/auth/login');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setActionLoading(null);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('aocs_token');
    setHasToken(false);
    setNotice('Signed out.');
  };

  const handleTriggerSelection = async () => {
    setActionLoading('select');
    setError(null);
    setNotice(null);
    try {
      await api.triggerSelection(config.expected_batch_size);
      setNotice('AOCS client selection triggered for current round.');
      await fetchAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to trigger selection');
    } finally {
      setActionLoading(null);
    }
  };

  const handleTriggerAggregation = async () => {
    setActionLoading('aggregate');
    setError(null);
    setNotice(null);
    try {
      const res = (await api.triggerAggregation()) as unknown as BackgroundJobInfo;
      if (res?.job_id) {
        setTrackedJob({
          job_id: res.job_id,
          job_type: 'AGGREGATION',
          status: 'running',
          progress_percent: 0,
          current_step: res.already_running ? 'Resuming active aggregation job...' : 'Aggregation started...',
        });
        setNotice(
          res.already_running
            ? `Aggregation already running (Job ID: ${res.job_id})`
            : `Aggregation started (Job ID: ${res.job_id})`
        );
      } else {
        setNotice('Global model aggregation & weight update triggered.');
        await fetchAll();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to trigger aggregation');
    } finally {
      setActionLoading(null);
    }
  };

  const handleEvaluateModel = async () => {
    setActionLoading('evaluate');
    setError(null);
    setNotice(null);
    try {
      const res = (await api.evaluateModel()) as unknown as BackgroundJobInfo;
      if (res?.job_id) {
        setTrackedJob({
          job_id: res.job_id,
          job_type: 'EVALUATION',
          status: 'running',
          progress_percent: 0,
          current_step: res.already_running ? 'Resuming active evaluation job...' : 'Evaluation started...',
        });
        setNotice(
          res.already_running
            ? `Evaluation already running (Job ID: ${res.job_id})`
            : `Evaluation started (Job ID: ${res.job_id})`
        );
      } else {
        setNotice('Model evaluation completed on server.');
        await fetchAll();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to evaluate model');
    } finally {
      setActionLoading(null);
    }
  };

  useEffect(() => {
    if (!hasToken) return;
    fetchActiveJobs()
      .then((jobs) => {
        if (Array.isArray(jobs) && jobs.length > 0) {
          setTrackedJob(jobs[0]);
        }
      })
      .catch(() => {});
  }, [hasToken]);

  useEffect(() => {
    if (!trackedJob || trackedJob.status !== 'running') return;
    const timer = window.setInterval(async () => {
      try {
        const latest = await fetchJobStatus(trackedJob.job_id);
        setTrackedJob(latest);
        if (latest.status === 'completed') {
          setNotice(`${latest.job_type} job (${latest.job_id}) completed.`);
          await fetchAll();
        } else if (latest.status === 'failed') {
          setError(`${latest.job_type} job failed: ${latest.error || 'Unknown error'}`);
        }
      } catch {
        // ignore transient polling errors
      }
    }, 1500);
    return () => window.clearInterval(timer);
  }, [trackedJob?.job_id, trackedJob?.status, fetchAll]);

  const handleResetRound = async () => {
    if (
      !window.confirm(
        'Reset all AOCS rounds to #1? All current rounds, weights, and evaluations will be archived.',
      )
    ) {
      return;
    }
    setActionLoading('reset');
    setError(null);
    setNotice(null);
    try {
      await api.resetRound();
      setRoundData(null);
      setEvalList([]);
      setNotice('Rounds reset to #1 and previous data archived.');
      await fetchAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reset round');
    } finally {
      setActionLoading(null);
    }
  };

  const handleRemoveParticipant = async (
    e: React.MouseEvent,
    participant: AOCSClientStat,
  ) => {
    e.stopPropagation();
    const targetUserId = participant.user_id || participant.client_id;
    if (!targetUserId) {
      setError('User ID partisipan tidak ditemukan.');
      return;
    }
    const label = participant.username || targetUserId;
    if (
      !window.confirm(
        `Hapus "${label}" dari ronde AOCS ini? Data training_session dan global_weight terkait juga akan dihapus.`,
      )
    ) {
      return;
    }
    setRemovingParticipantId(targetUserId);
    setError(null);
    setNotice(null);
    try {
      await api.removeAocsParticipant(targetUserId, roundData?.round_id);
      if (selectedClientDetail?.user_id === targetUserId) {
        setSelectedClientDetail(null);
      }
      setNotice(`Partisipan "${label}" beserta data training & bobot terkait berhasil dihapus.`);
      await fetchAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Gagal menghapus partisipan');
    } finally {
      setRemovingParticipantId(null);
    }
  };

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionLoading('config');
    setError(null);
    setNotice(null);
    try {
      const updated = await api.updateAocsConfig(config);
      setConfig(updated);
      setNotice('AOCS configuration updated.');
      await fetchAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update config');
    } finally {
      setActionLoading(null);
    }
  };

  const clients = extractClients(roundData);
  const selectedClients =
    roundData?.selected_count ?? clients.filter((c) => c.selected).length;
  const activeRound =
    roundData?.round_number ?? roundData?.round ?? roundData?.current_round ?? '—';
  const modelVersion =
    modelInfo?.model_version ?? modelInfo?.version ?? roundData?.model_version ?? '—';
  const batchSize =
    config.expected_batch_size ?? roundData?.expected_batch_size ?? '—';

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-10 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-600 text-white">
              <Cpu className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-slate-900">
                AOCS Monitoring Dashboard
              </h1>
              <p className="text-xs text-slate-500">
                Waste Recognition Federated Learning
              </p>
            </div>
          </div>

          {/* Page Tabs */}
          <nav className="flex items-center rounded-lg border border-slate-200 bg-slate-100/80 p-1">
            <button
              type="button"
              onClick={() => setActiveTab('monitoring')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1 text-xs font-medium transition ${
                activeTab === 'monitoring'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              AOCS Monitoring
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('users')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1 text-xs font-medium transition ${
                activeTab === 'users'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Users className="h-3.5 w-3.5" />
              User Management
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('logs')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1 text-xs font-medium transition ${
                activeTab === 'logs'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              Error Logs
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('history')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1 text-xs font-medium transition ${
                activeTab === 'history'
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Layers className="h-3.5 w-3.5" />
              AOCS History
            </button>
          </nav>

          <div className="flex items-center gap-2">
            {activeTab === 'monitoring' && (
              <button
                onClick={fetchAll}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
                Refresh
              </button>
            )}

            {hasToken ? (
              <button
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign Out
              </button>
            ) : (
              <button
                onClick={() => setShowAuth((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
              >
                <LogIn className="h-3.5 w-3.5" />
                Auth Token
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
        {/* Optional Auth Panel */}
        {showAuth && (
          <form
            onSubmit={handleLogin}
            className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs"
          >
            <div>
              <label className="block text-xs font-medium text-slate-600">
                Username
              </label>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="mt-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-emerald-500 focus:outline-none"
                placeholder="admin"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-emerald-500 focus:outline-none"
                placeholder="••••••••"
              />
            </div>
            <button
              type="submit"
              disabled={actionLoading === 'login'}
              className="rounded-lg bg-emerald-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              {actionLoading === 'login' ? 'Signing in...' : 'Sign In'}
            </button>
          </form>
        )}

        {activeTab === 'users' ? (
          <UserManagement hasToken={hasToken} />
        ) : activeTab === 'logs' ? (
          <MobileLogs />
        ) : activeTab === 'history' ? (
          <AOCSHistory />
        ) : (
          <>
        {/* Alerts */}
        {trackedJob && trackedJob.status === 'running' && (
          <div className="rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-3 text-sm text-indigo-900">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="font-medium">
                {trackedJob.job_type} Job Running ({trackedJob.progress_percent ?? 0}%)
                {trackedJob.current_step ? ` — ${trackedJob.current_step}` : ''}
              </div>
              <div className="text-xs text-indigo-700">
                {typeof trackedJob.estimated_remaining_seconds === 'number'
                  ? `Est. remaining: ~${Math.ceil(trackedJob.estimated_remaining_seconds)}s`
                  : 'Estimating time...'}
              </div>
            </div>
            <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-indigo-200">
              <div
                className="h-full bg-indigo-600 transition-all duration-300"
                style={{ width: `${Math.min(100, Math.max(0, trackedJob.progress_percent ?? 0))}%` }}
              />
            </div>
          </div>
        )}
        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {error}
          </div>
        )}
        {notice && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            {notice}
          </div>
        )}

        {/* KPI Cards */}
        <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="flex items-center justify-between text-slate-500">
              <span className="text-xs font-medium">Global Model Version</span>
              <Layers className="h-4 w-4 text-emerald-600" />
            </div>
            <p className="mt-2 text-2xl font-semibold tracking-tight">
              v{String(modelVersion)}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Stored weights: {weightsCount}
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="flex items-center justify-between text-slate-500">
              <span className="text-xs font-medium">Active AOCS Round</span>
              <Activity className="h-4 w-4 text-blue-600" />
            </div>
            <p className="mt-2 text-2xl font-semibold tracking-tight">
              #{String(activeRound)}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Status: {roundData?.status ?? 'active'}
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="flex items-center justify-between text-slate-500">
              <span className="text-xs font-medium">Clients (Selected / Total)</span>
              <Users className="h-4 w-4 text-violet-600" />
            </div>
            <p className="mt-2 text-2xl font-semibold tracking-tight">
              {selectedClients} / {roundData?.total_participants ?? roundData?.total_clients ?? clients.length}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Bernoulli sampled S^k
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="flex items-center justify-between text-slate-500">
              <span className="text-xs font-medium">Expected Batch Size (m)</span>
              <Sliders className="h-4 w-4 text-amber-600" />
            </div>
            <p className="mt-2 text-2xl font-semibold tracking-tight">
              {String(batchSize)}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              j_max: {config.j_max ?? 4} · η_g: {config.eta_g ?? 1.0}
            </p>
          </div>
        </section>

        {/* Main Grid: Client Table + Control Panel */}
        <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Client Statistics Table */}
          <div className="rounded-xl border border-slate-200 bg-white shadow-xs lg:col-span-2">
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
              <div>
                <h2 className="text-sm font-semibold text-slate-900">
                  AOCS Client Statistics
                </h2>
                <p className="text-xs text-slate-500">
                  Per-client update norm u_i^k, calibrated probability p_i^k, and selection state · Klik baris klien untuk detail perhitungan AOCS
                </p>
              </div>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                {clients.length} clients
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50/70 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-3 font-medium">Client</th>
                    <th className="px-4 py-3 font-medium">Norm (u_i^k)</th>
                    <th className="px-4 py-3 font-medium">Prob (p_i^k)</th>
                    <th className="px-4 py-3 font-medium">Selected (S^k)</th>
                    <th className="px-4 py-3 font-medium">Weight Uploaded</th>
                    <th className="px-4 py-3 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {clients.length === 0 ? (
                    <tr>
                      <td
                        colSpan={6}
                        className="px-5 py-8 text-center text-xs text-slate-500"
                      >
                        No client statistics available for the current round yet.
                      </td>
                    </tr>
                  ) : (
                    clients.map((c, idx) => {
                      const rowKey = c.user_id || c.client_id || c.username || `client-${idx + 1}`;
                      const displayName = c.username || c.client_id || c.user_id || `client-${idx + 1}`;
                      const normVal = c.weighted_norm ?? c.update_norm ?? c.norm;
                      const probVal = c.sampling_prob ?? c.p_i ?? c.probability;
                      const isUploaded = Boolean(c.weight_uploaded ?? c.uploaded);
                      return (
                        <tr
                          key={rowKey}
                          onClick={() => setSelectedClientDetail(c)}
                          className="cursor-pointer transition hover:bg-emerald-50/40"
                          title="Klik untuk melihat rincian perhitungan AOCS"
                        >
                          <td className="px-5 py-3 font-medium text-slate-900">
                            <div className="flex items-center gap-1.5">
                              <span>{displayName}</span>
                              <Info className="h-3.5 w-3.5 text-slate-400" />
                            </div>
                          </td>
                          <td className="px-4 py-3 font-mono text-xs text-slate-700">
                            {formatNumber(normVal, 4)}
                          </td>
                          <td className="px-4 py-3 font-mono text-xs text-slate-700">
                            {formatNumber(probVal, 4)}
                          </td>
                          <td className="px-4 py-3">
                            {c.selected ? (
                              <span className="inline-flex items-center rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 ring-1 ring-emerald-600/20">
                                Selected
                              </span>
                            ) : (
                              <span className="inline-flex items-center rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                                Standby
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-3 text-xs text-slate-600">
                            {isUploaded ? 'Yes' : 'Pending'}
                          </td>
                          <td className="px-4 py-3 text-right">
                            <button
                              type="button"
                              onClick={(e) => handleRemoveParticipant(e, c)}
                              disabled={
                                removingParticipantId === (c.user_id || c.client_id)
                              }
                              className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                              title="Hapus client dari ronde AOCS ini"
                            >
                              <Trash2 className="h-3 w-3" />
                              {removingParticipantId === (c.user_id || c.client_id)
                                ? 'Menghapus...'
                                : 'Hapus'}
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Control & Aggregation Panel */}
          <div className="space-y-6">
            {/* Actions Card */}
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center gap-2">
                <Zap className="h-4 w-4 text-emerald-600" />
                <h2 className="text-sm font-semibold text-slate-900">
                  Round Actions
                </h2>
              </div>
              <p className="mt-1 text-xs text-slate-500">
                Trigger AOCS client sampling or aggregate weights from selected clients.
              </p>

              {(roundData?._id || roundData?.round_id) && (
                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    const rid = String(roundData?._id || roundData?.round_id || '');
                    const trimmed = currentRoundNameInput.trim();
                    if (!rid || !trimmed) return;
                    setRenamingCurrentRound(true);
                    setError(null);
                    try {
                      await updateAocsRoundName(rid, trimmed);
                      setNotice(`Round renamed to "${trimmed}".`);
                      await fetchAll();
                    } catch (err) {
                      setError(err instanceof Error ? err.message : 'Failed to rename round');
                    } finally {
                      setRenamingCurrentRound(false);
                    }
                  }}
                  className="mt-3 flex items-center gap-2"
                >
                  <input
                    type="text"
                    value={currentRoundNameInput}
                    onChange={(e) => setCurrentRoundNameInput(e.target.value)}
                    placeholder={
                      typeof roundData?.round_name === 'string' && roundData.round_name.trim()
                        ? roundData.round_name
                        : 'Nama ronde AOCS saat ini...'
                    }
                    className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs text-slate-700 focus:border-emerald-500 focus:outline-none"
                  />
                  <button
                    type="submit"
                    disabled={renamingCurrentRound || !currentRoundNameInput.trim()}
                    className="shrink-0 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                  >
                    {renamingCurrentRound ? 'Saving...' : 'Rename'}
                  </button>
                </form>
              )}

              <div className="mt-4 space-y-2.5">
                <button
                  onClick={handleTriggerSelection}
                  disabled={actionLoading !== null}
                  className="flex w-full items-center justify-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
                >
                  <Play className="h-4 w-4" />
                  {actionLoading === 'select'
                    ? 'Running Selection...'
                    : 'Trigger AOCS Selection'}
                </button>

                <button
                  onClick={handleTriggerAggregation}
                  disabled={actionLoading !== null}
                  className="flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                >
                  <RefreshCw
                    className={`h-4 w-4 ${actionLoading === 'aggregate' ? 'animate-spin' : ''}`}
                  />
                  {actionLoading === 'aggregate'
                    ? 'Aggregating...'
                    : 'Trigger Weight Aggregation'}
                </button>

                <button
                  onClick={handleEvaluateModel}
                  disabled={actionLoading !== null}
                  className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  <Activity className="h-4 w-4 text-blue-600" />
                  {actionLoading === 'evaluate'
                    ? 'Evaluating...'
                    : 'Evaluate Global Model'}
                </button>

                <button
                  onClick={handleResetRound}
                  disabled={actionLoading !== null}
                  className="flex w-full items-center justify-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-sm font-medium text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                >
                  <RefreshCw
                    className={`h-4 w-4 ${actionLoading === 'reset' ? 'animate-spin' : ''}`}
                  />
                  {actionLoading === 'reset' ? 'Resetting...' : 'Reset Round'}
                </button>
              </div>
            </div>

            {/* AOCS Config Card */}
            <form
              onSubmit={handleSaveConfig}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs"
            >
              <div className="flex items-center gap-2">
                <Settings className="h-4 w-4 text-slate-600" />
                <h2 className="text-sm font-semibold text-slate-900">
                  AOCS Configuration
                </h2>
              </div>

              <div className="mt-4 space-y-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600">
                    Expected Batch Size (m)
                  </label>
                  <input
                    type="number"
                    min={1}
                    value={config.expected_batch_size ?? ''}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        expected_batch_size: Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-emerald-500 focus:outline-none"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-600">
                      j_max
                    </label>
                    <input
                      type="number"
                      min={1}
                      value={config.j_max ?? ''}
                      onChange={(e) =>
                        setConfig({ ...config, j_max: Number(e.target.value) })
                      }
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-emerald-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600">
                      η_g (Server LR)
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      min={0.1}
                      value={config.eta_g ?? ''}
                      onChange={(e) =>
                        setConfig({ ...config, eta_g: Number(e.target.value) })
                      }
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-emerald-500 focus:outline-none"
                    />
                  </div>
                </div>

                {false && (
                  <>
                <label className="flex items-center gap-2 text-xs text-slate-700">
                  <input
                    type="checkbox"
                    checked={Boolean(config.enable_aocs)}
                    onChange={(e) =>
                      setConfig({ ...config, enable_aocs: e.target.checked })
                    }
                    className="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                  />
                  Enable AOCS Sampling
                </label>

                <label className="flex items-center gap-2 text-xs text-slate-700">
                  <input
                    type="checkbox"
                    checked={Boolean(config.auto_update_model)}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        auto_update_model: e.target.checked,
                      })
                    }
                    className="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                  />
                  Auto Update Global Model
                </label>

                <label className="flex items-start gap-2 text-xs text-slate-700">
                  <input
                    type="checkbox"
                    checked={Boolean(config.bypass_aocs_weight_upload)}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        bypass_aocs_weight_upload: e.target.checked,
                      })
                    }
                    className="mt-0.5 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                  />
                  <span>
                    Bypass AOCS Selection on Weight Upload
                    <span className="block text-[11px] text-slate-500">
                      Izinkan semua client (terpilih maupun tidak) tetap mengunggah bobot ke server
                    </span>
                  </span>
                </label>
                  </>
                )}

                <button
                  type="submit"
                  disabled={actionLoading === 'config'}
                  className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-4 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  {actionLoading === 'config' ? 'Saving...' : 'Save Config'}
                </button>
              </div>
            </form>
          </div>
        </section>

        {/* Model Evaluation Results Section */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Global Model Evaluation Results
              </h2>
              <p className="text-xs text-slate-500">
                Per-class metrics &amp; confusion matrix from GET /api/evaluation
              </p>
            </div>
            <div className="flex items-center gap-2">
              {evalList.length > 1 && (
                <select
                  value={selectedEvalIdx}
                  onChange={(e) => setSelectedEvalIdx(Number(e.target.value))}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:border-emerald-500 focus:outline-none"
                >
                  {evalList.map((item, idx) => (
                    <option key={`${item.created_at}-${idx}`} value={idx}>
                      v{item.model_version} (#{idx + 1})
                    </option>
                  ))}
                </select>
              )}
              <button
                onClick={handleEvaluateModel}
                disabled={actionLoading !== null}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                <Activity className="h-3.5 w-3.5 text-blue-600" />
                {actionLoading === 'evaluate' ? 'Evaluating...' : 'Run Evaluation'}
              </button>
            </div>
          </div>

          {(() => {
            const activeEval = evalList[selectedEvalIdx];
            if (!activeEval) {
              return (
                <p className="py-6 text-center text-xs text-slate-500">
                  No evaluation data yet. Click &ldquo;Evaluate Global Model&rdquo; or &ldquo;Run Evaluation&rdquo;.
                </p>
              );
            }

            const avg = (arr: number[]) =>
              arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0;
            const computeOverallAccuracy = (cm?: number[][], fallback?: number[]) => {
              if (!Array.isArray(cm) || cm.length === 0) {
                return fallback ? avg(fallback) : 0;
              }
              let correct = 0;
              let total = 0;
              for (let i = 0; i < cm.length; i++) {
                const row = cm[i] || [];
                for (let j = 0; j < row.length; j++) {
                  const val = Number(row[j]) || 0;
                  total += val;
                  if (i === j) correct += val;
                }
              }
              return total > 0 ? correct / total : fallback ? avg(fallback) : 0;
            };
            const computePrecisionRecall = (
              cm?: number[][],
              fallbackPrec?: number[],
              fallbackRec?: number[],
            ) => {
              if (!Array.isArray(cm) || cm.length === 0) {
                return {
                  precision: fallbackPrec ?? [],
                  recall: fallbackRec ?? [],
                };
              }
              const n = cm.length;
              const precision: number[] = [];
              const recall: number[] = [];
              for (let i = 0; i < n; i++) {
                const tp = Number(cm[i]?.[i]) || 0;
                const rowSum = (cm[i] || []).reduce((acc, v) => acc + (Number(v) || 0), 0);
                let colSum = 0;
                for (let r = 0; r < n; r++) {
                  colSum += Number(cm[r]?.[i]) || 0;
                }
                const fn = rowSum - tp;
                const fp = colSum - tp;
                precision.push(tp + fp > 0 ? tp / (tp + fp) : 0);
                recall.push(tp + fn > 0 ? tp / (tp + fn) : 0);
              }
              return { precision, recall };
            };
            const overallAcc = computeOverallAccuracy(
              activeEval.confusion_matrix,
              activeEval.accuracy,
            );
            const { precision: perClassPrecision, recall: perClassRecall } =
              computePrecisionRecall(
                activeEval.confusion_matrix,
                activeEval.precision,
                activeEval.recall,
              );
            const macroF1 = avg(activeEval.f1_score);
            const macroPrec = avg(perClassPrecision);
            const macroRec = avg(perClassRecall);

            const maxCm = Math.max(
              1,
              ...activeEval.confusion_matrix.flat(),
            );

            return (
              <div className="mt-4 space-y-6">
                {/* Performance Over Time Line Chart */}
                {evalList.length > 0 && (() => {
                  const points = evalList.map((item, idx) => ({
                    label: `v${item.model_version} #${idx + 1}`,
                    acc: computeOverallAccuracy(item.confusion_matrix, item.accuracy) * 100,
                    f1: avg(item.f1_score) * 100,
                  }));
                  const w = 640;
                  const h = 160;
                  const padX = 40;
                  const padY = 20;
                  const innerW = w - padX * 2;
                  const innerH = h - padY * 2;
                  const getX = (i: number) =>
                    points.length === 1
                      ? padX + innerW / 2
                      : padX + (i / (points.length - 1)) * innerW;
                  const getY = (val: number) =>
                    padY + innerH - (Math.max(0, Math.min(100, val)) / 100) * innerH;

                  const accPath = points
                    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${getX(i)} ${getY(p.acc)}`)
                    .join(' ');
                  const f1Path = points
                    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${getX(i)} ${getY(p.f1)}`)
                    .join(' ');

                  return (
                    <div className="rounded-lg border border-slate-200 p-4">
                      <div className="mb-2 flex items-center justify-between">
                        <h3 className="text-xs font-semibold text-slate-700">
                          Evaluation Performance Over Time (%)
                        </h3>
                        <div className="flex items-center gap-4 text-xs text-slate-600">
                          <span className="flex items-center gap-1.5">
                            <span className="h-2 w-2 rounded-full bg-emerald-500" />
                            Overall Accuracy
                          </span>
                          <span className="flex items-center gap-1.5">
                            <span className="h-2 w-2 rounded-full bg-blue-500" />
                            Macro F1-Score
                          </span>
                        </div>
                      </div>
                      <svg
                        viewBox={`0 0 ${w} ${h}`}
                        className="h-44 w-full overflow-visible"
                      >
                        {[0, 25, 50, 75, 100].map((tick) => {
                          const y = getY(tick);
                          return (
                            <g key={tick}>
                              <line
                                x1={padX}
                                y1={y}
                                x2={w - padX}
                                y2={y}
                                stroke="#e2e8f0"
                                strokeDasharray="3 3"
                              />
                              <text
                                x={padX - 6}
                                y={y + 3}
                                textAnchor="end"
                                className="fill-slate-400 text-[10px]"
                              >
                                {tick}%
                              </text>
                            </g>
                          );
                        })}

                        {points.length > 1 && (
                          <>
                            <path
                              d={accPath}
                              fill="none"
                              stroke="#10b981"
                              strokeWidth="2.5"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                            />
                            <path
                              d={f1Path}
                              fill="none"
                              stroke="#3b82f6"
                              strokeWidth="2.5"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                            />
                          </>
                        )}

                        {points.map((p, i) => {
                          const x = getX(i);
                          return (
                            <g key={i}>
                              <circle
                                cx={x}
                                cy={getY(p.acc)}
                                r="4"
                                className="fill-emerald-500 stroke-white"
                                strokeWidth="1.5"
                              >
                                <title>{`${p.label} — Accuracy: ${p.acc.toFixed(2)}%`}</title>
                              </circle>
                              <circle
                                cx={x}
                                cy={getY(p.f1)}
                                r="4"
                                className="fill-blue-500 stroke-white"
                                strokeWidth="1.5"
                              >
                                <title>{`${p.label} — F1: ${p.f1.toFixed(2)}%`}</title>
                              </circle>
                              <text
                                x={x}
                                y={h - 2}
                                textAnchor="middle"
                                className="fill-slate-500 text-[10px]"
                              >
                                {p.label}
                              </text>
                            </g>
                          );
                        })}
                      </svg>
                    </div>
                  );
                })()}

                {/* Summary KPIs */}
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                  <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3">
                    <span className="text-xs text-slate-500">Model Version</span>
                    <p className="mt-1 font-mono text-base font-semibold">
                      v{activeEval.model_version}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3">
                    <span className="text-xs text-slate-500">Loss</span>
                    <p className="mt-1 font-mono text-base font-semibold">
                      {activeEval.loss.toFixed(4)}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3">
                    <span className="text-xs text-slate-500">Overall Accuracy</span>
                    <p className="mt-1 font-mono text-base font-semibold text-emerald-700">
                      {(overallAcc * 100).toFixed(2)}%
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3">
                    <span className="text-xs text-slate-500">Macro Precision / Recall</span>
                    <p className="mt-1 font-mono text-sm font-semibold">
                      {(macroPrec * 100).toFixed(1)}% / {(macroRec * 100).toFixed(1)}%
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3">
                    <span className="text-xs text-slate-500">Macro F1-Score</span>
                    <p className="mt-1 font-mono text-base font-semibold text-blue-700">
                      {(macroF1 * 100).toFixed(2)}%
                    </p>
                  </div>
                </div>

                {/* Per-Class Metrics & Confusion Matrix */}
                <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                  {/* Per-Class Metrics */}
                  <div className="overflow-x-auto rounded-lg border border-slate-200">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-slate-200 bg-slate-50 text-slate-500">
                        <tr>
                          <th className="px-3 py-2 font-medium">Class</th>
                          <th className="px-3 py-2 font-medium">Accuracy</th>
                          <th className="px-3 py-2 font-medium">Precision</th>
                          <th className="px-3 py-2 font-medium">Recall</th>
                          <th className="px-3 py-2 font-medium">F1-Score</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 font-mono">
                        {activeEval.accuracy.map((accVal, idx) => (
                          <tr key={idx} className="hover:bg-slate-50/60">
                            <td className="px-3 py-2 font-sans font-medium text-slate-700">
                              <div className="relative inline-flex items-center gap-1.5">
                                <span>Class {idx}</span>
                                <button
                                  type="button"
                                  title={WASTE_CLASS_LABELS[idx] ?? `Class ${idx}`}
                                  onClick={() =>
                                    setActiveLabelInfo(
                                      activeLabelInfo === `pc-${idx}` ? null : `pc-${idx}`
                                    )
                                  }
                                  className="text-slate-400 hover:text-slate-700"
                                >
                                  <Info className="h-3.5 w-3.5" />
                                </button>
                                {activeLabelInfo === `pc-${idx}` && (
                                  <span className="absolute left-full top-1/2 z-20 ml-1.5 -translate-y-1/2 whitespace-nowrap rounded bg-slate-800 px-2 py-0.5 text-[11px] font-normal text-white shadow-sm">
                                    {WASTE_CLASS_LABELS[idx] ?? `Class ${idx}`}
                                  </span>
                                )}
                              </div>
                            </td>
                            <td className="px-3 py-2">
                              <div className="flex items-center gap-2">
                                <div className="h-1.5 w-14 overflow-hidden rounded-full bg-slate-200">
                                  <div
                                    className="h-full bg-emerald-500"
                                    style={{ width: `${Math.min(100, accVal * 100)}%` }}
                                  />
                                </div>
                                <span>{(accVal * 100).toFixed(1)}%</span>
                              </div>
                            </td>
                            <td className="px-3 py-2">
                              {((perClassPrecision[idx] ?? 0) * 100).toFixed(1)}%
                            </td>
                            <td className="px-3 py-2">
                              {((perClassRecall[idx] ?? 0) * 100).toFixed(1)}%
                            </td>
                            <td className="px-3 py-2">
                              {((activeEval.f1_score[idx] ?? 0) * 100).toFixed(1)}%
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* Confusion Matrix */}
                  <div className="overflow-x-auto rounded-lg border border-slate-200 p-3">
                    <h3 className="mb-2 text-xs font-semibold text-slate-700">
                      Confusion Matrix (Actual vs Predicted)
                    </h3>
                    <table className="w-full border-collapse text-center font-mono text-xs">
                      <thead>
                        <tr>
                          <th className="p-1 text-slate-400">A \ P</th>
                          {activeEval.confusion_matrix[0]?.map((_, cIdx) => (
                            <th key={cIdx} className="p-1 font-sans text-slate-500">
                              <div className="relative inline-flex items-center justify-center gap-0.5">
                                <span>C{cIdx}</span>
                                <button
                                  type="button"
                                  title={WASTE_CLASS_LABELS[cIdx] ?? `Class ${cIdx}`}
                                  onClick={() =>
                                    setActiveLabelInfo(
                                      activeLabelInfo === `cm-col-${cIdx}` ? null : `cm-col-${cIdx}`
                                    )
                                  }
                                  className="text-slate-400 hover:text-slate-700"
                                >
                                  <Info className="h-3 w-3" />
                                </button>
                                {activeLabelInfo === `cm-col-${cIdx}` && (
                                  <span className="absolute bottom-full left-1/2 z-20 mb-1 -translate-x-1/2 whitespace-nowrap rounded bg-slate-800 px-2 py-0.5 text-[11px] font-normal text-white shadow-sm">
                                    {WASTE_CLASS_LABELS[cIdx] ?? `Class ${cIdx}`}
                                  </span>
                                )}
                              </div>
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {activeEval.confusion_matrix.map((row, rIdx) => (
                          <tr key={rIdx}>
                            <td className="p-1 font-sans font-medium text-slate-500">
                              <div className="relative inline-flex items-center justify-center gap-0.5">
                                <span>C{rIdx}</span>
                                <button
                                  type="button"
                                  title={WASTE_CLASS_LABELS[rIdx] ?? `Class ${rIdx}`}
                                  onClick={() =>
                                    setActiveLabelInfo(
                                      activeLabelInfo === `cm-row-${rIdx}` ? null : `cm-row-${rIdx}`
                                    )
                                  }
                                  className="text-slate-400 hover:text-slate-700"
                                >
                                  <Info className="h-3 w-3" />
                                </button>
                                {activeLabelInfo === `cm-row-${rIdx}` && (
                                  <span className="absolute left-full top-1/2 z-20 ml-1 -translate-y-1/2 whitespace-nowrap rounded bg-slate-800 px-2 py-0.5 text-[11px] font-normal text-white shadow-sm">
                                    {WASTE_CLASS_LABELS[rIdx] ?? `Class ${rIdx}`}
                                  </span>
                                )}
                              </div>
                            </td>
                            {row.map((cell, cIdx) => {
                              const intensity = cell / maxCm;
                              const bg =
                                rIdx === cIdx
                                  ? `rgba(16, 185, 129, ${0.12 + intensity * 0.65})`
                                  : cell > 0
                                    ? `rgba(244, 63, 94, ${0.08 + intensity * 0.45})`
                                    : 'transparent';
                              return (
                                <td
                                  key={cIdx}
                                  className="border border-slate-100 px-2 py-1.5"
                                  style={{ backgroundColor: bg }}
                                >
                                  {Math.round(cell)}
                                </td>
                              );
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            );
          })()}
        </section>

        {/* AOCS Client Calculation Detail Dialog */}
        {selectedClientDetail && (() => {
          const c = selectedClientDetail;
          const clientName =
            c.username || c.client_id || c.user_id || 'Client';
          const nTotal =
            roundData?.total_participants ?? roundData?.total_clients ?? clients.length;
          const mVal = Number(
            roundData?.expected_batch_size ?? config.expected_batch_size ?? 1,
          );
          const uTotal = typeof roundData?.u_total === 'number' ? roundData.u_total : 0;
          const rawNorm = typeof c.update_norm === 'number' ? c.update_norm : undefined;
          const w_i = typeof c.client_weight === 'number' ? c.client_weight : c.weight;
          const u_i =
            typeof c.weighted_norm === 'number'
              ? c.weighted_norm
              : rawNorm !== undefined && w_i !== undefined
                ? w_i * rawNorm
                : c.norm;
          const p_i = c.sampling_prob ?? c.p_i ?? c.probability;
          const isUploaded = Boolean(c.weight_uploaded ?? c.uploaded);
          const initProb =
            uTotal > 0 && typeof u_i === 'number'
              ? Math.min((mVal * u_i) / uTotal, 1)
              : mVal >= nTotal && nTotal > 0
                ? 1
                : undefined;
          const aggScale =
            typeof w_i === 'number' && typeof p_i === 'number' && p_i > 0
              ? w_i / p_i
              : undefined;
          const calHistory = Array.isArray(roundData?.calibration_history)
            ? roundData.calibration_history
            : [];

          let explanation = '';
          if (c.selected === undefined || c.selected === null || p_i === undefined) {
            explanation =
              'Proses seleksi AOCS belum dijalankan atau belum memiliki data probabilitas untuk klien ini pada ronde saat ini.';
          } else if (p_i >= 0.9999) {
            if (mVal >= nTotal) {
              explanation = `Klien ini PASTI TERPILIH (p = 100%) karena target jumlah klien per ronde (m = ${mVal}) lebih besar atau sama dengan total klien yang berpartisipasi (n = ${nTotal}), sehingga algoritma AOCS menetapkan probabilitas 1.0 untuk seluruh partisipan.`;
            } else {
              explanation = `Klien ini PASTI TERPILIH (p = 100%) karena memiliki kontribusi weighted update norm (u_i = ${formatNumber(u_i, 4)}) yang sangat signifikan dibandingkan total norm ronde (u_total = ${formatNumber(uTotal, 4)}), sehingga probabilitasnya mencapai batas atas 1.0 setelah kalibrasi.`;
            }
          } else if (p_i <= 0) {
            explanation =
              'Klien ini TIDAK TERPILIH (p = 0%) karena nilai weighted update norm (u_i) bernilai 0, yang berarti pembaruan bobot lokal tidak menghasilkan perubahan signifikan terhadap model global.';
          } else if (c.selected) {
            explanation = `Klien ini TERPILIH melalui undian Independent Bernoulli Sampling dengan probabilitas ${(p_i * 100).toFixed(2)}%. Nilai probabilitas tersebut dihitung secara proporsional dari weighted update norm klien (u_i = ${formatNumber(u_i, 4)}) terhadap total norm seluruh klien (u_total = ${formatNumber(uTotal, 4)}) dengan target ekspektasi m = ${mVal}. Bobot klien akan diskalakan dengan faktor w_i / p_i agar agregasi FedAvg tetap unbiased.`;
          } else {
            explanation = `Klien ini TIDAK TERPILIH (Standby) pada ronde ini. Berdasarkan weighted update norm (u_i = ${formatNumber(u_i, 4)}) terhadap total norm ronde (u_total = ${formatNumber(uTotal, 4)}), klien memperoleh probabilitas terpilih sebesar ${(p_i * 100).toFixed(2)}%, namun tidak lolos pada pengundian acak Independent Bernoulli Sampling. Mekanisme ini mengurangi beban komunikasi sambil menjaga estimasi agregasi global tetap tak bias (unbiased).`;
          }

          return (
            <div
              className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
              onClick={() => setSelectedClientDetail(null)}
            >
              <div
                className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-xl"
                onClick={(e) => e.stopPropagation()}
              >
                {/* Header */}
                <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-base font-semibold text-slate-900">
                        Detail Perhitungan AOCS — {clientName}
                      </h3>
                      {c.selected ? (
                        <span className="inline-flex items-center rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 ring-1 ring-emerald-600/20">
                          Terpilih (S^k)
                        </span>
                      ) : (
                        <span className="inline-flex items-center rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                          Tidak Terpilih (Standby)
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      Ronde #{String(activeRound)} · Target m = {mVal} · Total Partisipan n = {nTotal} · Upload Bobot: {isUploaded ? 'Sudah' : 'Pending'}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setSelectedClientDetail(null)}
                    className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>

                {/* Penjelasan Singkat (Bahasa Indonesia) */}
                <div
                  className={`mt-4 rounded-xl border p-4 text-xs leading-relaxed ${
                    c.selected
                      ? 'border-emerald-200 bg-emerald-50/70 text-emerald-900'
                      : 'border-slate-200 bg-slate-50 text-slate-700'
                  }`}
                >
                  <p className="mb-1 font-semibold">
                    Ringkasan Keputusan Seleksi AOCS
                  </p>
                  <p>{explanation}</p>
                </div>

                {/* Rincian Variabel & Langkah Matematis */}
                <div className="mt-5 space-y-3">
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Rincian Perhitungan (Algorithm 2 — Chen et al., 2022)
                  </h4>

                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="rounded-lg border border-slate-200 bg-slate-50/60 p-3">
                      <span className="text-[11px] font-medium text-slate-500">
                        1. Bobot Klien (w_i = n_i / Σn_j)
                      </span>
                      <p className="mt-1 font-mono text-sm font-semibold text-slate-900">
                        w_i = {formatNumber(w_i, 4)}
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        Jumlah sampel lokal (n_i): {c.num_sample ?? c.data_count ?? '—'}
                      </p>
                    </div>

                    <div className="rounded-lg border border-slate-200 bg-slate-50/60 p-3">
                      <span className="text-[11px] font-medium text-slate-500">
                        2. Norm Update Lokal (||Δy_i^k||_2)
                      </span>
                      <p className="mt-1 font-mono text-sm font-semibold text-slate-900">
                        ||Δy_i|| = {formatNumber(rawNorm, 4)}
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        Besar perubahan bobot classifier setelah training lokal
                      </p>
                    </div>

                    <div className="rounded-lg border border-slate-200 bg-slate-50/60 p-3">
                      <span className="text-[11px] font-medium text-slate-500">
                        3. Weighted Update Norm (u_i^k = w_i · ||Δy_i^k||_2)
                      </span>
                      <p className="mt-1 font-mono text-sm font-semibold text-slate-900">
                        u_i = {formatNumber(u_i, 4)}
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        Total norm ronde (u^k = Σu_i): {formatNumber(uTotal, 4)}
                      </p>
                    </div>

                    <div className="rounded-lg border border-slate-200 bg-slate-50/60 p-3">
                      <span className="text-[11px] font-medium text-slate-500">
                        4. Probabilitas Awal vs Terkalibrasi (p_i^k)
                      </span>
                      <p className="mt-1 font-mono text-sm font-semibold text-emerald-700">
                        p_i = {formatNumber(p_i, 4)}{' '}
                        {typeof p_i === 'number' ? `(${(p_i * 100).toFixed(2)}%)` : ''}
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        Inisialisasi min(m·u_i / u^k, 1): {formatNumber(initProb, 4)}
                      </p>
                    </div>
                  </div>

                  {/* Independent Bernoulli Sampling Proof */}
                  <div className="rounded-lg border border-slate-200 bg-white p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-medium text-slate-700">
                        5. Undian Independent Bernoulli Sampling (r &lt; p_i^k)
                      </span>
                      <span className="font-mono text-xs font-semibold text-slate-900">
                        {typeof c.sampling_random_draw === 'number' && typeof p_i === 'number'
                          ? `r = ${formatNumber(c.sampling_random_draw, 4)} ${c.sampling_random_draw < p_i ? '<' : '≥'} p = ${formatNumber(p_i, 4)} → ${c.selected ? 'Terpilih' : 'Tidak Terpilih'}`
                          : 'Belum ada data undian'}
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500">
                      Sistem membangkitkan bilangan acak r ∈ [0, 1) saat Trigger Selection{c.sampling_seed !== undefined && c.sampling_seed !== null ? ` (seed: ${c.sampling_seed})` : ''}. Klien terpilih jika r &lt; p_i^k.
                    </p>
                  </div>

                  {/* Unbiased Aggregation Scaling Factor */}
                  <div className="rounded-lg border border-slate-200 bg-white p-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-slate-700">
                        6. Faktor Scaling Agregasi FedAvg (w_i / p_i^k)
                      </span>
                      <span className="font-mono text-sm font-semibold text-blue-700">
                        {c.selected && aggScale !== undefined
                          ? formatNumber(aggScale, 4)
                          : 'Tidak digunakan (tidak terpilih)'}
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500">
                      Pada agregasi global x^(k+1) = x^k − η_g · Σ (w_i / p_i^k) Δy_i^k, pembagian oleh p_i^k memastikan ekspektasi pembaruan tetap sama dengan seluruh klien (unbiased).
                    </p>
                  </div>

                  {/* Calibration History Table (if available) */}
                  {calHistory.length > 0 && (
                    <div className="rounded-lg border border-slate-200 p-3">
                      <p className="mb-2 text-xs font-semibold text-slate-700">
                        Riwayat Iterasi Kalibrasi Ronde (j_max = {roundData?.j_max ?? config.j_max ?? 4})
                      </p>
                      <div className="overflow-x-auto">
                        <table className="w-full text-left font-mono text-xs">
                          <thead className="border-b border-slate-100 text-slate-500">
                            <tr>
                              <th className="py-1 pr-3 font-sans font-medium">Iterasi</th>
                              <th className="py-1 pr-3 font-medium">I^k (p &lt; 1)</th>
                              <th className="py-1 pr-3 font-medium">P^k (Σp &lt; 1)</th>
                              <th className="py-1 font-medium">Faktor Skala C^k</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100">
                            {calHistory.map((step, sIdx) => (
                              <tr key={sIdx}>
                                <td className="py-1 pr-3">{step.iteration ?? sIdx + 1}</td>
                                <td className="py-1 pr-3">{step.I_k ?? '—'}</td>
                                <td className="py-1 pr-3">{formatNumber(step.P_k, 4)}</td>
                                <td className="py-1">{formatNumber(step.C_k, 4)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}
                </div>

                {/* Footer */}
                <div className="mt-5 flex justify-end border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => setSelectedClientDetail(null)}
                    className="rounded-lg bg-slate-900 px-4 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
                  >
                    Tutup
                  </button>
                </div>
              </div>
            </div>
          );
        })()}
          </>
        )}
      </main>
    </div>
  );
}
