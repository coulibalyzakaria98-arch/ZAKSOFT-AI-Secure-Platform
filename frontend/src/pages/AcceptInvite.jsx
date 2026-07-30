import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { teamAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function AcceptInvite() {
  const { token } = useParams();
  const navigate = useNavigate();
  const { loginWithToken } = useAuth();

  const [preview, setPreview] = useState(null);
  const [previewError, setPreviewError] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [accepted, setAccepted] = useState(false);

  useEffect(() => {
    teamAPI.previewInvite(token)
      .then(r => setPreview(r.data))
      .catch(err => setPreviewError(err.response?.data?.detail || 'Invitation introuvable ou expirée'));
  }, [token]);

  const submit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError('');
    try {
      const { data } = await teamAPI.acceptInvite(token, { full_name: fullName, password });
      if (data.access_token) {
        await loginWithToken(data.access_token);
        navigate('/dashboard');
      } else {
        setAccepted(true);
      }
    } catch (err) {
      setSubmitError(err.response?.data?.detail || "Impossible d'accepter l'invitation");
    } finally {
      setSubmitting(false);
    }
  };

  if (previewError) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-bg1 p-6">
        <div className="card p-8 max-w-md w-full text-center">
          <div className="text-4xl mb-3">⚠️</div>
          <p className="text-sm text-slate-300">{previewError}</p>
        </div>
      </div>
    );
  }

  if (!preview) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-bg1">
        <p className="text-sm text-slate-400">Chargement…</p>
      </div>
    );
  }

  if (accepted) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-bg1 p-6">
        <div className="card p-8 max-w-md w-full text-center">
          <div className="text-4xl mb-3">✅</div>
          <p className="text-sm text-slate-300 mb-4">
            Compte lié à l'équipe de {preview.owner_name}. Connectez-vous avec votre mot de passe habituel.
          </p>
          <button onClick={() => navigate('/login')} className="btn-primary px-5 py-2 text-sm">
            Aller à la connexion →
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-bg1 p-6">
      <div className="card p-8 max-w-md w-full">
        <h1 className="font-display font-bold text-xl text-white mb-2">Invitation ZAKSOFT</h1>
        <p className="text-sm text-slate-400 mb-6">
          <strong className="text-white">{preview.owner_name}</strong> vous invite à rejoindre son
          espace en tant que <strong className="text-white">{preview.role}</strong>.
        </p>

        {preview.status !== 'pending' ? (
          <p className="text-sm text-amber">Cette invitation a déjà été utilisée.</p>
        ) : preview.existing_account ? (
          <div className="space-y-4">
            <p className="text-sm text-slate-300">
              Un compte existe déjà pour {preview.email}. Acceptez pour lier ce compte à l'équipe,
              puis connectez-vous normalement.
            </p>
            <button
              onClick={submit}
              disabled={submitting}
              className="btn-primary px-5 py-2 text-sm w-full disabled:opacity-50"
            >
              {submitting ? 'Liaison…' : 'Accepter et lier mon compte →'}
            </button>
          </div>
        ) : (
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="text-xs text-slate-400 mb-1 block">Email</label>
              <input
                value={preview.email}
                disabled
                className="w-full bg-bg3 text-slate-500 rounded-lg px-3 py-2 border border-white/8"
              />
            </div>
            <div>
              <label className="text-xs text-slate-400 mb-1 block">Nom complet</label>
              <input
                value={fullName}
                onChange={e => setFullName(e.target.value)}
                className="w-full bg-bg3 text-white rounded-lg px-3 py-2 border border-white/8 outline-none"
              />
            </div>
            <div>
              <label className="text-xs text-slate-400 mb-1 block">Mot de passe</label>
              <input
                type="password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                required
                minLength={6}
                className="w-full bg-bg3 text-white rounded-lg px-3 py-2 border border-white/8 outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="btn-primary px-5 py-2 text-sm w-full disabled:opacity-50"
            >
              {submitting ? 'Création du compte…' : 'Créer mon compte et rejoindre →'}
            </button>
          </form>
        )}

        {submitError && <p className="text-xs text-red mt-3">{submitError}</p>}
      </div>
    </div>
  );
}
