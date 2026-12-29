import { useEffect, useState } from 'react';
import { Check, ChevronDown, ChevronRight, History, Pencil, RefreshCw, Search, X } from 'lucide-react';
import {
  AOCSRoundDetails,
  AOCSRoundResponse,
  fetchAocsRoundDetails,
  fetchAocsRounds,
  updateAocsRoundName,
} from '../services/api';

export default function AOCSHistory() {
  const [rounds, setRounds] = useState<AOCSRoundResponse[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingName, setEditingName] = useState('');
  const [savingId, setSavingId] = useState<string | null>(null);
  const [detailsByRound, setDetailsByRound] = useState<Record<string, AOCSRoundDetails>>({});
  const [loadingDetailsId, setLoadingDetailsId] = useState<string | null>(null);
  const [selectedEvalIdxByRound, setSelectedEvalIdxByRound] = useState<Record<string, number>>({});

  const handleToggleExpand = async (roundId: string) => {
    if (expandedId === roundId) {
      setExpandedId(null);
      return;
    }
    setExpandedId(roundId);
    if (!detailsByRound[roundId]) {
      setLoadingDetailsId(roundId);
      try {
        const details = await fetchAocsRoundDetails(roundId);
        setDetailsByRound((prev) => ({ ...prev, [roundId]: details }));
      } catch {
        // ignore if details fail to load
      } finally {
        setLoadingDetailsId(null);
      }
    }
  };

  const loadRounds = async (query = search) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAocsRounds(query, 100);
      setRounds(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load AOCS round history');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRounds('');
  }, []);

  const handleStartEdit = (round: AOCSRoundResponse) => {
    const rid = String(round._id || round.round_id || '');
    setEditingId(rid);
    setEditingName(typeof round.round_name === 'string' ? round.round_name : '');
  };

  const handleSaveName = async (roundId: string) => {
    const trimmed = editingName.trim();
    if (!trimmed) return;
    setSavingId(roundId);
    setError(null);
    try {
      const updated = await updateAocsRoundName(roundId, trimmed);
      const nextName = typeof updated.round_name === 'string' ? updated.round_name : trimmed;
      setRounds((prev) =>
        prev.map((r) => (String(r._id || r.round_id || '') === roundId ? { ...r, round_name: nextName } : r))
      );
      setEditingId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to rename round');
    } finally {
      setSavingId(null);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div>
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <History className="h-4 w-4 text-emerald-600" />
            AOCS Round Training History
          </h2>
          <p className="text-xs text-slate-500">
            Cari riwayat pelatihan berdasarkan nama ronde (mis. &quot;Topologi 5 client dengan data IID&quot;) atau rename ronde.
          </p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadRounds(search);
          }}
          className="flex flex-wrap items-center gap-2"
        >
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Cari nama ronde AOCS..."
              className="w-64 rounded-lg border border-slate-200 py-1.5 pl-8 pr-3 text-xs text-slate-700 focus:border-slate-400 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
          >
            Search
          </button>
          <button
            type="button"
            onClick={() => loadRounds(search)}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </form>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        {rounds.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            {loading ? 'Loading AOCS rounds...' : 'Belum ada riwayat ronde AOCS yang cocok.'}
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {rounds.map((round) => {
              const roundId = String(round._id || round.round_id || '');
              const isExpanded = expandedId === roundId;
              const isEditing = editingId === roundId;
              const participants = Array.isArray(round.participants) ? round.participants : [];
              const rawName = typeof round.round_name === 'string' ? round.round_name.trim() : '';
              const displayName = rawName || `Round #${roundId.slice(-6)}`;
              const selectedCount = Array.isArray(round.selected_user_ids) ? round.selected_user_ids.length : 0;

              return (
                <div key={roundId} className="p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleToggleExpand(roundId)}
                        className="text-slate-400 hover:text-slate-700"
                      >
                        {isExpanded ? (
                          <ChevronDown className="h-4 w-4" />
                        ) : (
                          <ChevronRight className="h-4 w-4" />
                        )}
                      </button>

                      {isEditing ? (
                        <div className="flex items-center gap-1.5">
                          <input
                            type="text"
                            value={editingName}
                            onChange={(e) => setEditingName(e.target.value)}
                            placeholder="Nama ronde AOCS..."
                            className="w-72 rounded-md border border-slate-300 px-2.5 py-1 text-xs text-slate-800 focus:border-emerald-500 focus:outline-none"
                          />
                          <button
                            type="button"
                            onClick={() => handleSaveName(roundId)}
                            disabled={savingId === roundId || !editingName.trim()}
                            className="inline-flex items-center gap-1 rounded-md bg-emerald-600 px-2 py-1 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                          >
                            <Check className="h-3.5 w-3.5" />
                            Save
                          </button>
                          <button
                            type="button"
                            onClick={() => setEditingId(null)}
                            className="inline-flex items-center rounded-md border border-slate-200 px-2 py-1 text-xs text-slate-600 hover:bg-slate-50"
                          >
                            <X className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      ) : (
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-semibold text-slate-900">{displayName}</span>
                          <button
                            type="button"
                            onClick={() => handleStartEdit(round)}
                            title="Rename round"
                            className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-medium text-slate-700">
                        {String(round.status || 'unknown')}
                      </span>
                      <span>Participants: {participants.length}</span>
                      <span>Selected: {selectedCount}</span>
                    </div>
                  </div>

                  {isExpanded && (
                    <div className="mt-3 space-y-4 overflow-x-auto pl-6">
                      {participants.length === 0 ? (
                        <p className="text-xs text-slate-500">Tidak ada data peserta pada ronde ini.</p>
                      ) : (
                        <table className="w-full text-left text-xs">
                          <thead className="border-b border-slate-200 bg-slate-50 text-slate-500">
                            <tr>
                              <th className="px-3 py-2 font-medium">Client</th>
                              <th className="px-3 py-2 font-medium">Norm</th>
                              <th className="px-3 py-2 font-medium">Probability</th>
                              <th className="px-3 py-2 font-medium">Selected</th>
                              <th className="px-3 py-2 font-medium">Weight Uploaded</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100 font-mono">
                            {participants.map((p, idx) => {
                              const rec = p as Record<string, unknown>;
                              const normVal =
                                typeof rec.update_norm === 'number'
                                  ? rec.update_norm
                                  : typeof rec.norm === 'number'
                                    ? rec.norm
                                    : null;
                              const probVal =
                                typeof rec.sampling_prob === 'number'
                                  ? rec.sampling_prob
                                  : typeof rec.probability === 'number'
                                    ? rec.probability
                                    : typeof rec.p_i === 'number'
                                      ? rec.p_i
                                      : null;
                              return (
                              <tr key={String(rec.user_id || idx)}>
                                <td className="px-3 py-2 font-sans text-slate-800">
                                  {String(rec.username || rec.user_id || '-')}
                                </td>
                                <td className="px-3 py-2">
                                  {normVal !== null ? normVal.toFixed(4) : '-'}
                                </td>
                                <td className="px-3 py-2">
                                  {probVal !== null ? probVal.toFixed(4) : '-'}
                                </td>
                                <td className="px-3 py-2 font-sans">
                                  {rec.selected ? 'Yes' : 'No'}
                                </td>
                                <td className="px-3 py-2 font-sans">
                                  {rec.weight_uploaded ? 'Uploaded' : 'Pending'}
                                </td>
                              </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      )}

                      {loadingDetailsId === roundId ? (
                        <p className="text-xs text-slate-500">Memuat relasi training sessions, global weights, dan evaluations...</p>
                      ) : detailsByRound[roundId] ? (
                        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                            <div className="font-semibold text-slate-800">
                              Training Sessions ({detailsByRound[roundId].training_sessions.length})
                            </div>
                            <p className="mt-1 text-slate-500">
                              {detailsByRound[roundId].training_sessions.length > 0
                                ? `Tercatat ${detailsByRound[roundId].training_sessions.length} sesi pelatihan terkait ronde ini.`
                                : 'Belum ada training session tertaut.'}
                            </p>
                          </div>
                          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                            <div className="font-semibold text-slate-800">
                              Global Weights ({detailsByRound[roundId].global_weights.length})
                            </div>
                            <p className="mt-1 text-slate-500">
                              {detailsByRound[roundId].global_weights.length > 0
                                ? `Tercatat ${detailsByRound[roundId].global_weights.length} global weight terkait ronde ini.`
                                : 'Belum ada global weight tertaut.'}
                            </p>
                          </div>
                          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                            <div className="font-semibold text-slate-800">
                              Model Evaluations ({detailsByRound[roundId].model_evaluations.length})
                            </div>
                            <p className="mt-1 text-slate-500">
                              {detailsByRound[roundId].model_evaluations.length > 0
                                ? `Tercatat ${detailsByRound[roundId].model_evaluations.length} evaluasi terkait ronde ini.`
                                : 'Belum ada evaluasi tertaut.'}
                            </p>
                          </div>
                        </div>
                      ) : null}

                      {detailsByRound[roundId]?.model_evaluations?.length > 0 && (() => {
                        const evalList = detailsByRound[roundId].model_evaluations;
                        const selectedIdx = Math.min(
                          selectedEvalIdxByRound[roundId] ?? 0,
                          evalList.length - 1
                        );
                        const ev = evalList[selectedIdx] as Record<string, unknown>;
                        const accArr = Array.isArray(ev.accuracy) ? (ev.accuracy as number[]) : [];
                        const precArr = Array.isArray(ev.precision) ? (ev.precision as number[]) : [];
                        const recArr = Array.isArray(ev.recall) ? (ev.recall as number[]) : [];
                        const f1Arr = Array.isArray(ev.f1_score) ? (ev.f1_score as number[]) : [];
                        const cm = Array.isArray(ev.confusion_matrix) ? (ev.confusion_matrix as number[][]) : [];
                        const maxCm = Math.max(1, ...cm.flat().map((v) => Math.abs(v)));
                        const avg = (arr: number[]) =>
                          arr.length > 0 ? arr.reduce((a, b) => a + b, 0) / arr.length : 0;
                        const totalCorrect = cm.reduce((sum, row, i) => sum + (row[i] ?? 0), 0);
                        const totalSamples = cm.reduce(
                          (sum, row) => sum + row.reduce((s, v) => s + v, 0),
                          0
                        );
                        const overallAcc = totalSamples > 0 ? totalCorrect / totalSamples : avg(accArr);
                        const lossVal = typeof ev.loss === 'number' ? ev.loss : null;

                        return (
                          <div className="space-y-4 rounded-lg border border-slate-200 bg-white p-4">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="text-xs font-semibold text-slate-800">
                                Evaluation Results (v{String(ev.model_version || '-')})
                              </div>
                              {evalList.length > 1 && (
                                <select
                                  value={selectedIdx}
                                  onChange={(e) =>
                                    setSelectedEvalIdxByRound((prev) => ({
                                      ...prev,
                                      [roundId]: Number(e.target.value),
                                    }))
                                  }
                                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs text-slate-700 focus:border-slate-400 focus:outline-none"
                                >
                                  {evalList.map((item, idx) => {
                                    const itemRec = item as Record<string, unknown>;
                                    return (
                                      <option key={String(itemRec._id || idx)} value={idx}>
                                        Eval #{idx + 1} (v{String(itemRec.model_version || '-')})
                                      </option>
                                    );
                                  })}
                                </select>
                              )}
                            </div>

                            <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
                              <div className="rounded bg-slate-50 p-2 text-xs">
                                <div className="text-slate-500">Overall Accuracy</div>
                                <div className="font-mono font-semibold text-slate-900">
                                  {(overallAcc * 100).toFixed(2)}%
                                </div>
                              </div>
                              <div className="rounded bg-slate-50 p-2 text-xs">
                                <div className="text-slate-500">Loss</div>
                                <div className="font-mono font-semibold text-slate-900">
                                  {lossVal !== null ? lossVal.toFixed(4) : '-'}
                                </div>
                              </div>
                              <div className="rounded bg-slate-50 p-2 text-xs">
                                <div className="text-slate-500">Macro Precision</div>
                                <div className="font-mono font-semibold text-slate-900">
                                  {(avg(precArr) * 100).toFixed(2)}%
                                </div>
                              </div>
                              <div className="rounded bg-slate-50 p-2 text-xs">
                                <div className="text-slate-500">Macro Recall</div>
                                <div className="font-mono font-semibold text-slate-900">
                                  {(avg(recArr) * 100).toFixed(2)}%
                                </div>
                              </div>
                              <div className="rounded bg-slate-50 p-2 text-xs">
                                <div className="text-slate-500">Macro F1-Score</div>
                                <div className="font-mono font-semibold text-slate-900">
                                  {(avg(f1Arr) * 100).toFixed(2)}%
                                </div>
                              </div>
                            </div>

                            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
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
                                    {accArr.map((accVal, idx) => (
                                      <tr key={idx} className="hover:bg-slate-50/60">
                                        <td className="px-3 py-2 font-sans font-medium text-slate-700">
                                          Class {idx}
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
                                          {((precArr[idx] ?? 0) * 100).toFixed(1)}%
                                        </td>
                                        <td className="px-3 py-2">
                                          {((recArr[idx] ?? 0) * 100).toFixed(1)}%
                                        </td>
                                        <td className="px-3 py-2">
                                          {((f1Arr[idx] ?? 0) * 100).toFixed(1)}%
                                        </td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>

                              {cm.length > 0 && (
                                <div className="overflow-x-auto rounded-lg border border-slate-200 p-3">
                                  <h3 className="mb-2 text-xs font-semibold text-slate-700">
                                    Confusion Matrix (Actual vs Predicted)
                                  </h3>
                                  <table className="w-full border-collapse text-center font-mono text-xs">
                                    <thead>
                                      <tr>
                                        <th className="p-1 text-slate-400">A \ P</th>
                                        {cm[0]?.map((_, cIdx) => (
                                          <th key={cIdx} className="p-1 font-sans text-slate-500">
                                            C{cIdx}
                                          </th>
                                        ))}
                                      </tr>
                                    </thead>
                                    <tbody>
                                      {cm.map((row, rIdx) => (
                                        <tr key={rIdx}>
                                          <td className="p-1 font-sans font-medium text-slate-500">
                                            C{rIdx}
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
                              )}
                            </div>
                          </div>
                        );
                      })()}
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
