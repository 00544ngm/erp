interface Column {
  label: string
  field: string
  formatter?: (val: any, row: any) => string | number
}

function formatCell(val: unknown): string {
  if (val === null || val === undefined) return ''
  const s = String(val)
  if (s.includes(',') || s.includes('"') || s.includes('\n') || s.includes('\r')) {
    return `"${s.replace(/"/g, '""')}"`
  }
  return s
}

function _exportCsv(data: Record<string, unknown>[], columns: Column[], filename: string) {
  const BOM = '﻿'
  const header = columns.map((c) => formatCell(c.label)).join(',')
  const rows = data.map((row) =>
    columns
      .map((c) => {
        const fmt = c.formatter || ((v: unknown) => v)
        return formatCell(fmt(row[c.field], row))
      })
      .join(','),
  )
  const csv = BOM + header + '\n' + rows.join('\n')

  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${filename}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

/** 导出 CSV 文件 */
export const exportToCsv = _exportCsv

/** @deprecated 请使用 exportToCsv */
export const exportToExcel = _exportCsv
