"""Supabase ``public`` şemasını PostgREST (anon key) erişimine kapatır.

Django tabloları ``postgres`` rolüyle oluşturulduğu için Supabase'in varsayılan
şeması bu rollere tablo yetkisi verir. RLS etkin olmadan ``anon`` anahtarı
verileri okuyup yazabilir. Bu komut tüm ``public`` tablolarında RLS'yi açar ve
``anon``/``authenticated`` yetkilerini geri alır. Django bağlantısı tablo sahibi
(``postgres``) olarak çalıştığı için etkilenmez.
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = (
        "Supabase public şemasındaki tüm tablolarda RLS'yi açar ve "
        "anon/authenticated rollerinin erişimini kaldırır."
    )

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            raise CommandError(
                "Bu komut yalnızca PostgreSQL (Supabase) veritabanında çalışır."
            )

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM pg_roles "
                "WHERE rolname IN ('anon', 'authenticated') LIMIT 1"
            )
            if cursor.fetchone() is None:
                raise CommandError(
                    "anon/authenticated rolleri bulunamadı; "
                    "bağlanılan veritabanı Supabase gibi görünmüyor."
                )

            cursor.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            )
            tables = [row[0] for row in cursor.fetchall()]
            if not tables:
                raise CommandError(
                    "public şemasında tablo yok. Önce 'python manage.py migrate' çalıştırın."
                )

            for table in tables:
                quoted = connection.ops.quote_name(table)
                cursor.execute(f"ALTER TABLE {quoted} ENABLE ROW LEVEL SECURITY")
                cursor.execute(
                    f"REVOKE ALL ON TABLE {quoted} FROM anon, authenticated"
                )

            cursor.execute(
                "REVOKE ALL ON ALL SEQUENCES IN SCHEMA public "
                "FROM anon, authenticated"
            )
            cursor.execute(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
                "REVOKE ALL ON TABLES FROM anon, authenticated"
            )
            cursor.execute(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
                "REVOKE ALL ON SEQUENCES FROM anon, authenticated"
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"{len(tables)} tabloda RLS açıldı; anon/authenticated erişimi kaldırıldı."
            )
        )
