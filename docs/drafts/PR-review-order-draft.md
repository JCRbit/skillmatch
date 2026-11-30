# Draft — PR review order (Juan)

> Borrador para comentar en PRs / canal del equipo. Objetivo: reducir carga de revisión.

## Orden sugerido
1. **#128 R-06 README** — docs, independiente, CI verde.
2. **#132 S-08 dataset v2** — datos/tests, independiente, CI verde.
3. **#127 S-05 seed CLI** — cambios de review ya atendidos, CI verde; revisar fix de rol incompatible + regresión.
4. **#129 S-06 proyectos/evidencias** — base para #130; cambios de review atendidos, CI verde.
5. **#130 S-07 review de evidencias** — revisar después de #129; cambios de review atendidos, CI verde.

## Notas
- #129 y #130 están apiladas (130 base = 129). Conviene aprobar/mergear #129 antes.
- Todos tienen CI verde al momento de preparar este borrador; verificar checks antes de merge.
- #127/#129/#130 ya tienen respuesta a comentarios de JCRbit y re-review solicitado.
