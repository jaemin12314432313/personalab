import { gunzipSync, gzipSync, strFromU8, strToU8 } from 'fflate';

const GZIP_PREFIX = 'gzip:v1:';

export function readStudyStorage<T>(key: string): T | null {
  const value = localStorage.getItem(key);
  if (value === null) return null;
  if (!value.startsWith(GZIP_PREFIX)) return JSON.parse(value);
  const binary = atob(value.slice(GZIP_PREFIX.length));
  return JSON.parse(strFromU8(gunzipSync(Uint8Array.from(binary, char => char.charCodeAt(0)))));
}

export function writeStudyStorage(key: string, value: unknown): boolean {
  try {
    const json = JSON.stringify(value);
    try {
      localStorage.setItem(key, json);
    } catch (error) {
      if (typeof error !== 'object' || error === null || !('name' in error) || error.name !== 'QuotaExceededError') return false;
      const compressed = gzipSync(strToU8(json));
      let binary = '';
      for (const byte of compressed) binary += String.fromCharCode(byte);
      const packed = GZIP_PREFIX + btoa(binary);
      if (packed.length >= json.length) return false;
      localStorage.setItem(key, packed);
    }
    return true;
  } catch {
    return false;
  }
}
