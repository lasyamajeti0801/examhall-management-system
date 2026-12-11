from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from django.db import IntegrityError


def custom_exception_handler(exc, context):
    """Return uniform structured error payloads across all REST endpoints."""
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        message = "Request failed"
        if isinstance(detail, dict):
            if "detail" in detail:
                message = str(detail["detail"])
            else:
                parts = []
                for k, v in detail.items():
                    if isinstance(v, list) and v:
                        parts.append(f"{k}: {v[0]}")
                    else:
                        parts.append(f"{k}: {v}")
                if parts:
                    message = " | ".join(parts[:3])
        elif isinstance(detail, list) and detail:
            message = str(detail[0])
        response.data = {
            "error": True,
            "status_code": response.status_code,
            "message": message,
            "details": detail,
        }
        return response

    if isinstance(exc, IntegrityError):
        return Response(
            {
                "error": True,
                "status_code": status.HTTP_409_CONFLICT,
                "message": "Database integrity conflict. Duplicate or invalid reference.",
                "details": str(exc),
            },
            status=status.HTTP_409_CONFLICT,
        )
    return None
