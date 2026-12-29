/* eslint-disable react/prop-types */
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { DesignPageHeader } from "../components/DesignShell.jsx";
import { mapLive } from "../design/marketLive.js";
import { buildBuildingOperations, buildEstateModel } from "../world/estateModel.js";
import FirmBuildingExplorer from "../visuals/FirmBuildingExplorer.jsx";
import "./EnterpriseMap.css";

export default function EnterpriseMap({ transformation }) {
  const navigate = useNavigate();
  const [lens, setLens] = useState("operations");
  const live = useMemo(() => ({
    ...mapLive(transformation || {}),
    map: transformation?.map || null,
    baseline: transformation?.baseline || null,
    platform: transformation?.platform?.label || "",
    systemTypes: transformation?.system_types || transformation?.map?.diagnostics?.system_types || null,
  }), [transformation]);
  const estate = useMemo(() => buildEstateModel(live), [live]);
  const ops = useMemo(() => buildBuildingOperations(live), [live]);

  return (
    <div className="firm-page">
      <DesignPageHeader
        icon="map"
        title="Enterprise map"
        subtitle="One firm building with two lenses: Operations shows units, material flows, systems and the control room; Infrastructure shows the shared platforms the firm owns or has provisioning. Use the view buttons to reframe the fixed isometric model."
      />
      <div className="firm-lensbar" role="group" aria-label="Firm building lens">
        <button
          type="button"
          className={lens === "operations" ? "is-on" : ""}
          aria-pressed={lens === "operations"}
          data-lens="operations"
          onClick={() => setLens("operations")}
        >
          Operations
        </button>
        <button
          type="button"
          className={lens === "infrastructure" ? "is-on" : ""}
          aria-pressed={lens === "infrastructure"}
          data-lens="infrastructure"
          onClick={() => setLens("infrastructure")}
        >
          Infrastructure
        </button>
        <span className="firm-lensbar__hint">
          {lens === "operations"
            ? "Pick a view or click a unit, system or control-room role to inspect."
            : "Pick a view or click a shared platform to inspect; use Inspect close-up for the as-built workbench."}
        </span>
      </div>
      <FirmBuildingExplorer
        lens={lens}
        estate={estate}
        ops={ops}
        onOpenInfrastructure={() => navigate("/infrastructure")}
        openInfrastructureLabel="Open IT Infrastructure"
      />
    </div>
  );
}
