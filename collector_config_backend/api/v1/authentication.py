from dataclasses import dataclass
from django.conf import settings
from django.core import signing
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from apps.collectors.models import Collector

@dataclass(frozen=True)
class CollectorPrincipal:
    collector: Collector

    @property
    def is_authenticated(self):
        return True


def issue_collector_token(collector: Collector) -> str:
    payload = {"collector_public_id": str(collector.public_id), "collector_code": collector.code}
    return signing.dumps(payload, salt=settings.COLLECTOR_TOKEN_SALT, compress=True)

class CollectorBearerAuthentication(BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header:
            return None
        try:
            keyword, token = header.split(" ", 1)
        except ValueError as exc:
            raise AuthenticationFailed("Invalid Authorization header") from exc
        if keyword != self.keyword:
            return None
        try:
            payload = signing.loads(
                token,
                salt=settings.COLLECTOR_TOKEN_SALT,
                max_age=settings.COLLECTOR_TOKEN_MAX_AGE_SECONDS,
            )
        except signing.SignatureExpired as exc:
            raise AuthenticationFailed("Collector token expired") from exc
        except signing.BadSignature as exc:
            raise AuthenticationFailed("Invalid collector token") from exc
        try:
            collector = Collector.objects.get(public_id=payload["collector_public_id"], is_active=True)
        except Collector.DoesNotExist as exc:
            raise AuthenticationFailed("Collector not found or inactive") from exc
        return CollectorPrincipal(collector), token
