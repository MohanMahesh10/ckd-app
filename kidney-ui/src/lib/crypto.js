function strToBuf(str) {
  return new TextEncoder().encode(str);
}

function bufToB64(buf) {
  return btoa(String.fromCharCode(...new Uint8Array(buf)));
}

function b64ToBuf(b64) {
  const bin = atob(b64);
  const arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  return arr.buffer;
}

async function deriveKey(password, salt) {
  const keyMaterial = await crypto.subtle.importKey(
    'raw', strToBuf(password), { name: 'PBKDF2' }, false, ['deriveKey']
  );
  return crypto.subtle.deriveKey(
    { name: 'PBKDF2', salt, iterations: 200000, hash: 'SHA-256' },
    keyMaterial,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt', 'decrypt']
  );
}

export async function encryptText(plaintext, password) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await deriveKey(password, salt);
  const cipher = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv },
    key,
    strToBuf(plaintext)
  );
  const payload = {
    s: bufToB64(salt),
    i: bufToB64(iv),
    d: bufToB64(cipher)
  };
  return btoa(JSON.stringify(payload));
}

export async function decryptText(token, password) {
  try {
    const payload = JSON.parse(atob(token));
    const salt = new Uint8Array(b64ToBuf(payload.s));
    const iv = new Uint8Array(b64ToBuf(payload.i));
    const data = b64ToBuf(payload.d);
    const key = await deriveKey(password, salt);
    const plainBuf = await crypto.subtle.decrypt({ name: 'AES-GCM', iv }, key, data);
    return new TextDecoder().decode(plainBuf);
  } catch (e) {
    return null;
  }
}


