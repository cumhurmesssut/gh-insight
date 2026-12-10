"""LLM'in ürettiği SQL'i çalıştırmadan önce doğrular.

Kurallar:
- Tek bir ifade olmalı
- Yalnızca SELECT (CTE dahil) kabul edilir
- Yalnızca izin verilen tablolara erişilebilir
- LIMIT yoksa otomatik eklenir
"""
import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {"repos", "issues", "commits"}


class UnsafeSQLError(ValueError):
    pass


def validate_sql(sql: str, max_rows: int = 200) -> str:
    sql = sql.strip().rstrip(";")
    try:
        statements = sqlglot.parse(sql, read="sqlite")
    except sqlglot.errors.ParseError as e:
        raise UnsafeSQLError(f"SQL ayrıştırılamadı: {e}") from e

    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise UnsafeSQLError("Yalnızca tek bir SQL ifadesine izin verilir.")

    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.With)):
        raise UnsafeSQLError("Yalnızca SELECT sorgularına izin verilir.")

    forbidden = (
        exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create,
        exp.Alter, exp.Command, exp.Pragma, exp.Attach,
    )
    if any(tree.find(node) for node in forbidden):
        raise UnsafeSQLError("Veriyi değiştiren ifadelere izin verilmez.")

    cte_names = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        name = table.name.lower()
        if name not in ALLOWED_TABLES and name not in cte_names:
            raise UnsafeSQLError(f"'{table.name}' tablosuna erişim izni yok.")

    if not tree.find(exp.Limit):
        tree = tree.limit(max_rows)

    return tree.sql(dialect="sqlite")
