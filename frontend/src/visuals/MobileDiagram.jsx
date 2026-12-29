/* eslint-disable react/prop-types */
import { Building2, Database, Factory, Monitor, Network, Server, Users, UserRound, Waypoints, Wifi } from "lucide-react";
import "./MobileDiagram.css";

const symbols = { units: Building2, systems: Monitor, roles: Users, base: Server, data: Database, integration: Network, collab: Waypoints, edge: Wifi };

// One mark per object. The companion board below carries full names and selection controls.
export function BuildingDiagram({ groups, selectedKey }) {
  return (
    <div className="building-diagram" role="img" aria-label={groups.map(g => g.label + " " + g.rows.length).join(", ")}>
      {groups.map(({ key, label, rows, color }) => {
        const Icon = symbols[key] || Server;
        const Item = { units: Factory, roles: UserRound, systems: Monitor }[key] || Server;
        const accent = color != null ? "#" + color.toString(16).padStart(6, "0") : { units: "#69c4ff", systems: "#5ae0c6", roles: "#ffbd70" }[key];
        return (
          <div key={key} style={{ "--accent": accent }}>
            <Icon size={21} />
            <section>
              <strong>{label}</strong>
              <span>{rows.map(row => <Item key={row.key} className={selectedKey === row.key ? "picked" : ""} />)}</span>
            </section>
            <b>{rows.length}</b>
          </div>
        );
      })}
    </div>
  );
}

export function RackDiagram({ option, addons = {} }) {
  const bays = option?.addons || [];
  const count = bays.length || 5;
  const pitch = 108 / count;
  return (
    <div className="rack-diagram">
      <svg viewBox="0 0 300 190" role="img" aria-label={option?.label || "Platform chassis"}>
        <ellipse cx="151" cy="158" rx="130" ry="27" fill="#112f4a" stroke="#295579" />
        <ellipse cx="151" cy="158" rx="110" ry="20" fill="#091d32" stroke="#42bce6" />
        <path d="M70 34l42-22h127l-42 22Z" fill="#a6cde5"/>
        <path d="M197 34l42-22v131l-42 22Z" fill="#36648a"/>
        <path d="M205 43l26-14v103l-26 14Z" fill="#204463"/>
        <rect x="70" y="34" width="127" height="131" rx="3" fill="#547fa0"/>
        <rect x="76" y="39" width="115" height="120" rx="3" fill="#081828"/>
        {Array.from({ length: count }, (_, i) => {
          const level = Number(addons?.[bays[i]?.key] || 0);
          return <g key={i} transform={`translate(81 ${45 + i*pitch}) scale(1 ${pitch/22})`}>
            <rect width="105" height="19" rx="2" fill={level ? "#196668" : "#244766"}/>
            <path d="M7 5h61M7 9h61M7 13h61" stroke="#081828" strokeWidth="2"/>
            <rect x="7" y="12" width={61 * level / 100} height="2" fill="#67ffda"/>
            <circle cx="84" cy="9" r="2" fill="#8ec5e9"/>
            <circle cx="94" cy="9" r="3" fill={level ? "#67ffda" : "#112739"}/>
          </g>;
        })}
      </svg>
      <strong>{option?.label || "Select a platform"}</strong>
    </div>
  );
}
