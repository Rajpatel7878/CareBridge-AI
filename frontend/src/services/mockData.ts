import type {
  DemoPatient,
  DemoReport,
  DemoAppointment,
  DemoReferral,
  DemoFollowUp,
  DemoNotification,
  DemoAuditEvent,
  DemoUser,
} from '../types'

export const mockPatients: DemoPatient[] = [
  {
    id: 'P-1023',
    displayName: 'Synthetic Patient A',
    assignmentStatus: 'active',
    latestReportStatus: 'reviewed',
    lastActivity: '2026-12-10',
  },
  {
    id: 'P-1045',
    displayName: 'Synthetic Patient B',
    assignmentStatus: 'active',
    latestReportStatus: 'awaitingReview',
    lastActivity: '2026-12-09',
  },
]

export const mockReports: DemoReport[] = [
  {
    id: 'R-001',
    name: 'Q4 Lab Results',
    uploadDate: '2026-12-01',
    processingStatus: 'reviewed',
    doctorReviewStatus: 'completed',
    consentStatus: 'given',
  },
  {
    id: 'R-002',
    name: 'MRI Results',
    uploadDate: '2026-12-05',
    processingStatus: 'awaitingReview',
    doctorReviewStatus: 'pending',
    consentStatus: 'given',
  },
]

export const mockAppointments: DemoAppointment[] = [
  {
    id: 'A-001',
    date: '2026-12-20',
    time: '10:00',
    doctor: 'Dr. Synthetic Smith',
    status: 'scheduled',
    details: 'Follow-up review',
  },
]

export const mockReferrals: DemoReferral[] = [
  {
    id: 'RF-001',
    status: 'open',
    assignedProfessional: 'Dr. Synthetic Smith',
    summary: 'Cardiology referral (synthetic)',
  },
]

export const mockFollowUps: DemoFollowUp[] = [
  { id: 'F-001', date: '2026-12-22', status: 'pending', summary: 'Lab review follow-up' },
]

export const mockNotifications: DemoNotification[] = [
  {
    id: 'N-001',
    title: 'Report processed',
    message: 'Your synthetic report has been processed.',
    timestamp: '1 hour ago',
    read: false,
  },
]

export const mockAuditEvents: DemoAuditEvent[] = [
  {
    id: 'E-001',
    eventType: 'login',
    actorRole: 'patient',
    timestamp: '2026-12-10 10:00',
    targetCategory: 'auth',
    actionSummary: 'Patient login',
  },
]

export const mockUsers: DemoUser[] = [
  {
    id: 'U-001',
    name: 'Synthetic Patient A',
    email: 'p1@example.com',
    role: 'patient',
    accountStatus: 'active',
  },
  {
    id: 'U-002',
    name: 'Dr. Synthetic Smith',
    email: 'd1@example.com',
    role: 'doctor',
    accountStatus: 'active',
    verificationStatus: 'verified',
  },
]
