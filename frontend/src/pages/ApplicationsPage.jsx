/* eslint-disable react/prop-types */
import Components from "./Components.jsx";
import VendorDemos, { useDemoCatalog } from "./VendorDemos.jsx";

export default function ApplicationsPage({ data, instanceId, hostPlatforms }) {
  const team = data?.team;
  const { catalog, items, error } = useDemoCatalog(instanceId);
  const demos = catalog?.demos || [];
  const decisions = team
    ? <Components data={data} instanceId={instanceId} hostPlatforms={hostPlatforms} />
    : <section className="controls-empty"><h2>Your team has not entered the runtime yet</h2><p>Application decisions will appear here after the team runtime is initialized.</p></section>;

  if (error) {
    return (
      <>
        <section className="controls-empty"><h2>Vendor demos could not be loaded</h2><p>{error}</p></section>
        {decisions}
      </>
    );
  }
  if (!catalog) return decisions;
  if (!demos.length) return decisions;
  return (
    <>
      <VendorDemos catalog={catalog} instanceId={instanceId} learningItems={items} />
      {decisions}
    </>
  );
}
