import { HeartPulse, ShieldCheck, Languages, Activity } from 'lucide-react'

const features = [
  {
    icon: ShieldCheck,
    title: 'Consent-first processing',
    description:
      'Document processing will require explicit patient consent before any data is used.',
  },
  {
    icon: Activity,
    title: 'Explainable prioritization',
    description: 'Operational prioritization will be transparent and auditable for care teams.',
  },
  {
    icon: Languages,
    title: 'Bilingual experience',
    description: 'English and Hindi language support is planned for patients and staff.',
  },
]

function HomePage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-12 sm:px-6 sm:py-20">
      <div className="text-center">
        <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-teal-100 text-teal-700">
          <HeartPulse className="h-8 w-8" aria-hidden="true" />
        </div>
        <h1 className="text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
          CareBridge AI
        </h1>
        <p className="mt-3 text-xl font-medium text-teal-700">
          Connecting Every Patient to the Care They Need.
        </p>
        <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-slate-600">
          CareBridge AI is a secure healthcare coordination platform connecting patients, doctors,
          and administrators. This release establishes the technical foundation. Patient workflows,
          document processing, and care coordination will be added in later phases.
        </p>
      </div>

      <div className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {features.map((feature) => (
          <div
            key={feature.title}
            className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
          >
            <feature.icon className="h-6 w-6 text-teal-600" aria-hidden="true" />
            <h2 className="mt-4 text-lg font-semibold text-slate-900">{feature.title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">{feature.description}</p>
          </div>
        ))}
      </div>

      <div className="mt-16 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-sm text-slate-500">
        Navigation placeholder. Patient, doctor, and admin areas will appear in later phases.
      </div>
    </div>
  )
}

export default HomePage
