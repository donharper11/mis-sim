/* eslint-disable react/prop-types */
export default function HostAssignments({ plan, names, period, only }) {
  const hosting = plan?.hosting;
  if (!hosting) return null;
  const hosts = Object.keys(hosting.hosts).filter((h) => hosting.hosts[h] <= period && (!only || h === only));
  if (!hosts.length) return null;
  return (
    <section>
      <h3>Hosting platforms</h3>
      {hosts.map((h) => {
        const workloads = Object.keys(hosting.workloads)
          .filter((k) => hosting.workloads[k] === h)
          .map((k) => k === "payables" ? "Supplier invoices" : plan.books[k]?.title || names[k] || k);
        return (
          <p key={h}>
            <strong>{names[h] || h}</strong> · {workloads.join(", ") || "No deployed workload · costs continue"}
            {hosting.offline.includes(h) && " · Service interrupted at the start of the round"}
          </p>
        );
      })}
      <p>Platform monitoring and backup capacity can improve plant uptime when the platform runs inventory.</p>
    </section>
  );
}
