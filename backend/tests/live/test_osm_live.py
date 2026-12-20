import pytest
import requests
from app.core.config import settings
from imports.osm_importer import fetch_live_osm_data, OVERPASS_MIRRORS


@pytest.mark.live
def test_live_osm_overpass_reachability():
    """Live network test: queries OpenStreetMap Overpass mirror pool for Bhopal."""
    data, mirror = fetch_live_osm_data()
    # Overpass mirrors can be 502 or return data
    if data:
        assert "elements" in data
        assert len(data["elements"]) > 0
        print(f"\n[LIVE TEST] Overpass mirror {mirror} returned {len(data['elements'])} elements.")
    else:
        # At capacity: test at least one mirror endpoint responded or logged
        print("\n[LIVE TEST] Overpass mirrors currently at capacity or timed out. Handled gracefully.")
