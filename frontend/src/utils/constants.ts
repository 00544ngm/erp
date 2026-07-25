/** 增值税税率（中国标准 VAT） */
export const TAX_RATE = 0.13
export const TAX_MULTIPLIER = 1 + TAX_RATE

/** 日期范围快捷选项 */
export function dateRangeShortcuts() {
  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  return [
    { text: '今天', value: [today, today] as [Date, Date] },
    {
      text: '本周',
      value: () => {
        const end = new Date(today)
        const start = new Date(today)
        start.setDate(start.getDate() - start.getDay() + 1)
        return [start, end] as [Date, Date]
      },
    },
    {
      text: '本月',
      value: [new Date(now.getFullYear(), now.getMonth(), 1), today] as [Date, Date],
    },
    {
      text: '本季度',
      value: () => {
        const q = Math.floor(now.getMonth() / 3) * 3
        return [new Date(now.getFullYear(), q, 1), today] as [Date, Date]
      },
    },
    { text: '本年', value: [new Date(now.getFullYear(), 0, 1), today] as [Date, Date] },
  ]
}
