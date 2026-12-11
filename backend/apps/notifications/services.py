from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.core.mail import send_mail
from .models import Notification


def broadcast_realtime_event(group_name: str, event_type: str, payload: dict):
    """Safely broadcast a WebSocket message via Django Channels."""
    try:
        channel_layer = get_channel_layer()
        if channel_layer:
            async_to_sync(channel_layer.group_send)(
                group_name,
                {"type": "exam_event", "event": event_type, "payload": payload},
            )
    except Exception:
        pass


def notify_users(
    *,
    institution=None,
    user_ids: list,
    title: str,
    message: str,
    category: str = Notification.Category.GENERAL,
    link: str = "",
    metadata: dict | None = None,
    send_email: bool = False,
):
    from apps.accounts.models import User

    if not user_ids:
        return []
    notifications = [
        Notification(
            institution=institution,
            recipient_id=uid,
            title=title,
            message=message,
            category=category,
            link=link,
            metadata_json=metadata or {},
        )
        for uid in set(user_ids)
        if uid
    ]
    created = Notification.objects.bulk_create(notifications)
    for n in created:
        broadcast_realtime_event(
            f"user_{n.recipient_id}",
            "notification",
            {"id": str(n.id), "title": n.title, "message": n.message, "category": n.category, "link": n.link},
        )
    if send_email and settings.EMAIL_HOST:
        emails = list(User.objects.filter(id__in=user_ids, is_active=True).values_list("email", flat=True))
        if emails:
            send_mail(title, message, settings.DEFAULT_FROM_EMAIL, emails, fail_silently=True)
    return created
