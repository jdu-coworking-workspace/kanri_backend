from pathlib import Path


MIGRATION_FILE = (
    Path(__file__).resolve().parents[2]
    / "migrations/versions/9b3069e73c30_add_project_id_to_monthly_reports.py"
)


def test_monthly_report_migration_does_not_modify_first_login_column():
    migration_source = MIGRATION_FILE.read_text()

    assert "is_first_login" not in migration_source
