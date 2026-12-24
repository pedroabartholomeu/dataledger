from pathlib import Path

from backend.modules.rat_grc.models import DPOReviewRecord
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.rules import RULES_VERSION


def test_sqlite_repository_crud_and_append_only_reviews(tmp_path: Path, compliant_health_treatment):
    db_file = tmp_path / "test_rat.db"
    repo = SQLiteRATRepository(database_url=f"sqlite:///{db_file.as_posix()}")
    repo.init_schema()

    # Create & Read
    repo.upsert(compliant_health_treatment)
    loaded = repo.get_by_id(compliant_health_treatment.id)
    assert loaded is not None
    assert loaded.name == compliant_health_treatment.name

    # Append-only DPO review
    review = DPOReviewRecord(
        review_id="REV-001",
        activity_id=compliant_health_treatment.id,
        reviewer="DPO Interno",
        rules_version=RULES_VERSION,
        decision="approved",
        rationale="Revisados controles Art. 32 y base Art. 9.2.h conformes.",
        covered_signal_ids=[],
    )
    repo.add_review(review)
    reviews = repo.list_reviews(compliant_health_treatment.id)
    assert len(reviews) == 1
    assert reviews[0].review_id == "REV-001"

    # Delete cascades reviews cleanly
    assert repo.delete(compliant_health_treatment.id) is True
    assert repo.get_by_id(compliant_health_treatment.id) is None
    assert repo.list_reviews(compliant_health_treatment.id) == []
