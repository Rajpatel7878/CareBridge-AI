// Phase 15 end-to-end browser verification and complete workflow coverage (synthetic data only).
// Synthetic data only. Requires backend on 127.0.0.1:8000 and Vite dev server
// on 127.0.0.1:5173. Usage: node e2e/phase14.e2e.mjs

import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = process.env.E2E_BASE_URL || 'http://127.0.0.1:5173'
const PASSWORD = process.env.E2E_PASSWORD || 'password123'
const ARTIFACTS = path.resolve('e2e/artifacts')
fs.mkdirSync(ARTIFACTS, { recursive: true })

const results = []
let failed = 0
function check(name, condition, detail = '') {
  const pass = Boolean(condition)
  if (!pass) failed += 1
  results.push({ name, pass, detail })
  console.log(`${pass ? 'PASS' : 'FAIL'} ${name}${detail ? ` :: ${detail}` : ''}`)
}

async function login(page, email) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
  await page.locator('input[type="email"]').fill(email)
  await page.locator('input[type="password"]').fill(PASSWORD)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await page.waitForURL(/\/(patient|doctor|admin)/, { timeout: 15000 })
}

async function hasOverflow(page) {
  return page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)
}

async function main() {
  const browser = await chromium.launch({ headless: true })
  const errors = []

  const adminCtx = await browser.newContext({
    viewport: { width: 1280, height: 900 },
  })
  const adminPage = await adminCtx.newPage()
  adminPage.on('console', (msg) => {
    if (msg.type() === 'error' && !msg.text().includes('Failed to load resource')) {
      errors.push(`admin: ${msg.text()}`)
    }
  })
  adminPage.on('pageerror', (err) => errors.push(`admin pageerror: ${err.message}`))
  await login(adminPage, 'ui.ph.admin@test.com')
  check('admin login reaches admin area', adminPage.url().includes('/admin'))
  const populationLink = adminPage.getByRole('link', { name: 'Population Health' })
  await populationLink.waitFor({ timeout: 10000 })
  check('admin sidebar includes Population Health navigation', (await populationLink.count()) === 1)

  await populationLink.click()
  await adminPage.waitForURL(/\/admin\/population-health/, { timeout: 10000 })
  await adminPage
    .getByRole('heading', { name: 'Population Health Intelligence' })
    .waitFor({ timeout: 15000 })
  await adminPage.getByText(/Showing \d{4}-\d{2}-\d{2} to \d{4}-\d{2}-\d{2}/).waitFor({
    timeout: 15000,
  })
  check(
    'admin Population Health page opens from sidebar',
    adminPage.url().includes('/admin/population-health'),
  )

  const bodyText = await adminPage.locator('body').innerText()
  check(
    'administrative-only notice is visible',
    bodyText.includes('Administrative and service-planning analytics only') &&
      bodyText.includes('do not show clinical outcomes'),
  )
  check(
    'core dashboard sections render',
    bodyText.includes('Patient coverage') &&
      bodyText.includes('Report workflow') &&
      bodyText.includes('Workflow distribution') &&
      bodyText.includes('Referral and appointment insights') &&
      bodyText.includes('Operational priority and workload') &&
      bodyText.includes('Activity trends'),
  )
  check(
    'breakdowns are shown as unavailable with minimum group size',
    bodyText.includes('Breakdowns not available') &&
      bodyText.includes('Minimum group size for any future breakdown: 5') &&
      bodyText.includes('Free-text') === false,
  )

  async function metricValue(label) {
    return adminPage
      .locator('p', { hasText: new RegExp(`^${label}$`) })
      .first()
      .locator('xpath=..')
      .locator('p')
      .nth(1)
      .innerText()
  }
  check(
    'total registered patients card shows real aggregate',
    (await metricValue('Total registered patients')) === '2',
  )
  check(
    'verified doctors card shows real aggregate',
    (await metricValue('Verified doctors')) === '1',
  )
  check(
    'reports awaiting review card shows real aggregate',
    (await metricValue('Reports awaiting review')) === '1',
  )
  check(
    'reports reviewed card shows real aggregate',
    (await metricValue('Reports reviewed')) === '1',
  )
  check(
    'overdue follow-ups card shows real aggregate',
    (await metricValue('Overdue follow-ups')) === '1',
  )
  check(
    'completed referrals card shows real aggregate',
    (await metricValue('Completed referrals')) === '1',
  )
  check(
    'completed appointments card shows real aggregate',
    (await metricValue('Completed appointments')) === '1',
  )
  check(
    'patient report engagement rate shows 100.0%',
    (await metricValue('Patient report engagement rate')) === '100.0%',
  )

  const summaryApi = await adminPage.evaluate(async () => {
    const r = await fetch('/api/v1/admin/population-health/summary')
    return { status: r.status, text: await r.text() }
  })
  const summaryBody = JSON.parse(summaryApi.text)
  check(
    'summary API returns exact seeded metrics and not_clinical',
    summaryApi.status === 200 &&
      summaryBody.not_clinical === true &&
      summaryBody.patients.total === 2 &&
      summaryBody.patients.active === 1 &&
      summaryBody.patients.inactive === 1 &&
      summaryBody.patients.assigned === 1 &&
      summaryBody.patients.unassigned === 1 &&
      summaryBody.doctors.verified === 1 &&
      summaryBody.reports.total === 2 &&
      summaryBody.reports.pending_review === 1 &&
      summaryBody.reports.reviewed === 1 &&
      summaryBody.referrals.completed === 1 &&
      summaryBody.appointments.completed === 1 &&
      summaryBody.follow_ups.overdue === 1 &&
      summaryBody.operational_priority.by_priority.high === 1,
  )

  const chartCard = adminPage
    .locator('section')
    .filter({
      has: adminPage.getByRole('heading', { name: 'Patient registrations and referrals' }),
    })
    .first()
  const chartTextBefore = await chartCard.innerText()
  check('default 30-day chart shows seeded totals', chartTextBefore.includes('(Total: 2)'))

  const trend30 = await adminPage.evaluate(async () => {
    const r = await fetch('/api/v1/admin/population-health/trends?range=30d')
    return { status: r.status, body: await r.json() }
  })
  check(
    '30-day trend API totals match seeded history',
    trend30.status === 200 &&
      trend30.body.totals.patient_registrations === 2 &&
      trend30.body.totals.report_uploads === 2 &&
      trend30.body.totals.referral_created === 2 &&
      trend30.body.totals.operational_workload === 7,
  )

  const rangeSelect = adminPage.getByLabel('Date range')
  const trend7ResponsePromise = adminPage.waitForResponse(
    (res) =>
      res.url().includes('/api/v1/admin/population-health/trends?range=7d') && res.status() === 200,
    { timeout: 15000 },
  )
  await rangeSelect.selectOption('7d')
  const trend7Response = await trend7ResponsePromise
  const trend7Body = await trend7Response.json()
  await adminPage.getByText(/Daily counts/).waitFor({ timeout: 10000 })
  await adminPage.waitForTimeout(400)
  const chartTextAfter = await chartCard.innerText()
  check(
    'changing date range to 7 days updates trend API and chart totals',
    trend7Body.totals.patient_registrations === 1 &&
      trend7Body.totals.report_uploads === 1 &&
      trend7Body.totals.referral_created === 1 &&
      trend7Body.totals.operational_workload === 5 &&
      chartTextBefore !== chartTextAfter &&
      chartTextAfter.includes('(Total: 1)'),
    `before=${chartTextBefore.replace(/\n/g, ' | ')} after=${chartTextAfter.replace(/\n/g, ' | ')}`,
  )

  check(
    'dashboard and summary API contain no patient-level or clinical data',
    !bodyText.includes('Synthetic PH Patient') &&
      !bodyText.includes('ui.ph.') &&
      !bodyText.includes('9000000001') &&
      !bodyText.includes('Synthetic Secret Address') &&
      !bodyText.includes('Synthetic secret clinical note') &&
      !bodyText.includes('Synthetic secret referral reason') &&
      !bodyText.includes('Synthetic secret appointment title') &&
      !bodyText.includes('Synthetic secret follow-up') &&
      !bodyText.includes('Synthetic secret priority explanation') &&
      !summaryApi.text.includes('ui.ph.') &&
      !summaryApi.text.includes('Synthetic PH Patient') &&
      !summaryApi.text.includes('patient_id'),
  )

  await adminPage.screenshot({
    path: path.join(ARTIFACTS, 'phase14-admin-desktop-en.png'),
    fullPage: true,
  })
  check('English desktop has no page-level horizontal overflow', !(await hasOverflow(adminPage)))

  await adminPage.setViewportSize({ width: 390, height: 844 })
  await adminPage.waitForTimeout(300)
  await adminPage.screenshot({
    path: path.join(ARTIFACTS, 'phase14-admin-mobile-en.png'),
    fullPage: true,
  })
  check('English mobile has no page-level horizontal overflow', !(await hasOverflow(adminPage)))

  await adminPage.setViewportSize({ width: 1280, height: 900 })
  await adminPage.getByLabel('Switch language').selectOption('hi')
  await adminPage
    .getByRole('heading', { name: 'जनसंख्या स्वास्थ्य बुद्धिमत्ता' })
    .waitFor({ timeout: 10000 })
  await adminPage.getByText('कुल पंजीकृत मरीज़').first().waitFor({ timeout: 15000 })
  const hindiText = await adminPage.locator('body').innerText()
  check(
    'Hindi labels render on the dashboard',
    hindiText.includes('तिथि सीमा') &&
      hindiText.includes('कार्यप्रवाह वितरण') &&
      hindiText.includes('विभाजन उपलब्ध नहीं') &&
      !hindiText.includes('Population Health Intelligence'),
  )
  await adminPage.screenshot({
    path: path.join(ARTIFACTS, 'phase14-admin-desktop-hi.png'),
    fullPage: true,
  })
  check('Hindi desktop has no page-level horizontal overflow', !(await hasOverflow(adminPage)))

  await adminPage.setViewportSize({ width: 390, height: 844 })
  await adminPage.waitForTimeout(300)
  await adminPage.screenshot({
    path: path.join(ARTIFACTS, 'phase14-admin-mobile-hi.png'),
    fullPage: true,
  })
  check('Hindi mobile has no page-level horizontal overflow', !(await hasOverflow(adminPage)))

  // ---------------- Doctor access denied ----------------
  const doctorCtx = await browser.newContext({ viewport: { width: 1280, height: 900 } })
  const doctorPage = await doctorCtx.newPage()
  doctorPage.on('pageerror', (err) => errors.push(`doctor pageerror: ${err.message}`))
  await login(doctorPage, 'ui.ph.doctor@test.com')
  check('doctor login reaches doctor area', doctorPage.url().includes('/doctor'))
  await doctorPage.goto(`${BASE}/admin/population-health`, { waitUntil: 'networkidle' })
  await doctorPage.waitForURL(/\/doctor/, { timeout: 10000 })
  const doctorText = await doctorPage.locator('body').innerText()
  const doctorApi = await doctorPage.evaluate(async () => {
    const r = await fetch('/api/v1/admin/population-health/summary')
    return r.status
  })
  check(
    'doctor cannot access population health UI route or API',
    doctorPage.url().includes('/doctor') &&
      !doctorText.includes('Population Health Intelligence') &&
      doctorApi === 403,
    `url=${doctorPage.url()} api=${doctorApi}`,
  )

  // ---------------- Patient access denied ----------------
  const patientCtx = await browser.newContext({ viewport: { width: 1280, height: 900 } })
  const patientPage = await patientCtx.newPage()
  patientPage.on('pageerror', (err) => errors.push(`patient pageerror: ${err.message}`))
  await login(patientPage, 'ui.ph.patient@test.com')
  check('patient login reaches patient area', patientPage.url().includes('/patient'))
  await patientPage.goto(`${BASE}/admin/population-health`, { waitUntil: 'networkidle' })
  await patientPage.waitForURL(/\/patient/, { timeout: 10000 })
  const patientText = await patientPage.locator('body').innerText()
  const patientApi = await patientPage.evaluate(async () => {
    const r = await fetch('/api/v1/admin/population-health/summary')
    return r.status
  })
  check(
    'patient cannot access population health UI route or API',
    patientPage.url().includes('/patient') &&
      !patientText.includes('Population Health Intelligence') &&
      patientApi === 403,
    `url=${patientPage.url()} api=${patientApi}`,
  )

  await browser.close()
  fs.writeFileSync(
    path.join(ARTIFACTS, 'phase14-results.json'),
    JSON.stringify({ base: BASE, results, consoleErrors: errors }, null, 2),
  )
  console.log(`\n${results.length - failed}/${results.length} browser checks passed.`)
  if (errors.length) console.log('Console errors:', errors)
  if (failed > 0 || errors.length > 0) process.exit(1)
}

main().catch((err) => {
  console.error('E2E run failed:', err)
  process.exit(1)
})
