import { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, ChevronDown, ChevronRight, RefreshCw, Search, Smartphone } from 'lucide-react';
import { fetchMobileLogs, MobileLogItem } from '../services/api';

function formatTimestamp(ms?: number): string {
  if (!ms) return '-';
  return new Date(ms).toLocaleString();
}

export default function MobileLogs() {
  const [logs, setLogs] = useState<MobileLogItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [typeFilter, setTypeFilter] = useState<'ALL' | 'CRASH' | 'ERROR'>('ALL');
  const [search, setSearch] = useState('');
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const loadLogs = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchMobileLogs(100);
      setLogs(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load mobile logs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
  }, []);

  const filteredLogs = useMemo(() => {
    const q = search.trim().toLowerCase();
    return logs.filter((item) => {
      if (typeFilter !== 'ALL' && item.log_type !== typeFilter) return false;
      if (!q) return true;
      return (
        item.message?.toLowerCase().includes(q) ||
        item.screen?.toLowerCase().includes(q) ||
        item.user_id?.toLowerCase().includes(q) ||
        item.app_version?.toLowerCase().includes(q)
      );
    });
  }, [logs, typeFilter, search]);

  const crashCount = useMemo(() => logs.filter((l) => l.log_type === 'CRASH').length, [logs]);
  const errorCount = useMemo(() => logs.filter((l) => l.log_type === 'ERROR').length, [logs]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div>
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <AlertTriangle className="h-4 w-4 text-rose-600" />
            Mobile Crash & Error Logs
          </h2>
          <p className="text-xs text-slate-500">
            Total: {logs.length} | Crash: {crashCount} | Error: {errorCount}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Cari message, screen, user..."
              className="rounded-lg border border-slate-200 py-1.5 pl-8 pr-3 text-xs text-slate-700 focus:border-slate-400 focus:outline-none"
            />
          </div>

          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value as 'ALL' | 'CRASH' | 'ERROR')}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:border-slate-400 focus:outline-none"
          >
            <option value="ALL">All Types</option>
            <option value="CRASH">CRASH</option>
            <option value="ERROR">ERROR</option>
          </select>

          <button
            type="button"
            onClick={loadLogs}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        {filteredLogs.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            {loading ? 'Loading mobile logs...' : 'Belum ada mobile crash/error log.'}
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {filteredLogs.map((log) => {
              const isExpanded = expandedId === log._id;
              return (
                <div key={log._id} className="p-4 hover:bg-slate-50/60">
                  <button
                    type="button"
                    onClick={() => setExpandedId(isExpanded ? null : log._id)}
                    className="flex w-full items-start justify-between gap-3 text-left"
                  >
                    <div className="flex items-start gap-2.5">
                      {isExpanded ? (
                        <ChevronDown className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                      ) : (
                        <ChevronRight className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                      )}
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                              log.log_type === 'CRASH'
                                ? 'bg-rose-100 text-rose-700'
                                : 'bg-amber-100 text-amber-700'
                            }`}
                          >
                            {log.log_type}
                          </span>
                          <span className="text-sm font-medium text-slate-900">{log.message}</span>
                        </div>
                        <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-500">
                          <span>{formatTimestamp(log.created_at)}</span>
                          {log.screen && <span>Screen: {log.screen}</span>}
                          {log.app_version && <span>v{log.app_version}</span>}
                          {log.user_id && <span>User: {log.user_id}</span>}
                        </div>
                      </div>
                    </div>
                  </button>

                  {isExpanded && (
                    <div className="mt-3 space-y-2 pl-6">
                      {log.device_info && Object.keys(log.device_info).length > 0 && (
                        <div className="flex items-center gap-2 rounded-lg bg-slate-100 px-3 py-2 text-xs text-slate-700">
                          <Smartphone className="h-3.5 w-3.5 shrink-0 text-slate-500" />
                          <span className="font-mono">{JSON.stringify(log.device_info)}</span>
                        </div>
                      )}
                      {log.stack_trace && (
                        <pre className="max-h-72 overflow-auto rounded-lg bg-slate-900 p-3 text-xs text-slate-100">
                          {log.stack_trace}
                        </pre>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
