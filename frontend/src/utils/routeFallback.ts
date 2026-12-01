import type { UserRole } from '../types/auth'

export function getRoleFallbackPath(
  role: UserRole,
): '/empresa' | '/talento' {
  return role === 'empresa' ? '/empresa' : '/talento'
}
