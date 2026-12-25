from typing import Annotated

from fastapi import APIRouter, Depends

from backend.core.exporters import build_audit_json_payload
from backend.modules.lineage.builder import LINEAGE_RULES_VERSION, build_data_lineage_graph
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.vendors.repository import VendorRepository
from backend.modules.vendors.router import get_vendor_repository

router = APIRouter(prefix="/api/v1/lineage", tags=["Data Lineage / Mapa de Flujos"])


@router.get("/graph")
def get_lineage_graph(
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
):
    graph = build_data_lineage_graph(
        activities=rat_repo.list_all(),
        vendors=vendor_repo.list_all(),
        dpia_by_activity=rat_repo.list_latest_dpia_by_activity(),
        ai_act_by_activity=rat_repo.list_latest_ai_act_by_activity(),
        tia_by_vendor=vendor_repo.list_latest_tia_by_vendor(),
    )
    return build_audit_json_payload("lineage", LINEAGE_RULES_VERSION, graph.model_dump(mode="json"))
