from db.redshift import RedshiftClient


def test_redshift_wrapper_returns_mock_result() -> None:
    client = RedshiftClient(None, mock_mode=True)
    result = client.execute_query(
        "SELECT COUNT(*) AS user_count FROM population_profiles WHERE owns_vehicle = true AND owns_pet = true AND state = 'CA';"
    )
    assert result.row_count == 1
    assert result.rows[0]["user_count"] == 12481

