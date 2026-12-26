export type Role = 'patient' | 'doctor' | 'admin'

export type ProcessingStatus = 'uploaded' | 'processing' | 'failed' | 'awaitingReview' | 'reviewed'

export type ConsentStatus = 'required' | 'given' | 'withdrawn'

export type AppointmentStatus = 'scheduled' | 'completed' | 'cancelled'

export type ReferralStatus = 'open' | 'inProgress' | 'completed' | 'cancelled'

export type FollowUpStatus = 'pending' | 'completed' | 'overdue'

export type VerificationStatus = 'verified' | 'pending' | 'rejected'

export type AccountStatus = 'active' | 'inactive' | 'suspended'

export interface NavItem {
  label: string
  path: string
  icon?: string
}

export interface DemoPatient {
  id: string
  displayName: string
  assignmentStatus: string
  latestReportStatus: ProcessingStatus
  lastActivity: string
}

export interface DemoReport {
  id: string
  name: string
  uploadDate: string
  processingStatus: ProcessingStatus
  doctorReviewStatus: string
  consentStatus: ConsentStatus
}

export interface DemoAppointment {
  id: string
  date: string
  time: string
  doctor: string
  status: AppointmentStatus
  details: string
}

export interface DemoReferral {
  id: string
  status: ReferralStatus
  assignedProfessional: string
  summary: string
}

export interface DemoFollowUp {
  id: string
  date: string
  status: FollowUpStatus
  summary: string
}

export interface DemoNotification {
  id: string
  title: string
  message: string
  timestamp: string
  read: boolean
}

export interface DemoAuditEvent {
  id: string
  eventType: string
  actorRole: Role | 'system'
  timestamp: string
  targetCategory: string
  actionSummary: string
}

export interface DemoUser {
  id: string
  name: string
  email: string
  role: Role
  accountStatus: AccountStatus
  verificationStatus?: VerificationStatus
}
