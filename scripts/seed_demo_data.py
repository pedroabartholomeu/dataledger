import json
from pathlib import Path

from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.incidents.repository import SQLiteIncidentRepository
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.rules import evaluate_treatment_compliance


def main():
    sample_file = Path("sample_data/demo_company_profile.json")
    data = json.loads(sample_file.read_text(encoding="utf-8"))

    rat_repo = SQLiteRATRepository()
    rat_repo.init_schema()

    print(f"Cargando Modo Demo para: {data['company']['name']}")
    for item in data["rat_activities"]:
        activity = TreatmentActivity.model_validate(item)
        rat_repo.upsert(activity)
        findings = evaluate_treatment_compliance(activity)
        print(f" - {activity.id} | {activity.name} -> {len(findings)} hallazgos detectados")

    incidents_file = Path("sample_data/demo_incidents.json")
    if incidents_file.exists():
        inc_data = json.loads(incidents_file.read_text(encoding="utf-8"))
        inc_repo = SQLiteIncidentRepository()
        inc_repo.init_schema()
        print("Cargando tickets demo SOC ↔ DPO:")
        for item in inc_data["incidents"]:
            ticket = SecurityIncidentTicket.model_validate(item)
            inc_repo.upsert(ticket)
            risk = compute_enisa_risk(ticket)
            print(f" - {ticket.incident_id} | riesgo={risk.risk_level} (score={risk.total_score:.2f})")

    print("Modo Demo precargado correctamente en SQLite.")


if __name__ == "__main__":
    main()
