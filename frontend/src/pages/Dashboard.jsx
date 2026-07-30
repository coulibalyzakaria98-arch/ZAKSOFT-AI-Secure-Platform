import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import KPICard from '../components/Dashboard/KPICard';
import { scanAPI, trainingAPI, teamAPI } from '../services/api';

function relativeTime(iso) {
  const diffMs = Date.now() - new Date(iso).getTime();
  const mins = Math.floor(diffMs / 60000);
  if (mins < 60) return `Il y a ${Math.max(mins, 1)} min`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `Il y a ${hours}h`;
  const days = Math.floor(hours / 24);
  return `Il y a ${days} jour${days > 1 ? 's' : ''}`;
}

export default function Dashboard() {
  const nav = useNavigate();
  const [scans, setScans] = useState([]);
  const [training, setTraining] = useState(null);
  const [loading, setLoading] = useState(true);
  const [members, setMembers] = useState([]);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviting, setInviting] = useState(false);
  const [inviteResult, setInviteResult] = useState(null);
  const [inviteError, setInviteError] = useState('');

  useEffect(() => {
    Promise.all([scanAPI.history(), trainingAPI.stats()])
      .then(([s, t]) => { setScans(s.data); setTraining(t.data); })
      .catch(() => {})
      .finally(() => setLoading(false));

    teamAPI.members().then(r => setMembers(r.data)).catch(() => {});
  }, []);

  const sendInvite = async (e) => {
    e.preventDefault();
    setInviting(true);
    setInviteError('');
    setInviteResult(null);
    try {
      const { data } = await teamAPI.invite(inviteEmail);
      setInviteResult(data);
      setInviteEmail('');
    } catch (err) {
      setInviteError(err.response?.data?.detail || "Impossible d'envoyer l'invitation");
    } finally {
      setInviting(false);
    }
  };

  const copyInviteLink = () => {
    if (inviteResult) navigator.clipboard?.writeText(inviteResult.invite_link);
  };

  const hasScans = scans.length > 0;
  const avgScore = hasScans ? Math.round(scans.reduce((sum, s) => sum + s.score, 0) / scans.length) : null;
  const totalCritical = scans.reduce((sum, s) => sum + s.critical_count, 0);
  const totalWarning = scans.reduce((sum, s) => sum + s.warning_count, 0);
  const totalInfo = scans.reduce((sum, s) => sum + s.info_count, 0);
  const totalIssues = totalCritical + totalWarning + totalInfo;

  const now = new Date();
  const scansThisMonth = scans.filter(s => {
    const d = new Date(s.created_at);
    return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
  }).length;

  const scoreColor = s => s >= 80 ? 'text-green-400' : s >= 60 ? 'text-amber' : 'text-red';

  // Chronological (oldest → newest) for the chart, last 10 scans
  const chartData = [...scans].slice(0, 10).reverse().map(s => ({
    date: new Date(s.created_at).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short' }),
    score: s.score,
  }));

  const recentScans = scans.slice(0, 5);

  const alerts = scans
    .filter(s => s.top_issue)
    .slice(0, 3)
    .map(s => ({
      icon: s.critical_count > 0 ? '🚨' : '⚠️',
      level: s.critical_count > 0 ? 'critical' : 'warning',
      title: s.top_issue,
      sub: s.url,
    }));

  if (training && training.quizzes_completed < training.quizzes_available) {
    alerts.push({
      icon: 'ℹ️',
      level: 'info',
      title: 'Formation incomplète',
      sub: `${training.quizzes_available - training.quizzes_completed} module(s) restant(s)`,
    });
  }

  return (
    <div className="p-6 space-y-6 max-w-7xl animate-fade-in">
      <div className="flex items-start justify-between flex-wrap gap-4">
        <div>
          <h1 className="font-display font-bold text-2xl text-white">Vue d'ensemble</h1>
          <p className="text-sm text-slate-400 mt-1">État de sécurité de votre organisation</p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-500">
            {loading ? '…' : hasScans ? `Dernier scan : ${relativeTime(scans[0].created_at)}` : 'Aucun scan pour le moment'}
          </span>
          <button onClick={() => nav('/scanner')} className="btn-primary px-4 py-2 text-sm">
            Nouveau scan →
          </button>
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard icon="🛡️" value={avgScore ?? '—'} unit={avgScore !== null ? '/100' : ''} label="Score sécurité moyen" />
        <KPICard icon="🚨" value={totalCritical} unit="" label="Risques critiques" />
        <KPICard icon="🔍" value={scansThisMonth} unit="" label="Scans ce mois" />
        <KPICard icon="🎓" value={training ? `${training.quizzes_completed}/${training.quizzes_available}` : '—'} unit="" label="Modules formation" />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="card p-5 lg:col-span-2">
          <h3 className="font-display font-semibold text-sm text-white mb-5">Évolution du score</h3>
          {chartData.length > 1 ? (
            <ResponsiveContainer width="100%" height={140}>
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="scoreGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#00f5d4" stopOpacity={0.25} />
                    <stop offset="100%" stopColor="#00f5d4" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis hide domain={[0, 100]} />
                <Tooltip contentStyle={{ background: '#0f1729', border: '1px solid rgba(255,255,255,.1)', borderRadius: 8, fontSize: 12 }} />
                <Area type="monotone" dataKey="score" stroke="#00f5d4" strokeWidth={2.5} fill="url(#scoreGradient)" />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[140px] flex items-center justify-center text-sm text-slate-500 text-center px-4">
              {loading ? 'Chargement…' : 'Pas encore assez de scans pour afficher une évolution'}
            </div>
          )}
        </div>

        {/* Donut */}
        <div className="card p-5">
          <h3 className="font-display font-semibold text-sm text-white mb-5">Répartition des risques</h3>
          {totalIssues > 0 ? (
            <div className="flex flex-col items-center">
              <svg viewBox="0 0 160 160" className="w-32 h-32">
                <circle cx="80" cy="80" r="60" fill="none" stroke="#1a2744" strokeWidth="24"/>
                {(() => {
                  const circumference = 2 * Math.PI * 60;
                  const critLen = (totalCritical / totalIssues) * circumference;
                  const warnLen = (totalWarning / totalIssues) * circumference;
                  const infoLen = (totalInfo / totalIssues) * circumference;
                  return (
                    <>
                      <circle cx="80" cy="80" r="60" fill="none" stroke="#ef4444" strokeWidth="24"
                        strokeDasharray={`${critLen} ${circumference - critLen}`} strokeDashoffset="0"
                        transform="rotate(-90 80 80)" />
                      <circle cx="80" cy="80" r="60" fill="none" stroke="#f59e0b" strokeWidth="24"
                        strokeDasharray={`${warnLen} ${circumference - warnLen}`} strokeDashoffset={-critLen}
                        transform="rotate(-90 80 80)" />
                      <circle cx="80" cy="80" r="60" fill="none" stroke="#7c3aed" strokeWidth="24"
                        strokeDasharray={`${infoLen} ${circumference - infoLen}`} strokeDashoffset={-(critLen + warnLen)}
                        transform="rotate(-90 80 80)" />
                    </>
                  );
                })()}
                <text x="80" y="76" textAnchor="middle" fill="#f0f6ff" fontSize="18" fontWeight="800" fontFamily="Space Grotesk">{totalIssues}</text>
                <text x="80" y="90" textAnchor="middle" fill="#94a3b8" fontSize="9">Problèmes</text>
              </svg>
              <div className="mt-3 space-y-1.5 w-full">
                {[
                  ['#ef4444', `Critiques (${Math.round(totalCritical / totalIssues * 100)}%)`],
                  ['#f59e0b', `Avertissements (${Math.round(totalWarning / totalIssues * 100)}%)`],
                  ['#7c3aed', `Informatifs (${Math.round(totalInfo / totalIssues * 100)}%)`],
                ].map(([c, l]) => (
                  <div key={l} className="flex items-center gap-2 text-xs text-slate-400">
                    <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ background: c }} />
                    {l}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="h-32 flex items-center justify-center text-sm text-slate-500 text-center px-4">
              {loading ? 'Chargement…' : 'Aucune donnée pour le moment'}
            </div>
          )}
        </div>
      </div>

      {/* Recent scans + Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-display font-semibold text-sm text-white">Scans récents</h3>
            <button onClick={() => nav('/reports')} className="text-xs text-slate-400 hover:text-cyan transition-colors">
              Voir tout →
            </button>
          </div>
          {recentScans.length > 0 ? (
            <div className="space-y-2">
              {recentScans.map(s => (
                <div key={s.id} className="flex items-center gap-3 py-2 border-b border-white/5 last:border-0">
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium text-white truncate">{s.url}</div>
                    <div className="text-xs text-slate-500">{relativeTime(s.created_at)}</div>
                  </div>
                  <span className={`text-sm font-bold font-display ${scoreColor(s.score)}`}>{s.score}/100</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">
              {loading ? 'Chargement…' : "Aucun scan pour l'instant — lancez-en un depuis le Scanner."}
            </p>
          )}
        </div>

        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-display font-semibold text-sm text-white">Alertes actives</h3>
            <span className="text-xs bg-red/10 text-red px-2 py-0.5 rounded-full">{alerts.length} actives</span>
          </div>
          {alerts.length > 0 ? (
            <div className="space-y-2">
              {alerts.map((a, i) => (
                <div key={i} className={`flex items-start gap-3 p-3 rounded-lg ${
                  a.level === 'critical' ? 'bg-red/5 border border-red/15' :
                  a.level === 'warning' ? 'bg-amber/5 border border-amber/15' :
                  'bg-blue-500/5 border border-blue-500/15'
                }`}>
                  <span className="text-base shrink-0 mt-0.5">{a.icon}</span>
                  <div className="flex-1 min-w-0">
                    <div className="text-xs font-semibold text-white">{a.title}</div>
                    <div className="text-[11px] text-slate-400 mt-0.5">{a.sub}</div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">
              {loading ? 'Chargement…' : 'Aucune alerte active.'}
            </p>
          )}
        </div>
      </div>

      {/* Team */}
      <div className="card p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-display font-semibold text-sm text-white">Mon équipe</h3>
          <span className="text-xs text-slate-500">{members.length} membre{members.length !== 1 ? 's' : ''}</span>
        </div>

        {members.length > 0 && (
          <div className="space-y-2 mb-4">
            {members.map(m => (
              <div key={m.membership_id} className="flex items-center justify-between py-2 border-b border-white/5 last:border-0 text-sm">
                <div>
                  <span className="text-white font-medium">{m.full_name || m.email}</span>
                  <span className="text-xs text-slate-500 ml-2">{m.email}</span>
                </div>
                <span className="text-xs text-slate-400 bg-bg3 px-2 py-0.5 rounded-full">{m.role}</span>
              </div>
            ))}
          </div>
        )}

        <form onSubmit={sendInvite} className="flex flex-wrap gap-2">
          <input
            type="email"
            required
            placeholder="email@collegue.com"
            value={inviteEmail}
            onChange={e => setInviteEmail(e.target.value)}
            className="flex-1 min-w-[200px] bg-bg3 text-white text-sm rounded-lg px-3 py-2 border border-white/8 outline-none"
          />
          <button type="submit" disabled={inviting} className="btn-primary px-4 py-2 text-sm disabled:opacity-50">
            {inviting ? 'Envoi…' : 'Inviter →'}
          </button>
        </form>

        {inviteError && <p className="text-xs text-red mt-2">{inviteError}</p>}

        {inviteResult && (
          <div className="mt-3 p-3 rounded-lg bg-cyan/5 border border-cyan/20 text-xs">
            <p className="text-slate-300 mb-1.5">
              Invitation créée pour {inviteResult.email}. Partagez ce lien (pas d'envoi automatique tant qu'aucun service email n'est configuré) :
            </p>
            <div className="flex items-center gap-2">
              <code className="flex-1 text-cyan break-all">{inviteResult.invite_link}</code>
              <button onClick={copyInviteLink} className="text-slate-400 hover:text-white shrink-0">Copier</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
