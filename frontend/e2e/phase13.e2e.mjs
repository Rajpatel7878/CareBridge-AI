// Phase 13 browser verification and visual capture (synthetic data only).
// Usage: node e2e/phase13.e2e.mjs
// Requires backend on 127.0.0.1:8000 and Vite dev server on 127.0.0.1:5173.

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

async function main() {
  const browser = await chromium.launch({ headless: true })
  const errors = []

  // ---------------- Admin view ----------------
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
  await login(adminPage, 'ui.admin@test.com')
  check('admin login reaches admin area', adminPage.url().includes('/admin'))

  await adminPage.goto(`${BASE}/admin/operational-priorities`, {
    waitUntil: 'networkidle',
  })
  await adminPage
    .getByRole('heading', { name: 'Operational priority queue' })
    .waitFor({ timeout: 15000 })
  const adminText = await adminPage.locator('body').innerText()
  check(
    'admin page shows operational-only notice',
    adminText.includes('Operational coordination only') &&
      adminText.includes('not clinical decision support'),
  )
  check(
    'admin page shows synthetic patient and urgent priority',
    adminText.includes('Synthetic Priority Patient') &&
      adminText.includes('Urgent operational attention'),
  )
  check(
    'admin page shows reasons',
    adminText.includes(
      'Medical report has been awaiting doctor review beyond the configured operational SLA.',
    ),
  )
  check(
    'admin page shows summary cards',
    /pending report reviews/i.test(adminText) && /coordination backlog/i.test(adminText),
  )

  await adminPage.screenshot({
    path: path.join(ARTIFACTS, 'phase13-admin-desktop.png'),
    fullPage: true,
  })
  const adminDesktopOverflow = await adminPage.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth,
  )
  check('admin desktop has no page-level horizontal overflow', !adminDesktopOverflow)

  await adminPage.setViewportSize({ width: 390, height: 844 })
  await adminPage.waitForTimeout(300)
  await adminPage.screenshot({
    path: path.join(ARTIFACTS, 'phase13-admin-mobile.png'),
    fullPage: true,
  })
  const adminMobileOverflow = await adminPage.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth,
  )
  check('admin mobile has no page-level horizontal overflow', !adminMobileOverflow)

  await adminPage.setViewportSize({ width: 1280, height: 900 })
  await adminPage.getByRole('button', { name: 'View details' }).first().click()
  await adminPage.getByRole('heading', { name: 'Assessment detail' }).waitFor({ timeout: 10000 })
  await adminPage
    .getByRole('heading', { name: 'Assessment history and audit trail' })
    .waitFor({ timeout: 10000 })
  const detailText = await adminPage.locator('body').innerText()
  check(
    'admin detail shows reasons, rule id and audit trail',
    detailText.includes('OPR-002') &&
      detailText.includes('carebridge-operational-priority-SYSTEM') &&
      detailText.includes('operational_priority.assessed'),
  )

  // Override reason is mandatory.
  await adminPage.getByRole('button', { name: 'Save override' }).click()
  await adminPage.getByText('An override reason is required').waitFor({ timeout: 5000 })
  check('override form blocks empty reason', true)

  await adminPage.getByLabel('Override reason').fill('Synthetic operational scheduling adjustment')
  await adminPage.getByLabel('New priority level').selectOption('low')
  await adminPage.getByRole('button', { name: 'Save override' }).click()
  await adminPage.getByText('Priority overridden').waitFor({ timeout: 10000 })
  await adminPage.waitForTimeout(800)
  const afterOverrideText = await adminPage.locator('body').innerText()
  check(
    'admin override succeeds and shows history',
    afterOverrideText.includes('Priority overridden') &&
      afterOverrideText.includes('Low operational attention') &&
      afterOverrideText.includes('operational_priority.overridden'),
  )
  await adminPage.screenshot({
    path: path.join(ARTIFACTS, 'phase13-admin-detail-desktop.png'),
    fullPage: true,
  })

  // ---------------- Doctor view ----------------
  const doctorCtx = await browser.newContext({
    viewport: { width: 1280, height: 900 },
  })
  const doctorPage = await doctorCtx.newPage()
  doctorPage.on('console', (msg) => {
    if (msg.type() === 'error' && !msg.text().includes('Failed to load resource')) {
      errors.push(`doctor: ${msg.text()}`)
    }
  })
  doctorPage.on('pageerror', (err) => errors.push(`doctor pageerror: ${err.message}`))
  await login(doctorPage, 'ui.doctor@test.com')
  check('doctor login reaches doctor area', doctorPage.url().includes('/doctor'))

  await doctorPage.goto(`${BASE}/doctor/priorities`, {
    waitUntil: 'networkidle',
  })
  await doctorPage
    .getByRole('heading', {
      name: "My assigned patients' operational priorities",
    })
    .waitFor({ timeout: 15000 })
  const doctorText = await doctorPage.locator('body').innerText()
  check(
    'doctor page shows assigned patient and priority',
    doctorText.includes('Synthetic Priority Patient') &&
      doctorText.includes('Low operational attention'),
  )
  check(
    'doctor page shows reasons and operational-only notice',
    doctorText.includes(
      'Administrative override to Low operational attention: Synthetic operational scheduling adjustment',
    ) && doctorText.includes('Operational coordination only'),
  )
  check(
    'doctor page has no override or recalculate controls',
    !doctorText.includes('Override priority') && !doctorText.includes('Recalculate priorities'),
  )
  await doctorPage.screenshot({
    path: path.join(ARTIFACTS, 'phase13-doctor-desktop.png'),
    fullPage: true,
  })
  const doctorDesktopOverflow = await doctorPage.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth,
  )
  check('doctor desktop has no page-level horizontal overflow', !doctorDesktopOverflow)

  await doctorPage.setViewportSize({ width: 390, height: 844 })
  await doctorPage.waitForTimeout(300)
  await doctorPage.screenshot({
    path: path.join(ARTIFACTS, 'phase13-doctor-mobile.png'),
    fullPage: true,
  })
  const doctorMobileOverflow = await doctorPage.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth,
  )
  check('doctor mobile has no page-level horizontal overflow', !doctorMobileOverflow)

  // ---------------- Direct API scope checks ----------------
  const adminApi = await adminPage.evaluate(async () => {
    const r = await fetch('/api/v1/admin/operational-priorities')
    return { status: r.status, body: await r.json() }
  })
  check(
    'admin API returns not_clinical and disclaimer',
    adminApi.status === 200 &&
      adminApi.body.not_clinical === true &&
      String(adminApi.body.disclaimer).includes('not clinical decision support'),
  )
  const doctorAdminApi = await doctorPage.evaluate(async () => {
    const r = await fetch('/api/v1/admin/operational-priorities')
    return r.status
  })
  check('doctor cannot access admin priority API', doctorAdminApi === 403)

  await browser.close()
  fs.writeFileSync(
    path.join(ARTIFACTS, 'phase13-results.json'),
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
