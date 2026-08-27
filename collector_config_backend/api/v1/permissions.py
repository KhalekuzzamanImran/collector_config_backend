from rest_framework.permissions import BasePermission
from .authentication import CollectorPrincipal

class IsCollector(BasePermission):
    def has_permission(self, request, view):
        return isinstance(request.user, CollectorPrincipal)
