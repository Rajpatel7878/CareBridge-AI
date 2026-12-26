import { describe, it, expect } from 'vitest'
import i18n, { setLanguage } from '../i18n'

describe('Language switching', () => {
  it('switches language and updates i18n', () => {
    setLanguage('hi')
    expect(i18n.language).toBe('hi')
    setLanguage('en')
    expect(i18n.language).toBe('en')
  })

  it('translates a known key in both languages', () => {
    setLanguage('en')
    expect(i18n.t('home')).toBe('Home')
    setLanguage('hi')
    expect(i18n.t('home')).toBe('होम')
    setLanguage('en')
  })
})
