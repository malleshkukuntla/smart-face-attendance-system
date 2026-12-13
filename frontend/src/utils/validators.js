export const isEmail = (v) => /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(String(v || '').trim());
export const isPhone = (v) => /^\+?\d{10,15}$/.test(String(v || '').replace(/\s/g, ''));

export function passwordIssue(pw) {
  const p = String(pw || '');
  const missing = [];
  if (p.length < 8) missing.push('at least 8 characters');
  if (!/[A-Z]/.test(p)) missing.push('an uppercase letter');
  if (!/[a-z]/.test(p)) missing.push('a lowercase letter');
  if (!/\d/.test(p)) missing.push('a digit');
  if (!/[^A-Za-z0-9]/.test(p)) missing.push('a special character');
  return missing.length ? `Password needs ${missing.join(', ')}` : '';
}
