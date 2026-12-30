// Phase 12 browser E2E tests (synthetic data only).
// Usage: node e2e/phase12.e2e.mjs
// Requires a running same-origin app (Nginx -> FastAPI) and seeded synthetic users.

import { chromium, request } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = process.env.E2E_BASE_URL || 'http://127.0.0.1:8088'
const SAMPLE_PDF = process.env.E2E_SAMPLE_PDF
const PATIENT_EMAIL = process.env.E2E_PATIENT_EMAIL || 'e2e.patient@test.com'
const DOCTOR_EMAIL = process.env.E2E_DOCTOR_EMAIL || 'e2e.doctor@test.com'
const PASSWORD = process.env.E2E_PASSWORD || 'password123'
const ARTIFACTS = path.resolve('e2e/artifacts')
fs.mkdirSync(ARTIFACTS, { recursive: true })

if (!SAMPLE_PDF || !fs.existsSync(SAMPLE_PDF)) {
  console.error('E2E_SAMPLE_PDF must point to a synthetic PDF fixture.')
  process.exit(2)
}

const results = []
let failed = 0
function check(name, condition, detail = '') {
  const pass = Boolean(condition)
  if (!pass) failed += 1
  results.push({ name, pass, detail })
  console.log(`${pass ? 'PASS' : 'FAIL'} ${name}${detail ? ` :: ${detail}` : ''}`)
}

function trackNetwork(page) {
  const urls = []
  const suspicious = []
  page.on('request', (req) => {
    const url = req.url()
    urls.push(url)
    const headers = JSON.stringify(req.headers())
    const body = req.postData() || ''
    for (const text of [url, headers, body]) {
      if (/AIza[0-9A-Za-z_-]{10,}/.test(text) || /GEMINI_API_KEY/i.test(text)) {
        suspicious.push(url)
      }
      if (/googleapis\.com|generativelanguage/i.test(text)) {
        suspicious.push(url)
      }
    }
  })
  return { urls, suspicious }
}

async function login(page, email) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
  await page.locator('input[type="email"]').fill(email)
  await page.locator('input[type="password"]').fill(PASSWORD)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await page.waitForURL(/\/(patient|doctor|admin)/, { timeout: 15000 })
}

async function getReportId(page, filename) {
  return page.evaluate(async (name) => {
    const r = await fetch('/api/v1/patients/me/reports', { credentials: 'include' })
    const data = await r.json()
    const item = data.items?.find((entry) => entry.original_filename === name)
    return item?.id || null
  }, filename)
}

async function main() {
  const browser = await chromium.launch({ headless: true })
  const uploadName = `synthetic-e2e-${Date.now()}.pdf`
  const pdfBuffer = fs.readFileSync(SAMPLE_PDF)
  let reportId = null
  let networkRef = null

  // ---------------- Patient workflow ----------------
  const patientCtx = await browser.newContext({
    viewport: { width: 1280, height: 900 },
  })
  const patientPage = await patientCtx.newPage()
  networkRef = trackNetwork(patientPage)
  const consoleErrors = []
  patientPage.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text())
  })

  await patientPage.goto(`${BASE}/`, { waitUntil: 'networkidle' })
  check('frontend loads through Nginx', (await patientPage.title()).length > 0)

  await login(patientPage, PATIENT_EMAIL)
  check('patient login succeeds through public origin', patientPage.url().includes('/patient'))
  const patientCookies = await patientCtx.cookies()
  const sessionCookie = patientCookies.find((c) => c.name === 'session_token')
  const csrfCookie = patientCookies.find((c) => c.name === 'csrf_token')
  check(
    'session cookie is HttpOnly and SameSite=Lax',
    Boolean(sessionCookie?.httpOnly && sessionCookie?.sameSite === 'Lax'),
  )
  check(
    'CSRF cookie is readable and paired with session',
    Boolean(csrfCookie && !csrfCookie.httpOnly),
  )

  await patientPage.goto(`${BASE}/patient/reports`, { waitUntil: 'networkidle' })
  await patientPage.getByRole('heading', { name: 'Medical Reports' }).waitFor()
  await patientPage.setInputFiles('input[type=file]', {
    name: uploadName,
    mimeType: 'application/pdf',
    buffer: pdfBuffer,
  })
  await patientPage
    .locator('button')
    .filter({ hasText: /^Upload$/ })
    .click()
  await patientPage.getByText(uploadName).first().waitFor({ timeout: 15000 })
  check('authenticated report upload succeeds through Nginx', true)

  await patientPage
    .locator('tr', { hasText: uploadName })
    .first()
    .getByRole('button', { name: 'AI understanding' })
    .click()
  await patientPage.getByText('AI report understanding').waitFor({ timeout: 15000 })
  await patientPage.getByText('Machine-extracted text — may contain OCR errors.').waitFor()
  const panelText = await patientPage.locator('body').innerText()
  check('extraction status is shown', panelText.includes('Extraction status: text_extracted'))
  check('extracted text display contains source text', panelText.includes('Hemoglobin'))
  check(
    'original file text is labelled as machine-extracted',
    panelText.includes('Extracted facts (source text)'),
  )

  await patientPage.getByRole('button', { name: 'Agree to AI processing' }).click()
  await patientPage.getByText('Consent given').waitFor({ timeout: 15000 })
  check('patient grants explicit AI consent', true)

  await patientPage.getByRole('button', { name: 'Request AI explanation' }).click()
  await patientPage
    .getByText('SIMULATED AI RESULT — NOT GENERATED BY GEMINI.')
    .first()
    .waitFor({ timeout: 20000 })
  check('simulated AI result is explicitly labelled', true)
  const resultText = await patientPage.locator('body').innerText()
  check(
    'AI result shows separated sections',
    resultText.includes('AI-generated explanation') &&
      resultText.includes('Extracted facts (source text)'),
  )
  check(
    'AI safety disclaimer is displayed',
    resultText.includes(
      'AI-generated explanation — not a diagnosis or substitute for professional medical advice.',
    ),
  )
  check('analysis history is displayed', resultText.includes('Analysis history'))

  reportId = await getReportId(patientPage, uploadName)
  check('report id is available for security checks', Boolean(reportId))

  await patientPage.screenshot({
    path: path.join(ARTIFACTS, 'patient-ai-desktop.png'),
    fullPage: true,
  })
  await patientPage.setViewportSize({ width: 390, height: 844 })
  await patientPage.waitForTimeout(300)
  await patientPage.screenshot({
    path: path.join(ARTIFACTS, 'patient-ai-mobile.png'),
    fullPage: true,
  })
  await patientPage.setViewportSize({ width: 1280, height: 900 })

  // Consent withdrawal
  await patientPage.getByRole('button', { name: 'Withdraw AI consent' }).click()
  await patientPage.getByText('Consent withdrawn').first().waitFor({ timeout: 15000 })
  check('patient withdraws AI consent', true)
  const requestButton = patientPage.getByRole('button', { name: 'Request AI explanation' })
  check('analysis request is disabled after withdrawal', await requestButton.isDisabled())

  const analyzeAfterWithdraw = await patientPage.evaluate(async (rid) => {
    const match = document.cookie.match(/(?:^|; )csrf_token=([^;]*)/)
    const csrf = match ? decodeURIComponent(match[1]) : ''
    const r = await fetch(`/api/v1/reports/${rid}/ai/analyze`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf },
      body: '{}',
    })
    const body = await r.json().catch(() => ({}))
    return { status: r.status, code: body?.detail?.code }
  }, reportId)
  check(
    'subsequent analysis is rejected after withdrawal',
    analyzeAfterWithdraw.status === 409 && analyzeAfterWithdraw.code === 'consent_withdrawn',
    JSON.stringify(analyzeAfterWithdraw),
  )

  // ---------------- Doctor workflow ----------------
  const doctorCtx = await browser.newContext({
    viewport: { width: 1280, height: 900 },
  })
  const doctorPage = await doctorCtx.newPage()
  const doctorNetwork = trackNetwork(doctorPage)
  await login(doctorPage, DOCTOR_EMAIL)
  await doctorPage.goto(`${BASE}/doctor/reports`, { waitUntil: 'networkidle' })
  await doctorPage.getByText(uploadName).first().waitFor({ timeout: 15000 })
  check('verified assigned doctor sees assigned patient report', true)
  await doctorPage
    .locator('tr', { hasText: uploadName })
    .first()
    .getByRole('button', { name: 'AI understanding' })
    .click()
  await doctorPage.getByText('AI report understanding').waitFor({ timeout: 15000 })
  const doctorText = await doctorPage.locator('body').innerText()
  check(
    'doctor sees source extraction and AI explanation separately',
    doctorText.includes('Extracted facts (source text)') &&
      doctorText.includes('AI-generated explanation'),
  )
  check(
    'doctor sees read-only AI explanation',
    !doctorText.includes('Withdraw AI consent') && !doctorText.includes('Agree to AI processing'),
  )
  check(
    'doctor does not get analysis request control',
    (await doctorPage.getByRole('button', { name: 'Request AI explanation' }).count()) === 0,
  )
  check(
    'AI explanation is labelled as simulated, not real Gemini',
    doctorText.includes('SIMULATED AI RESULT — NOT GENERATED BY GEMINI.'),
  )

  await doctorPage.screenshot({
    path: path.join(ARTIFACTS, 'doctor-ai-desktop.png'),
    fullPage: true,
  })
  await doctorPage.setViewportSize({ width: 390, height: 844 })
  await doctorPage.waitForTimeout(300)
  await doctorPage.screenshot({
    path: path.join(ARTIFACTS, 'doctor-ai-mobile.png'),
    fullPage: true,
  })

  // ---------------- Security workflow ----------------
  const anon = await request.newContext({ baseURL: BASE })
  const anonProcessing = await anon.get(`/api/v1/reports/${reportId}/processing`)
  const anonAnalysis = await anon.get(`/api/v1/reports/${reportId}/ai/analysis`)
  check(
    'unauthenticated API access is rejected',
    anonProcessing.status() === 401 && anonAnalysis.status() === 401,
  )

  // Cross-patient: register a second patient through the same origin and try to read the first report.
  const otherCtx = await request.newContext({ baseURL: BASE })
  const registerOther = await otherCtx.post('/api/v1/auth/register', {
    data: {
      email: `e2e.other.${Date.now()}@test.com`,
      password: PASSWORD,
      role: 'patient',
      full_name: 'Other Synthetic Patient',
    },
  })
  const otherProcessing = await otherCtx.get(`/api/v1/reports/${reportId}/processing`)
  const otherAnalysis = await otherCtx.get(`/api/v1/reports/${reportId}/ai/analysis`)
  check(
    'cross-patient access is rejected',
    registerOther.status() === 201 &&
      otherProcessing.status() === 403 &&
      otherAnalysis.status() === 403,
  )

  // CSRF: post without the header is rejected; with cookie+header works.
  const csrfCtx = await request.newContext({ baseURL: BASE })
  const csrfLogin = await csrfCtx.post('/api/v1/auth/login', {
    data: { email: PATIENT_EMAIL, password: PASSWORD },
  })
  const noCsrf = await csrfCtx.post(`/api/v1/reports/${reportId}/ai/consent`, {
    data: { agree: true },
  })
  const csrfState = await csrfCtx.storageState()
  const csrfToken = csrfState.cookies.find((c) => c.name === 'csrf_token')?.value || ''
  const withCsrf = await csrfCtx.post(`/api/v1/reports/${reportId}/ai/consent`, {
    data: { agree: true },
    headers: { 'X-CSRF-Token': csrfToken },
  })
  check(
    'CSRF-protected operations reject missing token and accept valid token',
    csrfLogin.status() === 200 && noCsrf.status() === 403 && withCsrf.status() === 201,
    `${noCsrf.status()}/${withCsrf.status()}`,
  )

  // No API key or direct provider call in browser traffic or storage.
  const allSuspicious = [...networkRef.suspicious, ...doctorNetwork.suspicious]
  const browserStorage = await patientPage.evaluate(() =>
    JSON.stringify({ ...localStorage, ...sessionStorage }),
  )
  const providerUrlSeen = [...networkRef.urls, ...doctorNetwork.urls].some((url) =>
    /googleapis\.com|generativelanguage|gemini/i.test(url),
  )
  check(
    'no API key or direct Gemini call appears in browser requests or storage',
    allSuspicious.length === 0 && !providerUrlSeen && !/AIza|GEMINI_API_KEY/.test(browserStorage),
  )
  check(
    'simulated result is never presented as a real Gemini result',
    !/generated by gemini(?!\.)/i.test(await patientPage.locator('body').innerText()),
  )

  await browser.close()
  fs.writeFileSync(
    path.join(ARTIFACTS, 'results.json'),
    JSON.stringify({ base: BASE, results, consoleErrors }, null, 2),
  )
  console.log(`\n${results.length - failed}/${results.length} browser checks passed.`)
  if (failed > 0) process.exit(1)
}

main().catch((err) => {
  console.error('E2E run failed:', err)
  process.exit(1)
})
