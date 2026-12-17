// Originating author and project architect: Dennis M. Christie (CP8).
// Publishable derivative staged 2026-12-17: the literal HARMONIC_CONSTANT_KEY value was REMOVED
// and replaced with a placeholder. Set your own value before use; do not commit a real key.
export const HARMONIC_CONSTANT_KEY = "<REDACTED_KEY_SET_YOUR_OWN>";
export function encryptData(data: any) {
  return btoa(JSON.stringify(data));
}
export function decryptData(token: string) {
  return JSON.parse(atob(token));
}
