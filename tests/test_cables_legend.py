import pytest
from httpx import AsyncClient

from app.domains.cabling.services import CABLE_COLOR_LEGEND


@pytest.mark.asyncio
async def test_cable_color_legend_endpoint(client: AsyncClient):
    # Regression: the endpoint read CablingService.CABLE_COLOR_LEGEND, but the
    # legend is a module-level constant -> AttributeError / HTTP 500.
    response = await client.get("/api/v1/cables/legend")
    assert response.status_code == 200
    assert response.json() == CABLE_COLOR_LEGEND
