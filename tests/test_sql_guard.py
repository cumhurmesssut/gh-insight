import pytest

from app.sql_guard import UnsafeSQLError, validate_sql


def test_simple_select_gets_limit():
    out = validate_sql("SELECT full_name FROM repos")
    assert "LIMIT 200" in out.upper()


def test_existing_limit_is_kept():
    out = validate_sql("SELECT * FROM repos LIMIT 5")
    assert "LIMIT 5" in out.upper()
    assert "200" not in out


def test_cte_allowed():
    sql = "WITH t AS (SELECT repo_id, COUNT(*) c FROM commits GROUP BY repo_id) SELECT * FROM t"
    assert "WITH" in validate_sql(sql).upper()


def test_join_allowed():
    sql = "SELECT r.full_name, COUNT(i.id) FROM repos r JOIN issues i ON i.repo_id = r.id GROUP BY r.full_name"
    validate_sql(sql)


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE repos",
        "DELETE FROM issues",
        "UPDATE repos SET stars = 0",
        "INSERT INTO repos (id, full_name) VALUES (1, 'x')",
        "SELECT 1; DROP TABLE repos",
        "PRAGMA table_info(repos)",
        "ATTACH DATABASE 'x.db' AS x",
    ],
)
def test_dangerous_statements_rejected(sql):
    with pytest.raises(UnsafeSQLError):
        validate_sql(sql)


def test_unknown_table_rejected():
    with pytest.raises(UnsafeSQLError):
        validate_sql("SELECT * FROM sqlite_master")
