export default function DashboardPage() {
  return (
    <section className="dashboard-page" aria-labelledby="dashboard-title">
      <header className="dashboard-page-heading">
        <p className="dashboard-eyebrow">WORKSPACE</p>
        <h1 id="dashboard-title">Dashboard</h1>
        <p>Your business overview will appear here.</p>
      </header>
      <section
        aria-labelledby="dashboard-empty-title"
        className="dashboard-empty-state"
        role="status"
      >
        <h2 id="dashboard-empty-title">No dashboard summary yet</h2>
        <p>
          Summary data is not available from the backend yet, so no business
          metrics are shown.
        </p>
      </section>
    </section>
  )
}
