import { gunzipSync, gzipSync, strFromU8, strToU8 } from 'fflate';
import { readWorkspaceCache, writeWorkspaceCache } from '../data/setupDraft';

const GZIP_PREFIX = 'gzip:v1:';

function readStudyStorage<T>(key: string): T | null {
  const value = localStorage.getItem(key);
  if (value === null) return null;
  if (!value.startsWith(GZIP_PREFIX)) return JSON.parse(value);
  const binary = atob(value.slice(GZIP_PREFIX.length));
  return JSON.parse(strFromU8(gunzipSync(Uint8Array.from(binary, char => char.charCodeAt(0)))));
}

function writeStudyStorage(key: string, value: unknown): boolean {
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

type StudyStorage = {
  read<T>(key: string): T | null;
  write(key: string, value: unknown): boolean | Promise<boolean>;
};

export const legacyStudyStorage: StudyStorage = { read: readStudyStorage, write: writeStudyStorage };

export async function connectStudyStorage(keys: readonly string[]): Promise<StudyStorage> {
  if (typeof indexedDB === 'undefined') return legacyStudyStorage;
  try {
    const records = await Promise.all(keys.map(async key => [key, await readWorkspaceCache(key)] as const));
    const cache = new Map(records);
    return {
      read<T>(key: string): T | null {
        const stored = cache.get(key);
        return stored === undefined ? readStudyStorage<T>(key) : stored as T;
      },
      async write(key, value) {
        let previous: string | null = null;
        try { previous = localStorage.getItem(key); } catch { /* IndexedDB can still be used. */ }
        try { await writeWorkspaceCache(key, value); } catch { return false; }
        cache.set(key, value);
        // Retire the legacy copy only after the database commits the new value.
        try {
          if (previous !== null && localStorage.getItem(key) === previous) localStorage.removeItem(key);
        } catch { /* The database copy is already saved. */ }
        return true;
      },
    };
  } catch {
    return legacyStudyStorage;
  }
}
