import { useState, useEffect, useCallback } from 'react';
import { trainingAPI } from '../services/api';

export default function Training() {
  const [quizzes, setQuizzes]     = useState([]);
  const [sims, setSims]           = useState([]);
  const [stats, setStats]         = useState(null);
  const [loading, setLoading]     = useState(true);

  // Quiz-taking state
  const [activeQuiz, setActiveQuiz] = useState(null); // full quiz detail
  const [questionIdx, setQuestionIdx] = useState(-1);  // -1 = not started, -2 = finished
  const [answered, setAnswered]   = useState(null);
  const [score, setScore]         = useState(0);

  // Phishing simulation state
  const [activeSim, setActiveSim] = useState(null);
  const [simAnswer, setSimAnswer] = useState(null);
  const [simResult, setSimResult] = useState(null);

  const refreshStats = useCallback(() => {
    trainingAPI.stats().then(r => setStats(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    Promise.all([trainingAPI.quizzes(), trainingAPI.phishingSims()])
      .then(([q, s]) => { setQuizzes(q.data); setSims(s.data); })
      .catch(() => {})
      .finally(() => setLoading(false));
    refreshStats();
  }, [refreshStats]);

  const completedQuizIds = new Set(
    (stats?.recent_results || []).filter(r => r.activity_type === 'quiz').map(r => r.activity_id)
  );

  const startQuiz = (quizId) => {
    trainingAPI.quiz(quizId).then(r => {
      setActiveQuiz(r.data);
      setQuestionIdx(0);
      setAnswered(null);
      setScore(0);
    });
  };

  const answer = (i) => {
    if (answered !== null) return;
    setAnswered(i);
    if (i === activeQuiz.questions[questionIdx].correct) setScore(s => s + 1);
  };

  const nextQuestion = () => {
    if (questionIdx >= activeQuiz.questions.length - 1) {
      trainingAPI.submitQuiz(activeQuiz.id, score, activeQuiz.questions.length).then(refreshStats);
      setQuestionIdx(-2);
      return;
    }
    setQuestionIdx(i => i + 1);
    setAnswered(null);
  };

  const closeQuiz = () => { setActiveQuiz(null); setQuestionIdx(-1); };

  const startSim = (simId) => {
    trainingAPI.phishingSim(simId).then(r => {
      setActiveSim(r.data);
      setSimAnswer(null);
      setSimResult(null);
    });
  };

  const answerSim = (isPhishing) => {
    setSimAnswer(isPhishing);
    trainingAPI.submitPhishing(activeSim.id, isPhishing).then(r => {
      setSimResult(r.data);
      refreshStats();
    });
  };

  const closeSim = () => { setActiveSim(null); setSimAnswer(null); setSimResult(null); };

  const q = activeQuiz && questionIdx >= 0 ? activeQuiz.questions[questionIdx] : null;

  return (
    <div className="p-6 max-w-4xl space-y-6 animate-fade-in">
      <div>
        <h1 className="font-display font-bold text-2xl text-white">Formation Cyber</h1>
        <p className="text-sm text-slate-400 mt-1">Formez votre équipe aux bonnes pratiques</p>
      </div>

      {/* Real stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          [stats ? `${stats.quizzes_completed}/${stats.quizzes_available}` : '—', 'Quiz complétés'],
          [stats ? `${stats.average_score_percent}%` : '—', 'Score moyen quiz'],
          [stats ? stats.quizzes_available : '—', 'Modules disponibles'],
          [stats ? `${stats.phishing_simulations_completed}/${stats.phishing_simulations_available}` : '—', 'Simul. phishing'],
        ].map(([v, l]) => (
          <div key={l} className="card p-4 text-center">
            <div className="font-display font-bold text-xl text-cyan">{v}</div>
            <div className="text-xs text-slate-400 mt-1">{l}</div>
          </div>
        ))}
      </div>

      {/* Quiz modules */}
      {!activeQuiz && (
        <div className="space-y-3">
          {loading && <div className="card p-6 text-center text-slate-400 text-sm">Chargement…</div>}
          {quizzes.map(quiz => {
            const done = completedQuizIds.has(quiz.id);
            return (
              <div key={quiz.id} className="card p-5">
                <div className="flex items-center gap-4">
                  <span className="text-2xl">{quiz.icon}</span>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-display font-semibold text-sm text-white">{quiz.title}</span>
                      <span
                        className="text-[10px] px-2 py-0.5 rounded-full font-bold"
                        style={done ? { background: '#22c55e20', color: '#22c55e' } : { background: '#64748b20', color: '#64748b' }}
                      >
                        {done ? 'Complété' : 'À faire'}
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 mt-0.5">{quiz.description} · {quiz.question_count} questions</p>
                  </div>
                  <button onClick={() => startQuiz(quiz.id)} className="btn-primary px-4 py-2 text-sm shrink-0">
                    {done ? 'Refaire →' : 'Commencer →'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Active quiz */}
      {activeQuiz && (
        <div className="card p-6">
          <div className="flex items-center justify-between mb-5">
            <h3 className="font-display font-semibold text-white">{activeQuiz.title}</h3>
            <button onClick={closeQuiz} className="text-xs text-slate-400 hover:text-white">← Retour</button>
          </div>

          {questionIdx === -2 && (
            <div className="text-center py-8">
              <div className="text-5xl mb-3">🎉</div>
              <div className="font-display font-bold text-lg text-white mb-2">Quiz terminé !</div>
              <p className="text-sm text-slate-400 mb-4">
                Score : {score}/{activeQuiz.questions.length}
              </p>
              <button onClick={closeQuiz} className="btn-primary px-5 py-2 text-sm">Retour aux modules →</button>
            </div>
          )}

          {q && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs text-slate-400">{questionIdx + 1}/{activeQuiz.questions.length}</span>
                <div className="h-1.5 flex-1 mx-4 rounded-full bg-bg3 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-cyan to-violet transition-all"
                    style={{ width: ((questionIdx + 1) / activeQuiz.questions.length * 100) + '%' }}
                  />
                </div>
              </div>
              <p className="font-semibold text-white text-sm">{q.q}</p>
              <div className="space-y-2">
                {q.opts.map((opt, i) => {
                  const isCorrect = i === q.correct;
                  const isChosen  = i === answered;
                  let cls = 'border border-white/8 text-slate-300 hover:border-cyan/30 hover:text-white';
                  if (answered !== null) {
                    if (isCorrect) cls = 'border border-green/50 bg-green/10 text-green-400';
                    else if (isChosen) cls = 'border border-red/50 bg-red/10 text-red';
                    else cls = 'border border-white/5 text-slate-500';
                  }
                  return (
                    <button key={i} onClick={() => answer(i)} disabled={answered !== null}
                      className={`w-full text-left text-sm px-4 py-2.5 rounded-xl transition-all ${cls}`}>
                      {opt}
                    </button>
                  );
                })}
              </div>
              {answered !== null && (
                <div className={`p-3 rounded-xl text-xs ${answered === q.correct ? 'bg-green/10 text-green-400 border border-green/20' : 'bg-red/10 text-red border border-red/20'}`}>
                  {q.exp}
                </div>
              )}
              {answered !== null && (
                <button onClick={nextQuestion} className="btn-primary px-5 py-2 text-sm">
                  {questionIdx < activeQuiz.questions.length - 1 ? 'Question suivante →' : 'Terminer ✓'}
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {/* Phishing simulation */}
      {!activeQuiz && (
        <div className="card p-6">
          <h3 className="font-display font-semibold text-white mb-4">Simulation de phishing</h3>

          {!activeSim && sims.map(sim => (
            <div key={sim.id} className="flex items-center justify-between">
              <div>
                <p className="text-sm text-white font-medium">{sim.title}</p>
                <p className="text-xs text-slate-400 mt-0.5">Analysez un vrai email et détectez les signaux d'alerte.</p>
              </div>
              <button onClick={() => startSim(sim.id)} className="btn-primary px-4 py-2 text-sm">Lancer →</button>
            </div>
          ))}

          {activeSim && !simResult && (
            <div className="space-y-4">
              <div className="rounded-xl border border-white/8 p-4 bg-bg3/40 text-sm">
                <div className="text-xs text-slate-400 mb-1">
                  De : <span className="text-slate-300">{activeSim.sender_name} &lt;{activeSim.sender_email}&gt;</span>
                </div>
                <div className="font-semibold text-white mb-2">{activeSim.subject}</div>
                <div className="text-slate-300 whitespace-pre-line text-xs leading-relaxed">{activeSim.body}</div>
              </div>
              <p className="text-sm text-white font-medium">Est-ce un email de phishing ?</p>
              <div className="flex gap-3">
                <button onClick={() => answerSim(true)} className="btn-primary px-5 py-2 text-sm">Oui, c'est du phishing</button>
                <button onClick={() => answerSim(false)} className="px-5 py-2 text-sm rounded-xl border border-white/8 text-slate-300 hover:text-white">
                  Non, c'est légitime
                </button>
              </div>
            </div>
          )}

          {activeSim && simResult && (
            <div className="space-y-3">
              <div className={`p-3 rounded-xl text-sm ${simResult.correct ? 'bg-green/10 text-green-400 border border-green/20' : 'bg-red/10 text-red border border-red/20'}`}>
                {simResult.correct ? '✅ Bonne réponse !' : '❌ Mauvaise réponse.'} Cet email {simResult.is_phishing ? 'est bien' : "n'est pas"} du phishing.
              </div>
              <p className="text-xs text-slate-400 font-medium">Signaux d'alerte à repérer :</p>
              <ul className="space-y-1.5">
                {simResult.red_flags.map((flag, i) => (
                  <li key={i} className="text-xs text-slate-300 flex gap-2">
                    <span className="text-amber shrink-0">⚠</span> {flag}
                  </li>
                ))}
              </ul>
              <button onClick={closeSim} className="btn-primary px-5 py-2 text-sm">Terminer →</button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
