import { useState, useEffect, useRef } from 'react';
import { scanAPI } from '../services/api';
import ScanForm from '../components/Scanner/ScanForm';
import ScanAnimation from '../components/Scanner/ScanAnimation';
import ScanReport from '../components/Scanner/ScanReport';

const POLL_INTERVAL_MS = 1500;
const MAX_POLLS = 30; // ~45s before giving up

async function pollScanResult(jobId) {
  for (let i = 0; i < MAX_POLLS; i++) {
    await new Promise((resolve) => setTimeout(resolve, POLL_INTERVAL_MS));
    const { data } = await scanAPI.status(jobId);
    if (data.status === 'done') return data.result;
    if (data.status === 'error') throw new Error(data.error || 'Le scan a échoué');
  }
  throw new Error('Le scan prend trop de temps — réessayez plus tard');
}

export default function Scanner() {
  const [loading, setLoading] = useState(false);
  const [step, setStep]       = useState(0);
  const [report, setReport]   = useState(null);
  const [error, setError]     = useState('');
  const timerRef = useRef(null);

  useEffect(() => () => clearInterval(timerRef.current), []);

  const handleScan = async (url) => {
    setLoading(true);
    setStep(0);
    setReport(null);
    setError('');

    // Animate steps while waiting
    timerRef.current = setInterval(() => {
      setStep(prev => (prev < 4 ? prev + 1 : prev));
    }, 1800);

    try {
      const { data: job } = await scanAPI.scan(url);
      const result = await pollScanResult(job.job_id);
      clearInterval(timerRef.current);
      setStep(5);
      setTimeout(() => { setReport(result); setLoading(false); }, 400);
    } catch (err) {
      clearInterval(timerRef.current);
      setError(err.response?.data?.detail || err.message || 'Backend hors ligne — lancez start_backend.bat');
      setLoading(false);
    }
  };

  return (
    <div className="p-6 max-w-4xl space-y-5 animate-fade-in">
      <div>
        <h1 className="font-display font-bold text-2xl text-white">Scanner IA</h1>
        <p className="text-sm text-slate-400 mt-1">Analyse complète : SSL · Headers · OWASP · IA</p>
      </div>

      <ScanForm onScan={handleScan} loading={loading} />

      {loading && <ScanAnimation step={step} />}

      {error && (
        <div className="p-4 rounded-xl bg-red/5 border border-red/20 text-sm text-red">
          {error}
        </div>
      )}

      {report && <ScanReport data={report} />}
    </div>
  );
}
