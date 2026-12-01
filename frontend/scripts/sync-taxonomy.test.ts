import { describe, expect, it } from 'vitest'
import { parseCsv, readTaxonomy } from './sync-taxonomy.mjs'

describe('parseCsv', () => {
  it('admite comas, comillas escapadas y saltos de línea dentro de campos', () => {
    expect(parseCsv('name,description\r\nPython,"Lenguaje, ""potente""\r\nmultipropósito"')).toEqual([
      ['name', 'description'],
      ['Python', 'Lenguaje, "potente"\r\nmultipropósito'],
    ])
  })

  it('admite BOM y finales de línea CRLF', () => {
    expect(parseCsv('\uFEFFa,b\r\n1,2\r\n')).toEqual([
      ['a', 'b'],
      ['1', '2'],
    ])
  })

  it('rechaza comillas sin cerrar', () => {
    expect(() => parseCsv('a,b\n1,"incompleto')).toThrow(/sin cerrar/)
  })

  it('rechaza comillas dentro de campos no entrecomillados', () => {
    expect(() => parseCsv('a,b\nab"cd,ef')).toThrow(/comillas dentro/)
  })

  it('rechaza caracteres después de cerrar un campo entrecomillado', () => {
    expect(() => parseCsv('a,b\n"valor"x,otro')).toThrow(/inesperado/)
  })
})

describe('readTaxonomy', () => {
  it('extrae las columnas requeridas aunque haya otras columnas adicionales', () => {
    expect(
      readTaxonomy('category_id,category,canonical_id,skill\n1,Lenguajes,python,Python'),
    ).toEqual([{ canonicalId: 'python', label: 'Python', category: 'Lenguajes' }])
  })

  it('rechaza un CSV vacío', () => {
    expect(() => readTaxonomy('')).toThrow(/CSV/)
  })

  it('rechaza encabezados sin columnas requeridas', () => {
    expect(() => readTaxonomy('category,skill\nLenguajes,Python')).toThrow(/canonical_id/)
  })

  it('rechaza columnas requeridas duplicadas', () => {
    expect(() =>
      readTaxonomy('category,canonical_id,canonical_id,skill\nLenguajes,python,python,Python'),
    ).toThrow(/exactamente una columna/)
  })

  it('rechaza filas con un número incorrecto de campos', () => {
    expect(() =>
      readTaxonomy('category,canonical_id,skill\nLenguajes,python,Python,extra'),
    ).toThrow(/se esperaban 3/)
  })

  it('rechaza identificadores, etiquetas o categorías vacíos', () => {
    expect(() => readTaxonomy('category,canonical_id,skill\nLenguajes,,Python')).toThrow(
      /canonicalId/,
    )
    expect(() => readTaxonomy('category,canonical_id,skill\nLenguajes,python,')).toThrow(
      /label/,
    )
    expect(() => readTaxonomy('category,canonical_id,skill\n,python,Python')).toThrow(
      /category/,
    )
  })
})
