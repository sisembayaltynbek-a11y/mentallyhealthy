from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from .models import ProgramJoinRequest


def complete_expired_programs(user=None):
    now = timezone.now()
    expired_requests = ProgramJoinRequest.objects.filter(
        status=ProgramJoinRequest.Status.APPROVED,
        ends_at__lte=now,
    )
    if user is not None:
        expired_requests = expired_requests.filter(user=user)

    return expired_requests.update(
        status=ProgramJoinRequest.Status.COMPLETED,
        ended_at=F('ends_at'),
    )


def approve_join_request(join_request):
    if join_request.status == ProgramJoinRequest.Status.APPROVED:
        return False

    try:
        with transaction.atomic():
            complete_expired_programs(user=join_request.user)
            if ProgramJoinRequest.objects.filter(
                user=join_request.user,
                status=ProgramJoinRequest.Status.APPROVED,
            ).exists():
                return False

            now = timezone.now()
            join_request.status = ProgramJoinRequest.Status.APPROVED
            join_request.reviewed_at = now
            join_request.started_at = now
            join_request.ends_at = now + timedelta(days=join_request.program.duration_days)
            join_request.ended_at = None
            join_request.save(
                update_fields=[
                    'status',
                    'reviewed_at',
                    'started_at',
                    'ends_at',
                    'ended_at',
                ]
            )
    except IntegrityError:
        return False

    return True


def reject_join_request(join_request):
    now = timezone.now()
    join_request.status = ProgramJoinRequest.Status.REJECTED
    join_request.reviewed_at = now
    if join_request.started_at is not None:
        join_request.ended_at = now
    join_request.save(update_fields=['status', 'reviewed_at', 'ended_at'])
