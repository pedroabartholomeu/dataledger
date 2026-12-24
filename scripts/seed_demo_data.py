import json
from pathlib import Path

from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.rules import evaluate_treatment_compliance


def main():
    sample_file = Path("sample_data/demo_company_profile.json")
    data = json.loads(sample_file.read_text(encoding="utf-8"))

    repo = SQLiteRATRepository()
    repo.init_schema()

    print(f"Cargando Modo Demo para: {data['company']['name']}")
    for item in data["rat_activities"]:
        activity = TreatmentActivity.model_validate(item)
        repo.upsert(activity)
        findings = evaluate_treatment_compliance(activity)
        print(f" - {activity.id} | {activity.name} -> {len(findings)} hallazgos detectados")

    print("Modo Demo precargado correctamente en SQLite.")


if __name__ == "__main__":
    main()
