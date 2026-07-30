import { useState } from 'react';
import { devAssistantAPI } from '../services/api';

const SAMPLE = `# Exemple de code vulnérable — Analysez-le !
import sqlite3

api_key = "sk_live_abcdefgh12345678"

def get_user(user_id):
    conn = sqlite3.connect("db.sqlite3")
    cursor = conn.cursor()
    # Injection SQL possible ici
    cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
    return cursor.fetchone()

def run_command(user_input):
    eval(user_input)
`;

const LANGUAGES = [
  { value: 'python', label: 'Python' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'php', label: 'PHP' },
];

export default function DevAssistant() {
  const [code, setCode] = useState(SAMPLE);
  const [language, setLanguage] = useState('python');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [results, setResults] = useState(null);

  const analyze = async () => {
    setLoading(true);
    setError('');
    setResults(null);
    try {
      const { data } = await devAssistantAPI.analyze(code, language);
      setResults(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Backend hors ligne — lancez start_backend.bat');
    } finally {
      setLoading(false);
    }
  };

  const levelStyle = {
    critical: 'border-red/30 bg-red/5',
    warning: 'border-amber/30 bg-amber/5',
  };
  const levelText = {
    critical: 'text-red',
    warning: 'text-amber',
  };

  return (
    <div className="p-6 max-w-6xl animate-fade-in">
      <div className="mb-5">
        <h1 className="font-display font-bold text-2xl text-white">Secure Dev Assistant</h1>
        <p className="text-sm text-slate-400 mt-1">Analysez votre code et détectez les vulnérabilités</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Editor */}
        <div className="card flex flex-col overflow-hidden">
          <div className="flex items-center gap-2 px-4 py-3 border-b border-white/8">
            <select
              value={language}
              onChange={e => setLanguage(e.target.value)}
              className="bg-bg3 text-slate-300 text-xs rounded-lg px-3 py-1.5 border border-white/8 outline-none"
            >
              {LANGUAGES.map(l => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>
            <button onClick={analyze} disabled={loading} className="btn-primary px-4 py-1.5 text-xs ml-auto disabled:opacity-50">
              {loading ? 'Analyse en cours…' : 'Analyser le code'}
            </button>
            <button onClick={() => { setCode(''); setResults(null); setError(''); }} className="text-xs text-slate-400 hover:text-red px-2 py-1.5 rounded">
              Effacer
            </button>
          </div>
          <textarea
            value={code}
            onChange={e => setCode(e.target.value)}
            className="flex-1 bg-transparent p-4 text-xs text-slate-300 font-mono outline-none resize-none leading-relaxed"
            style={{ minHeight: 400 }}
            spellCheck={false}
          />
        </div>

        {/* Results */}
        <div className="card overflow-y-auto" style={{ maxHeight: 500 }}>
          {error && (
            <div className="m-4 p-3 rounded-xl bg-red/5 border border-red/20 text-xs text-red">
              {error}
            </div>
          )}

          {!results && !error && (
            <div className="flex flex-col items-center justify-center h-full py-16 text-center">
              <div className="text-4xl mb-3">🔍</div>
              <p className="text-sm text-slate-400">
                Collez votre code à gauche et cliquez sur <strong className="text-white">Analyser</strong>
              </p>
            </div>
          )}

          {results && results.findings.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full py-16 text-center">
              <div className="text-4xl mb-3">✅</div>
              <div className="font-display font-bold text-green-400 mb-2">Aucune vulnérabilité détectée</div>
              <p className="text-sm text-slate-400">L'analyse automatique n'a rien trouvé de suspect dans ce code.</p>
            </div>
          )}

          {results && results.findings.length > 0 && (
            <>
              {/* Score banner */}
              <div className={`p-4 flex items-center justify-between ${results.score >= 80 ? 'bg-green/10' : results.score >= 60 ? 'bg-amber/10' : 'bg-red/10'}`}>
                <div>
                  <span className="font-display font-bold text-2xl text-white">{results.score}</span>
                  <span className="text-slate-400 text-sm">/100</span>
                  <div className="text-xs text-slate-400 mt-0.5">Score de sécurité du code</div>
                </div>
                <div className="text-right text-xs text-slate-300">
                  <div>{results.findings.filter(f => f.level === 'critical').length} critique(s)</div>
                  <div>{results.findings.filter(f => f.level === 'warning').length} avertissement(s)</div>
                </div>
              </div>

              {/* Findings */}
              <div className="p-4 space-y-3">
                {results.findings.map((f, i) => (
                  <div key={i} className={`rounded-xl border p-4 ${levelStyle[f.level] || 'border-white/8'}`}>
                    <div className={`text-xs font-bold uppercase tracking-wider mb-1 ${levelText[f.level] || 'text-slate-400'}`}>
                      {f.level === 'critical' ? '❌ CRITIQUE' : '⚠️ ATTENTION'} · Ligne {f.line}
                    </div>
                    <div className="font-semibold text-sm text-white mb-1">{f.title}</div>
                    <p className="text-xs text-slate-400 leading-relaxed">{f.desc}</p>
                  </div>
                ))}
              </div>

              {/* AI Review */}
              {results.ai_review && (
                <div className="m-4 p-4 rounded-xl bg-violet/5 border border-violet/20">
                  <div className="inline-flex items-center gap-1.5 text-[10px] font-bold text-violet bg-violet/15 px-3 py-1 rounded-full mb-3 uppercase tracking-wider">
                    🤖 Revue de code IA — ZAKSOFT Assistant
                  </div>
                  <div className="text-sm text-slate-300 leading-relaxed whitespace-pre-line">
                    {results.ai_review.full_text || results.ai_review.summary}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
