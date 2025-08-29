const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:5000';
const USE_BACKEND = (import.meta.env.VITE_USE_BACKEND || 'false').toLowerCase() === 'true';

async function postJson(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || `Request failed: ${res.status}`);
  }
  return data;
}

export async function backendPredictTabular(values) {
  return postJson('/api/predict_tabular', { values });
}

export async function backendPredictImageBase64(imageBase64, meta) {
  return postJson('/api/predict_image', { image_base64: imageBase64, ...meta });
}

export async function backendEncrypt(diagnosis, password) {
  return postJson('/api/encrypt', { diagnosis, password });
}

export async function backendDecrypt(token, password) {
  return postJson('/api/decrypt', { token, password });
}

export async function backendListRecords() {
  const res = await fetch(`${API_BASE}/api/records`);
  const data = await res.json();
  if (!data.ok) throw new Error('Failed to fetch records');
  return data.records || [];
}

export { API_BASE, USE_BACKEND };


