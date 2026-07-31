import axios from 'axios';

// In production (Vercel), VITE_API_URL is empty — Vercel proxies /api/* to Render.
// In development, falls back to localhost:8000.
const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
});

API.interceptors.request.use((config) => {
  const token = localStorage.getItem('zaksoft_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

API.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('zaksoft_token');
      localStorage.removeItem('zaksoft_user');
    }
    return Promise.reject(err);
  }
);

export const authAPI = {
  register: (data) => API.post('/api/auth/register', data),
  login:    (data) => API.post('/api/auth/login', data),
  me:       ()     => API.get('/api/auth/me'),
};

export const scanAPI = {
  scan:    (url) => API.post('/api/scan', { url, save: false }),
  status:  (jobId) => API.get(`/api/scan/status/${jobId}`),
  save:    (url, name) => API.post('/api/scan/save', { url, website_name: name }),
  history: ()    => API.get('/api/scans'),
  pdf:     (scanId) => API.get(`/api/scan/${scanId}/pdf`, { responseType: 'blob' }),
  exportAll: () => API.get('/api/scans/export/pdf', { responseType: 'blob' }),
  chat:    (msg) => API.post('/api/chat', { message: msg }),
  health:  ()    => API.get('/api/health'),
};

export const teamAPI = {
  invite:        (email)         => API.post('/api/team/invites', { email }),
  sentInvites:   ()              => API.get('/api/team/invites'),
  previewInvite: (token)         => API.get(`/api/team/invites/${token}`),
  acceptInvite:  (token, payload) => API.post(`/api/team/invites/${token}/accept`, payload),
  members:       ()              => API.get('/api/team/members'),
  removeMember:  (membershipId)  => API.delete(`/api/team/members/${membershipId}`),
};

export const websitesAPI = {
  list: () => API.get('/api/websites'),
  updateSchedule: (websiteId, payload) => API.put(`/api/websites/${websiteId}/schedule`, payload),
};

export const devAssistantAPI = {
  analyze: (code, language) => API.post('/api/dev/analyze', { code, language }),
};

export const trainingAPI = {
  quizzes:        ()               => API.get('/api/training/quizzes'),
  quiz:           (quizId)         => API.get(`/api/training/quizzes/${quizId}`),
  submitQuiz:     (quizId, score, total) =>
    API.post(`/api/training/quizzes/${quizId}/submit`, { score, total }),
  phishingSims:   ()               => API.get('/api/training/phishing-simulations'),
  phishingSim:    (simId)          => API.get(`/api/training/phishing-simulations/${simId}`),
  submitPhishing: (simId, answer)  =>
    API.post(`/api/training/phishing-simulations/${simId}/submit`, { answer }),
  stats:          ()               => API.get('/api/training/stats'),
};

export default API;
