# Population Health Requirements - CareBridge AI

## 1. Purpose

Population health analytics provide aggregate operational visibility. They do not claim validated health-outcome improvements.

## 2. Potential Metrics

- Total registered patients.
- Active patients.
- Pending report reviews.
- Reports processed.
- Referrals pending.
- Follow-ups pending.
- Overdue follow-ups.
- Appointment status counts.
- Doctor assignment workload.

## 3. Metric Definitions

### Total Registered Patients

- Meaning: Count of patient accounts.
- Calculation basis: Distinct patient records.
- Data source: To be determined in later phases.
- Filters: Date range, status.
- Permission: Administrator and permitted operational roles.
- Privacy limitations: Aggregate only.

### Active Patients

- Meaning: Count of patients with recent activity.
- Calculation basis: Activity within a defined period.
- Data source: To be determined in later phases.
- Filters: Date range.
- Permission: Administrator and permitted operational roles.
- Privacy limitations: Aggregate only.

### Pending Report Reviews

- Meaning: Count of reports awaiting doctor review.
- Calculation basis: Reports in pending review status.
- Data source: To be determined in later phases.
- Filters: Doctor, date range.
- Permission: Administrator and permitted doctors.
- Privacy limitations: No patient identifiers in aggregate view.

### Reports Processed

- Meaning: Count of reports with completed processing.
- Calculation basis: Reports with extracted status.
- Data source: To be determined in later phases.
- Filters: Date range.
- Permission: Administrator and permitted operational roles.
- Privacy limitations: Aggregate only.

### Referrals Pending

- Meaning: Count of referrals not completed.
- Calculation basis: Referrals in pending or in-progress status.
- Data source: To be determined in later phases.
- Filters: Status, date range.
- Permission: Administrator and permitted doctors.
- Privacy limitations: Aggregate only.

### Follow-Ups Pending

- Meaning: Count of follow-ups not completed.
- Calculation basis: Follow-ups in pending or in-progress status.
- Data source: To be determined in later phases.
- Filters: Status, date range.
- Permission: Administrator and permitted doctors.
- Privacy limitations: Aggregate only.

### Overdue Follow-Ups

- Meaning: Count of follow-ups past due date.
- Calculation basis: Follow-ups with due date before current date and not completed.
- Data source: To be determined in later phases.
- Filters: Date range.
- Permission: Administrator and permitted doctors.
- Privacy limitations: Aggregate only.

### Appointment Status Counts

- Meaning: Counts of appointments by status.
- Calculation basis: Group appointments by status.
- Data source: To be determined in later phases.
- Filters: Status, date range.
- Permission: Administrator and permitted doctors.
- Privacy limitations: Aggregate only.

### Doctor Assignment Workload

- Meaning: Count of assigned patients or pending tasks per doctor.
- Calculation basis: Assignments and workflow items.
- Data source: To be determined in later phases.
- Filters: Doctor, date range.
- Permission: Administrator.
- Privacy limitations: Aggregate only.

## 4. Privacy Requirements

- Minimize personally identifiable information in dashboards.
- Use aggregate views by default.
- Restrict drill-down by permission.
- Do not present operational counts as validated health outcomes.
