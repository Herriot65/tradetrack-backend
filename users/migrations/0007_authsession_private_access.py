from django.db import migrations


def restrict_browser_sessions(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    table = schema_editor.quote_name(apps.get_model("users", "AuthSession")._meta.db_table)
    with schema_editor.connection.cursor() as cursor:
        # Django connects as the table owner. Browser Data API roles must have
        # no direct access to this server-managed session table.
        cursor.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        cursor.execute(f"REVOKE ALL PRIVILEGES ON TABLE {table} FROM PUBLIC")
        cursor.execute("SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated')")
        for (role,) in cursor.fetchall():
            cursor.execute(f"REVOKE ALL PRIVILEGES ON TABLE {table} FROM {schema_editor.quote_name(role)}")


class Migration(migrations.Migration):
    dependencies = [("users", "0006_authsession")]
    operations = [migrations.RunPython(restrict_browser_sessions, migrations.RunPython.noop)]
