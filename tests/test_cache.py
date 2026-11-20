from unittest.mock import patch

import tools  # 改成你实际的 module 名称


def test_cached_drug_info():
    tools.drug_cache.cache.clear()

    fake_result = {"name": "metformin"}

    with patch.object(
        tools, "get_drug_info", return_value=fake_result
    ) as mock_get_drug_info:

        result1 = tools.cached_get_drug_info("Metformin")
        result2 = tools.cached_get_drug_info("metformin")

        assert result1 == fake_result
        assert result2 == fake_result
        assert mock_get_drug_info.call_count == 1
