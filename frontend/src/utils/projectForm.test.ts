import { describe, expect, it } from 'vitest'
import type { Project } from '../types/projects'
import {
  emptyProjectForm,
  formatProjectDate,
  parseStack,
  sortProjects,
  todayIso,
  validateProjectForm,
} from './projectForm'
import type { ProjectFormValues } from './projectForm'

const valid: ProjectFormValues = {
  ...emptyProjectForm('2026-11-20'),
  name: '  API   de reservas ',
  role: 'Backend',
  description: '  Servicio con FastAPI y PostgreSQL.  ',
  stack: 'Python, FastAPI; SQL\npython',
}

describe('parseStack', () => {
  it('separa por coma, punto y coma y salto de línea; sin vacíos ni repetidos', () => {
    expect(parseStack('Python, FastAPI; SQL\n python ,, ')).toEqual(['Python', 'FastAPI', 'SQL'])
  })
})

describe('validateProjectForm', () => {
  it('normaliza y construye el payload', () => {
    expect(validateProjectForm(valid)).toEqual({
      ok: true,
      payload: {
        name: 'API de reservas',
        role: 'Backend',
        description: 'Servicio con FastAPI y PostgreSQL.',
        stack: ['Python', 'FastAPI', 'SQL'],
        source_type: 'manual',
        source_url: null,
        project_date: '2026-11-20',
      },
    })
  })

  it('exige nombre, rol y descripción', () => {
    const result = validateProjectForm({ ...valid, name: ' ', role: '', description: '' })

    expect(result.ok).toBe(false)
    if (result.ok === false) expect(Object.keys(result.errors).sort()).toEqual(['description', 'name', 'role'])
  })

  it('respeta los límites del backend', () => {
    const result = validateProjectForm({
      ...valid,
      name: 'x'.repeat(121),
      description: 'x'.repeat(5001),
      stack: Array.from({ length: 31 }, (_, i) => `t${i}`).join(','),
    })

    expect(result.ok).toBe(false)
    if (result.ok === false) expect(Object.keys(result.errors).sort()).toEqual(['description', 'name', 'stack'])
  })

  it('rechaza una tecnología de más de 60 caracteres', () => {
    const result = validateProjectForm({ ...valid, stack: 'x'.repeat(61) })

    expect(result.ok).toBe(false)
  })

  it('rechaza un tipo de fuente que no pertenece a la taxonomía', () => {
    const result = validateProjectForm({
      ...valid,
      sourceType: 'invalid' as ProjectFormValues['sourceType'],
    })

    expect(result.ok).toBe(false)
    if (result.ok === false) expect(result.errors.sourceType).toBe('Selecciona una fuente válida.')
  })

  it('exige enlace para GitHub y portfolio, pero no para la entrada manual', () => {
    expect(validateProjectForm({ ...valid, sourceType: 'github' }).ok).toBe(false)
    expect(validateProjectForm({ ...valid, sourceType: 'portfolio' }).ok).toBe(false)
    expect(validateProjectForm({ ...valid, sourceType: 'manual' }).ok).toBe(true)
    expect(validateProjectForm({ ...valid, sourceType: 'other' }).ok).toBe(true)
  })

  it.each(['javascript:alert(1)', 'ftp://x.es', 'sin esquema.es'])('rechaza el enlace %s', (url) => {
    expect(validateProjectForm({ ...valid, sourceUrl: url }).ok).toBe(false)
  })

  it('acepta un enlace https y lo envía recortado', () => {
    const result = validateProjectForm({
      ...valid,
      sourceType: 'github',
      sourceUrl: ' https://github.com/ejemplo/repo ',
    })

    expect(result.ok && result.payload.source_url).toBe('https://github.com/ejemplo/repo')
  })

  it.each(['', '2026-13-01', '2026-02-30', '20/11/2026'])('rechaza la fecha "%s"', (date) => {
    expect(validateProjectForm({ ...valid, projectDate: date }).ok).toBe(false)
  })
})

describe('fechas y orden', () => {
  it('todayIso usa la fecha local con ceros a la izquierda', () => {
    expect(todayIso(new Date(2026, 0, 5, 23, 59))).toBe('2026-01-05')
  })

  it('formatProjectDate no depende de la zona horaria', () => {
    expect(formatProjectDate('2026-11-20')).toContain('2026')
    expect(formatProjectDate('no-fecha')).toBe('no-fecha')
  })

  it('sortProjects pone primero lo más reciente y no muta la entrada', () => {
    const project = (id: number, project_date: string) => ({ id, project_date }) as Project
    const input = [project(1, '2026-01-01'), project(2, '2026-06-01'), project(3, '2026-06-01')]

    expect(sortProjects(input).map((p) => p.id)).toEqual([3, 2, 1])
    expect(input.map((p) => p.id)).toEqual([1, 2, 3])
  })
})
