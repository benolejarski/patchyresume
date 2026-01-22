const STORAGE_KEY = 'resume-patcher:api-key';

const encoder = new TextEncoder();
const decoder = new TextDecoder();

function toBase64(buffer: ArrayBuffer) {
  return btoa(String.fromCharCode(...new Uint8Array(buffer)));
}

function fromBase64(encoded: string) {
  return Uint8Array.from(atob(encoded), (char) => char.charCodeAt(0));
}

async function deriveKey() {
  const passphrase = `${navigator.userAgent}-${location.origin}`;
  const baseKey = await crypto.subtle.importKey(
    'raw',
    encoder.encode(passphrase),
    { name: 'PBKDF2' },
    false,
    ['deriveKey']
  );

  return crypto.subtle.deriveKey(
    {
      name: 'PBKDF2',
      salt: encoder.encode('resume-patcher-salt'),
      iterations: 100000,
      hash: 'SHA-256'
    },
    baseKey,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt', 'decrypt']
  );
}

export async function saveApiKey(apiKey: string) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await deriveKey();
  const cipher = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv },
    key,
    encoder.encode(apiKey)
  );

  const payload = JSON.stringify({
    iv: toBase64(iv),
    cipher: toBase64(cipher)
  });

  localStorage.setItem(STORAGE_KEY, payload);
}

export async function loadApiKey() {
  const payload = localStorage.getItem(STORAGE_KEY);
  if (!payload) {
    return null;
  }

  const { iv, cipher } = JSON.parse(payload) as { iv: string; cipher: string };
  const key = await deriveKey();
  const plain = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: fromBase64(iv) },
    key,
    fromBase64(cipher)
  );

  return decoder.decode(plain);
}

export function clearApiKey() {
  localStorage.removeItem(STORAGE_KEY);
}
