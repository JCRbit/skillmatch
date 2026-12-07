import '@testing-library/jest-dom/vitest'
import { beforeEach } from 'vitest'
import i18n from '../i18n'

// Keep tests deterministic: Spanish is the product default.
beforeEach(() => {
  window.localStorage.setItem('skillmatch.locale', 'es')
  void i18n.changeLanguage('es')
})
