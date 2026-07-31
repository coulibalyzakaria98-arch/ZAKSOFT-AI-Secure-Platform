import { useState, useEffect } from 'react';
import { scanAPI, websitesAPI } from '../services/api';

const DAYS_OF_WEEK = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];

function ScheduleRow({ site, onSave }) {
  const [frequency, setFrequency] = useState(site.frequency);
  const [dayOfWeek, setDayOfWeek] = useState(site.day_of_week ?? 0);
  const [dayOfMonth, setDayOfMonth] = useState(site.day_of_month ?? 1);
  const [alertThreshold, setAlertThreshold] = useState(site.alert_threshold);
  const [alertEmail, setAlertEmail] = useState(site.alert_email ?? '');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const save = async () => {
    setSaving(true);
    setSaved(false);
    try {
      await onSave(site.website_id, {
        frequency,
        day_of_week: frequency === 'weekly' ? Number(dayOfWeek) : null,
        day_of_month: frequency === 'monthly' ? Number(dayOfMonth) : null,
        alert_threshold: Number(alertThreshold),
        alert_email: alertEmail.trim() || null,
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="p-4 border-b border-white/5 last:border-0 space-y-3">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="text-sm font-medium text-white truncate">{site.url}</span>
        {site.last_run_at && (
          <span className="text-[11px] text-slate-500">
            Dernier scan planifié : {new Date(site.last_run_at).toLocaleDateString('fr-FR')}
          </span>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <select
          value={frequency}
          onChange={e => setFrequency(e.target.value)}
          className="bg-bg3 text-slate-300 rounded-lg px-2.5 py-1.5 border border-white/8 outline-none"
        >
          <option value="none">Jamais</option>
          <option value="weekly">Hebdomadaire</option>
          <option value="monthly">Mensuel</option>
        </select>

        {frequency === 'weekly' && (
          <select
            value={dayOfWeek}
            onChange={e => setDayOfWeek(e.target.value)}
            className="bg-bg3 text-slate-300 rounded-lg px-2.5 py-1.5 border border-white/8 outline-none"
          >
            {DAYS_OF_WEEK.map((d, i) => <option key={d} value={i}>{d}</option>)}
          </select>
        )}

        {frequency === 'monthly' && (
          <select
            value={dayOfMonth}
            onChange={e => setDayOfMonth(e.target.value)}
            className="bg-bg3 text-slate-300 rounded-lg px-2.5 py-1.5 border border-white/8 outline-none"
          >
            {Array.from({ length: 28 }, (_, i) => i + 1).map(d => (
              <option key={d} value={d}>Le {d}</option>
            ))}
          </select>
        )}

        <label className="flex items-center gap-1.5 text-slate-400">
          Alerte si score &lt;
          <input
            type="number"
            min="0"
            max="100"
            value={alertThreshold}
            onChange={e => setAlertThreshold(e.target.value)}
            className="w-14 bg-bg3 text-slate-300 rounded-lg px-2 py-1.5 border border-white/8 outline-none"
          />
        </label>

        <input
          type="email"
          placeholder="email d'alerte (optionnel)"
          value={alertEmail}
          onChange={e => setAlertEmail(e.target.value)}
          className="flex-1 min-w-[180px] bg-bg3 text-slate-300 rounded-lg px-2.5 py-1.5 border border-white/8 outline-none"
        />

        <button
          onClick={save}
          disabled={saving}
          className="btn-primary px-3 py-1.5 text-xs disabled:opacity-50"
        >
          {saving ? 'Enregistrement…' : saved ? 'Enregistré ✓' : 'Enregistrer'}
        </button>
      </div>
    </div>
  );
}

const MOCK = [
  { id: '1', url: 'boutique-eclat.ci',       score: 88, ssl_valid: true,  status: 'completed', created_at: '2026-07-09T10:00:00' },
  { id: '2', url: 'api.boutique-eclat.ci',   score: 65, ssl_valid: true,  status: 'completed', created_at: '2026-07-08T14:30:00' },
  { id: '3', url: 'admin.boutique-eclat.ci', score: 34, ssl_valid: false, status: 'completed', created_at: '2026-07-06T09:15:00' },
];

export default function Reports() {
  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isMock, setIsMock] = useState(false);
  const [websites, setWebsites] = useState([]);

  useEffect(() => {
    scanAPI.history()
      .then(r => {
        const hasReal = r.data.length > 0;
        setScans(hasReal ? r.data : MOCK);
        setIsMock(!hasReal);
      })
      .catch(() => { setScans(MOCK); setIsMock(true); })
      .finally(() => setLoading(false));

    websitesAPI.list().then(r => setWebsites(r.data)).catch(() => {});
  }, []);

  const saveSchedule = async (websiteId, payload) => {
    const { data } = await websitesAPI.updateSchedule(websiteId, payload);
    setWebsites(prev => prev.map(w => (w.website_id === websiteId ? data : w)));
  };

  const downloadPdf = async (scanId) => {
    try {
      const { data } = await scanAPI.pdf(scanId);
      const url = window.URL.createObjectURL(data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `rapport-securite-${scanId}.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch {
      // no-op — endpoint is authenticated and scoped, a failed download just does nothing
    }
  };

  const downloadAllPdf = async () => {
    try {
      const { data } = await scanAPI.exportAll();
      const url = window.URL.createObjectURL(data);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'recapitulatif-scans.pdf';
      a.click();
      window.URL.revokeObjectURL(url);
    } catch {
      // no-op — endpoint is authenticated and scoped, a failed download just does nothing
    }
  };

  const scoreClass = s =>
    s >= 80 ? 'text-green-400 bg-green/8'
    : s >= 60 ? 'text-amber bg-amber/8'
    : 'text-red bg-red/8';

  const fmt = iso => new Date(iso).toLocaleDateString('fr-FR', { day:'2-digit', month:'short', year:'numeric' });

  return (
    <div className="p-6 max-w-5xl animate-fade-in">
      <div className="flex items-center justify-between mb-6 flex-wrap gap-4">
        <div>
          <h1 className="font-display font-bold text-2xl text-white">Rapports</h1>
          <p className="text-sm text-slate-400 mt-1">Historique complet de vos analyses</p>
        </div>
        <button
          className="btn-primary px-4 py-2 text-sm disabled:opacity-40 disabled:cursor-not-allowed"
          onClick={downloadAllPdf}
          disabled={isMock || scans.length === 0}
        >
          Exporter PDF
        </button>
      </div>

      {!isMock && websites.length > 0 && (
        <div className="card overflow-hidden mb-6">
          <div className="px-4 py-3 border-b border-white/8">
            <h2 className="font-display font-semibold text-sm text-white">Scans planifiés</h2>
            <p className="text-xs text-slate-400 mt-0.5">Programmez des scans automatiques et des alertes par email en cas de baisse du score.</p>
          </div>
          {websites.map(site => (
            <ScheduleRow key={site.website_id} site={site} onSave={saveSchedule} />
          ))}
        </div>
      )}

      <div className="card overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-slate-400 text-sm">Chargement…</div>
        ) : (
          <table className="w-full">
            <thead>
              <tr className="border-b border-white/8 text-left">
                {['Site', 'Date', 'Score', 'SSL', 'Statut', 'Actions'].map(h => (
                  <th key={h} className="px-4 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {scans.map(s => (
                <tr key={s.id} className="hover:bg-white/2 transition-colors">
                  <td className="px-4 py-3 text-sm font-medium text-white">{s.url}</td>
                  <td className="px-4 py-3 text-xs text-slate-400">{fmt(s.created_at)}</td>
                  <td className="px-4 py-3">
                    <span className={`text-xs font-bold px-2.5 py-1 rounded-full ${scoreClass(s.score)}`}>
                      {s.score}/100
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs">
                    {s.ssl_valid
                      ? <span className="text-green-400">Valide</span>
                      : <span className="text-red">Invalide</span>}
                  </td>
                  <td className="px-4 py-3">
                    <span className="text-xs text-green-400 bg-green/8 px-2.5 py-1 rounded-full">
                      Complété
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    {isMock ? (
                      <span className="text-xs text-slate-500">—</span>
                    ) : (
                      <button
                        onClick={() => downloadPdf(s.id)}
                        className="text-xs text-slate-400 hover:text-cyan transition-colors"
                      >
                        PDF ↓
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
