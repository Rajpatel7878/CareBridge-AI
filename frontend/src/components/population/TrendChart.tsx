import { useTranslation } from 'react-i18next'

export interface TrendBucket {
  key: string
  label: string
  start: string
  end: string
}

export interface TrendSeries {
  key: string
  label: string
  values: number[]
  color: string
}

interface TrendChartProps {
  title: string
  description: string
  buckets: TrendBucket[]
  series: TrendSeries[]
}

export function TrendChart({ title, description, buckets, series }: TrendChartProps) {
  const { t } = useTranslation()
  const width = 640
  const height = 220
  const padding = { top: 16, right: 16, bottom: 36, left: 40 }
  const plotWidth = width - padding.left - padding.right
  const plotHeight = height - padding.top - padding.bottom
  const allValues = series.flatMap((s) => s.values)
  const maxValue = Math.max(1, ...allValues)
  const hasData = allValues.some((value) => value > 0)
  const count = buckets.length

  const xFor = (index: number) =>
    count <= 1 ? padding.left + plotWidth / 2 : padding.left + (index / (count - 1)) * plotWidth
  const yFor = (value: number) => padding.top + (1 - value / maxValue) * plotHeight
  const labelIndexes = Array.from(new Set([0, Math.floor((count - 1) / 2), count - 1])).filter(
    (index) => index >= 0 && index < count,
  )

  return (
    <div className="min-w-0">
      <p className="mb-2 text-xs text-[var(--cb-text-muted)]">{description}</p>
      <ul className="mb-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-[var(--cb-text)]">
        {series.map((item) => (
          <li key={item.key} className="flex items-center gap-2">
            <span
              className="inline-block h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: item.color }}
              aria-hidden="true"
            />
            <span>{item.label}</span>
            <span className="text-[var(--cb-text-muted)]">
              ({t('population.charts.total')}: {item.values.reduce((sum, value) => sum + value, 0)})
            </span>
          </li>
        ))}
      </ul>
      {!hasData || count === 0 ? (
        <p className="rounded border border-dashed border-[var(--cb-border)] px-4 py-8 text-center text-sm text-[var(--cb-text-muted)]">
          {t('population.charts.empty')}
        </p>
      ) : (
        <>
          <figure className="m-0 min-w-0">
            <div
              role="img"
              aria-label={t('population.charts.chartAria', { title, description })}
              className="w-full min-w-0"
            >
              <svg
                viewBox={`0 0 ${width} ${height}`}
                className="h-auto w-full overflow-visible"
                role="presentation"
              >
                {[0, 0.5, 1].map((fraction) => {
                  const y = padding.top + fraction * plotHeight
                  const value = Math.round(maxValue * (1 - fraction))
                  return (
                    <g key={fraction}>
                      <line
                        x1={padding.left}
                        y1={y}
                        x2={width - padding.right}
                        y2={y}
                        stroke="var(--cb-border)"
                        strokeDasharray="3 3"
                      />
                      <text
                        x={padding.left - 6}
                        y={y + 4}
                        textAnchor="end"
                        fontSize="10"
                        fill="var(--cb-text-muted)"
                      >
                        {value}
                      </text>
                    </g>
                  )
                })}
                {labelIndexes.map((index) => (
                  <text
                    key={`x-${index}`}
                    x={xFor(index)}
                    y={height - 10}
                    textAnchor={index === 0 ? 'start' : index === count - 1 ? 'end' : 'middle'}
                    fontSize="10"
                    fill="var(--cb-text-muted)"
                  >
                    {buckets[index]?.label}
                  </text>
                ))}
                {series.map((item) => {
                  const points = item.values.map((value, index) => `${xFor(index)},${yFor(value)}`)
                  return (
                    <g key={item.key}>
                      <polyline
                        fill="none"
                        stroke={item.color}
                        strokeWidth="2"
                        points={points.join(' ')}
                      />
                      {item.values.map((value, index) => (
                        <circle
                          key={`${item.key}-${index}`}
                          cx={xFor(index)}
                          cy={yFor(value)}
                          r={count > 45 ? 1.5 : 2.5}
                          fill={item.color}
                        >
                          <title>
                            {`${item.label}: ${value} (${buckets[index]?.label ?? ''})`}
                          </title>
                        </circle>
                      ))}
                    </g>
                  )
                })}
              </svg>
            </div>
            <figcaption className="sr-only">{title}</figcaption>
          </figure>
          <div className="sr-only">
            <table>
              <caption>{title}</caption>
              <thead>
                <tr>
                  <th scope="col">{t('population.charts.bucket')}</th>
                  {series.map((item) => (
                    <th scope="col" key={item.key}>
                      {item.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {buckets.map((bucket, index) => (
                  <tr key={bucket.key}>
                    <th scope="row">{bucket.label}</th>
                    {series.map((item) => (
                      <td key={item.key}>{item.values[index] ?? 0}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}

export default TrendChart
