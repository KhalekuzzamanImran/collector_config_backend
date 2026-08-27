import secrets
from django.core.management.base import BaseCommand
from apps.collectors.models import Collector, CollectorCredential

class Command(BaseCommand):
    help = "Create or rotate a machine credential for a collector"

    def add_arguments(self, parser):
        parser.add_argument("--code", required=True)
        parser.add_argument("--name", required=True)
        parser.add_argument("--organization", required=True)
        parser.add_argument("--site", default="")
        parser.add_argument("--client-id", default="")

    def handle(self, *args, **options):
        collector, _ = Collector.objects.get_or_create(
            code=options["code"],
            defaults={
                "name": options["name"],
                "organization_code": options["organization"],
                "site_code": options["site"],
            },
        )
        client_id = options["client_id"] or f"{collector.code.lower()}-client"
        raw_secret = secrets.token_urlsafe(32)
        credential, _ = CollectorCredential.objects.get_or_create(
            collector=collector,
            defaults={"client_id": client_id, "secret_hash": ""},
        )
        credential.client_id = client_id
        credential.set_secret(raw_secret)
        credential.is_active = True
        credential.save()
        self.stdout.write(self.style.SUCCESS(f"Collector: {collector.code}"))
        self.stdout.write(f"Client ID: {client_id}")
        self.stdout.write(f"Client Secret: {raw_secret}")
        self.stdout.write(self.style.WARNING("Store the secret now; it is not retrievable later."))
