from app.config import schema_name

EXPRESSION_INDEXES = {"ix_tickets_search"}


def include_name(name, type_, parent_names) -> bool:
    """Only compare the application's own schema."""
    return name == schema_name() if type_ == "schema" else True


def include_object(obj, name, type_, reflected, compare_to) -> bool:
    """Skip Alembic's own table, and expression indexes autogenerate cannot compare."""
    if type_ == "table" and name == "alembic_version":
        return False
    return not (type_ == "index" and name in EXPRESSION_INDEXES)


COMPARE_OPTIONS = {
    "include_schemas": True,
    "include_name": include_name,
    "include_object": include_object,
    "compare_type": True,
}
