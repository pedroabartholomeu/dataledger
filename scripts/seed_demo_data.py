import json
from pathlib import Path

from backend.core.workspaces import DEFAULT_WORKSPACE, WorkspaceManager
from backend.modules.dsar_ops.models import DSARRequest
from backend.modules.dsar_ops.repository import SQLiteDSARRepository
from backend.modules.dsar_ops.rules import evaluate_dsar_request
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.incidents.repository import SQLiteIncidentRepository
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.rules import evaluate_treatment_compliance
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.repository import SQLiteVendorRepository
from backend.modules.vendors.rules import evaluate_vendor_compliance


def main():
    sample_file = Path("sample_data/demo_company_profile.json")
    data = json.loads(sample_file.read_text(encoding="utf-8"))

    manager = WorkspaceManager()
    demo_db_url = manager.get_workspace_database_url(DEFAULT_WORKSPACE)
    rat_repo = SQLiteRATRepository(database_url=demo_db_url)
    rat_repo.init_schema()
    rat_activities: list[TreatmentActivity] = []

    print(f"Cargando Modo Demo en workspace '{DEFAULT_WORKSPACE}' para: {data['company']['name']}")
    for item in data["rat_activities"]:
        activity = TreatmentActivity.model_validate(item)
        rat_repo.upsert(activity)
        rat_activities.append(activity)
        findings = evaluate_treatment_compliance(activity)
        print(f" - {activity.id} | {activity.name} -> {len(findings)} hallazgos detectados")

    incidents_file = Path("sample_data/demo_incidents.json")
    if incidents_file.exists():
        inc_data = json.loads(incidents_file.read_text(encoding="utf-8"))
        inc_repo = SQLiteIncidentRepository(database_url=demo_db_url)
        inc_repo.init_schema()
        print("Cargando tickets demo SOC ↔ DPO:")
        for item in inc_data["incidents"]:
            ticket = SecurityIncidentTicket.model_validate(item)
            inc_repo.upsert(ticket)
            risk = compute_enisa_risk(ticket)
            print(f" - {ticket.incident_id} | riesgo={risk.risk_level} (score={risk.total_score:.2f})")

    dsar_file = Path("sample_data/demo_dsar.json")
    if dsar_file.exists():
        dsar_data = json.loads(dsar_file.read_text(encoding="utf-8"))
        dsar_repo = SQLiteDSARRepository(database_url=demo_db_url)
        dsar_repo.init_schema()
        print("Cargando solicitudes demo DSAR (ARSOPOL):")
        for item in dsar_data["dsar_requests"]:
            req = DSARRequest.model_validate(item)
            dsar_repo.upsert(req)
            ev, alerts = evaluate_dsar_request(req, rat_activities)
            print(f" - {req.request_id} | {req.right_type.value} | sla={ev.sla_status} | alertas={len(alerts)}")

    vendors_file = Path("sample_data/demo_vendors.json")
    if vendors_file.exists():
        vendors_data = json.loads(vendors_file.read_text(encoding="utf-8"))
        vendor_repo = SQLiteVendorRepository(database_url=demo_db_url)
        vendor_repo.init_schema()
        print("Cargando encargados demo Art. 28 RGPD:")
        for item in vendors_data["vendors"]:
            vendor = VendorProcessor.model_validate(item)
            vendor_repo.upsert(vendor)
            sigs = evaluate_vendor_compliance(vendor, rat_activities)
            print(f" - {vendor.id} | {vendor.name} | dpa={vendor.dpa_status} | señales={len(sigs)}")

    print("Modo Demo precargado correctamente en SQLite.")


if __name__ == "__main__":
    main()
