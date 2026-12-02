import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { evaluateRoleProfileCard, ROLE_PROFILES_V1 } from '../api/candidateMatching'
import type { CandidateEvidenceSnapshot, RoleProfileDefinition } from '../types/matching'
import { RoleCardsComparison } from './RoleCardsComparison'

const sampleProfiles: RoleProfileDefinition[] = [
  ROLE_PROFILES_V1[0],
  ROLE_PROFILES_V1[1],
  ROLE_PROFILES_V1[2],
]

function installMinimalDom(): HTMLElement {
  const g = globalThis as unknown as {
    document?: Document
    window?: unknown
    navigator?: unknown
    IS_REACT_ACT_ENVIRONMENT?: boolean
  }

  function createNode(tagName: string) {
    const attrs: Record<string, string> = {}
    const children: ReturnType<typeof createNode>[] = []
    let textContent = ''
    let parent: ReturnType<typeof createNode> | null = null
    const listeners: Record<string, Array<(ev: unknown) => void>> = {}

    const node = {
      tagName: tagName.toUpperCase(),
      nodeType: 1,
      style: {} as Record<string, string>,
      className: '',
      parentNode: null as ReturnType<typeof createNode> | null,
      childNodes: children,
      children,
      get textContent(): string {
        if (children.length === 0) return textContent
        return children.map((c) => c.textContent).join('')
      },
      set textContent(val: string) {
        textContent = String(val)
        children.length = 0
      },
      setAttribute(name: string, val: string) {
        attrs[name] = String(val)
        if (name === 'class') node.className = String(val)
      },
      getAttribute(name: string): string | null {
        if (name === 'class') return node.className || null
        return Object.prototype.hasOwnProperty.call(attrs, name) ? attrs[name] : null
      },
      hasAttribute(name: string): boolean {
        return Object.prototype.hasOwnProperty.call(attrs, name)
      },
      removeAttribute(name: string) {
        delete attrs[name]
      },
      appendChild(child: ReturnType<typeof createNode>) {
        child.parentNode = node
        parent = node
        children.push(child)
        return child
      },
      insertBefore(
        child: ReturnType<typeof createNode>,
        ref: ReturnType<typeof createNode> | null,
      ) {
        child.parentNode = node
        parent = node
        if (!ref) {
          children.push(child)
        } else {
          const idx = children.indexOf(ref)
          if (idx >= 0) children.splice(idx, 0, child)
          else children.push(child)
        }
        return child
      },
      removeChild(child: ReturnType<typeof createNode>) {
        const idx = children.indexOf(child)
        if (idx >= 0) children.splice(idx, 1)
        child.parentNode = null
        return child
      },
      addEventListener(type: string, fn: (ev: unknown) => void) {
        if (!listeners[type]) listeners[type] = []
        listeners[type].push(fn)
      },
      removeEventListener(type: string, fn: (ev: unknown) => void) {
        if (!listeners[type]) return
        listeners[type] = listeners[type].filter((item) => item !== fn)
      },
      dispatchEvent(ev: { type: string; target?: unknown; currentTarget?: unknown }) {
        ev.target = ev.target ?? node
        ev.currentTarget = node
        for (const fn of listeners[ev.type] ?? []) {
          fn(ev)
        }
        return true
      },
      click() {
        node.dispatchEvent({ type: 'click', target: node, currentTarget: node })
      },
      get parentElement() {
        return parent
      },
    }
    return node
  }

  const body = createNode('body')
  const doc = {
    body,
    documentElement: createNode('html'),
    createElement(tag: string) {
      return createNode(tag)
    },
    createElementNS(_ns: string, tag: string) {
      return createNode(tag)
    },
    createTextNode(text: string) {
      const tn = createNode('#text')
      tn.nodeType = 3
      tn.textContent = text
      return tn
    },
    createComment(data: string) {
      const c = createNode('#comment')
      c.nodeType = 8
      c.textContent = data
      return c
    },
    addEventListener() {},
    removeEventListener() {},
  }

  g.document = doc as unknown as Document
  g.window = { document: doc, addEventListener() {}, removeEventListener() {} }
  g.navigator = { userAgent: 'node' }
  g.IS_REACT_ACT_ENVIRONMENT = true

  const container = createNode('div')
  body.appendChild(container)
  return container as unknown as HTMLElement
}

function collectNodes(root: unknown, predicate: (n: Record<string, unknown>) => boolean): Array<Record<string, unknown>> {
  const out: Array<Record<string, unknown>> = []
  function walk(node: unknown) {
    if (!node || typeof node !== 'object') return
    const rec = node as Record<string, unknown>
    if (predicate(rec)) out.push(rec)
    const kids = Array.isArray(rec.children) ? rec.children : []
    for (const k of kids) walk(k)
  }
  walk(root)
  return out
}

function findButtonByText(container: HTMLElement, textPattern: RegExp) {
  const buttons = collectNodes(
    container,
    (n) => n.tagName === 'BUTTON' && textPattern.test(String(n.textContent ?? '')),
  )
  return buttons[0] as { click: () => void; getAttribute: (k: string) => string | null } | undefined
}

async function flushPromises() {
  await act(async () => {
    await Promise.resolve()
    await Promise.resolve()
  })
}

describe('RoleCardsComparison', () => {
  let container: HTMLElement
  let root: Root

  beforeEach(() => {
    container = installMinimalDom()
    root = createRoot(container)
  })

  afterEach(async () => {
    await act(async () => {
      root.unmount()
    })
  })

  it('distinguishes confirmed evidence, declared-only skills and gaps in evaluation', () => {
    const snapshot: CandidateEvidenceSnapshot = {
      confirmedEvidenceSkills: ['sql'],
      evidenceLabelsBySkill: { sql: ['API Pedidos: SQL (PostgreSQL)'] },
      declaredSkills: ['sql', 'git', 'openapi'],
    }

    const evaluated = evaluateRoleProfileCard(ROLE_PROFILES_V1[0], snapshot)

    expect(evaluated.essentialConfirmedCount).toBe(1)
    expect(evaluated.essentialDeclaredOnlyCount).toBe(1)
    expect(evaluated.confirmedSkills).toEqual(['sql'])
    expect(evaluated.declaredOnlySkills).toEqual(['git', 'openapi'])
    expect(evaluated.gapSkills).toEqual([])
  })

  it('renders loading and empty selection states, then allows adding and removing up to 3 role cards', async () => {
    const loadProfiles = vi.fn().mockResolvedValue(sampleProfiles)
    const loadSnapshot = vi.fn().mockResolvedValue({
      confirmedEvidenceSkills: ['sql', 'git'],
      evidenceLabelsBySkill: { sql: ['Proyecto Backend: SQL'] },
      declaredSkills: ['html', 'css'],
    })

    await act(async () => {
      root.render(
        <RoleCardsComparison
          accessToken="token-test"
          loadProfiles={loadProfiles}
          loadSnapshot={loadSnapshot}
        />,
      )
    })

    expect(container.textContent).toMatch(/Cargando perfiles de rol/i)

    await flushPromises()

    expect(container.textContent).toMatch(/Selecciona entre 1 y 3 perfiles de rol/i)

    const addBackend = findButtonByText(container, /Añadir: Backend Developer Junior/i)
    const addFrontend = findButtonByText(container, /Añadir: Frontend Developer Junior/i)
    const addQa = findButtonByText(container, /Añadir: QA Automation Junior/i)
    expect(addBackend).toBeDefined()
    expect(addFrontend).toBeDefined()
    expect(addQa).toBeDefined()

    await act(async () => {
      addBackend?.click()
      addFrontend?.click()
      addQa?.click()
    })

    const cardsAfterAdd = collectNodes(container, (n) => n.tagName === 'ARTICLE')
    expect(cardsAfterAdd.length).toBe(3)

    const removeBackend = findButtonByText(container, /Quitar: Backend Developer Junior/i)
    await act(async () => {
      removeBackend?.click()
    })

    const cardsAfterRemove = collectNodes(container, (n) => n.tagName === 'ARTICLE')
    expect(cardsAfterRemove.length).toBe(2)
  })

  it('enforces the maximum of 3 role cards when attempting to add a 4th profile', async () => {
    const profilesWithExtra = [
      ...sampleProfiles,
      {
        ...ROLE_PROFILES_V1[0],
        role_id: 'backend_extra' as RoleProfileDefinition['role_id'],
        name: 'Backend Extra Profile',
      },
    ]

    await act(async () => {
      root.render(
        <RoleCardsComparison
          accessToken="token-test"
          loadProfiles={vi.fn().mockResolvedValue(profilesWithExtra)}
          loadSnapshot={vi.fn().mockResolvedValue({
            confirmedEvidenceSkills: [],
            evidenceLabelsBySkill: {},
            declaredSkills: [],
          })}
        />,
      )
    })

    await flushPromises()

    await act(async () => {
      findButtonByText(container, /Añadir: Backend Developer Junior/i)?.click()
      findButtonByText(container, /Añadir: Frontend Developer Junior/i)?.click()
      findButtonByText(container, /Añadir: QA Automation Junior/i)?.click()
      findButtonByText(container, /Añadir: Backend Extra Profile/i)?.click()
    })

    expect(container.textContent).not.toMatch(/Backend Extra Profile/i)
    expect(container.textContent).toMatch(/Solo puedes comparar hasta 3 role cards a la vez/i)
  })

  it('renders error alert when loading profiles fails', async () => {
    await act(async () => {
      root.render(
        <RoleCardsComparison
          accessToken="token-test"
          loadProfiles={vi.fn().mockRejectedValue(new Error('Fallo al cargar perfiles'))}
          loadSnapshot={vi.fn().mockResolvedValue({
            confirmedEvidenceSkills: [],
            evidenceLabelsBySkill: {},
            declaredSkills: [],
          })}
        />,
      )
    })

    await flushPromises()

    expect(container.textContent).toMatch(/Fallo al cargar perfiles/i)
  })
})
