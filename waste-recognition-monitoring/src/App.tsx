import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  CheckCircle2,
  Cpu,
  Layers,
  LogIn,
  LogOut,
  Play,
  RefreshCw,
  Settings,
  Sliders,
  Users,
  Zap,
} from 'lucide-react';
import {
  api,
  type AOCSClientStat,
  type AOCSConfig,
  type AOCSRoundResponse,
  type GlobalModelInfo,
} from './services/api';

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

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [roundRes, modelRes, configRes, weightsRes] = await Promise.allSettled([
        api.getCurrentRound(),
        api.getModelInfo(),
        api.getAocsConfig(),
        api.getModelWeights(),
      ]);

      if (roundRes.status === 'fulfilled') setRoundData(roundRes.value);
      if (modelRes.status === 'fulfilled') setModelInfo(modelRes.value);
      if (configRes.status === 'fulfilled') setConfig(configRes.value);
      if (weightsRes.status === 'fulfilled') {
        const list = weightsRes.value.weights ?? weightsRes.value.data ?? [];
        setWeightsCount(Array.isArray(list) ? list.length : 0);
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
      await api.triggerAggregation();
      setNotice('Global model aggregation & weight update triggered.');
      await fetchAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to trigger aggregation');
    } finally {
      setActionLoading(null);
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

          <div className="flex items-center gap-2">
            <button
              onClick={fetchAll}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>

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

        {/* Alerts */}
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
                  Per-client update norm u_i^k, calibrated probability p_i^k, and selection state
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
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {clients.length === 0 ? (
                    <tr>
                      <td
                        colSpan={5}
                        className="px-5 py-8 text-center text-xs text-slate-500"
                      >
                        No client statistics available for the current round yet.
                      </td>
                    </tr>
                  ) : (
                    clients.map((c, idx) => {
                      const id = c.username || c.client_id || c.user_id || `client-${idx + 1}`;
                      const normVal = c.weighted_norm ?? c.norm;
                      const probVal = c.p_i ?? c.probability;
                      return (
                        <tr key={id} className="hover:bg-slate-50/60">
                          <td className="px-5 py-3 font-medium text-slate-900">
                            {id}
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
                            {c.uploaded ? 'Yes' : 'Pending'}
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
      </main>
    </div>
  );
}
