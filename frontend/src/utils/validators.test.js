import { describe, expect, it } from 'vitest';
import { isEmail, isPhone, passwordIssue } from './validators.js';

describe('validators', () => {
  it('validates emails', () => {
    expect(isEmail('a@b.co')).toBe(true);
    expect(isEmail('nope')).toBe(false);
  });
  it('validates phone numbers', () => {
    expect(isPhone('9876543210')).toBe(true);
    expect(isPhone('123')).toBe(false);
  });
  it('reports password problems', () => {
    expect(passwordIssue('weak')).toMatch(/at least 8/);
    expect(passwordIssue('Passw0rd!x')).toBe('');
  });
});
