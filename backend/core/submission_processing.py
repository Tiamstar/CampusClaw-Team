"""Verify stored submissions asynchronously before the separate grading workflow."""

from datetime import timedelta
from time import monotonic

from django.db.models import Q
from django.utils import timezone

from .audit import record_audit
from .models import Membership, SubmissionVersion

Processing = SubmissionVersion.Processing


def processing_data(version):
    if version.processing_status is None:
        return None
    return {
        'id': version.pk,
        'status': version.processing_status,
        'accepted_at': version.submitted_at,
        'started_at': version.processing_started_at,
        'finished_at': version.processing_finished_at,
    }


def eligible(now):
    return Q(processing_status=Processing.PENDING) | Q(
        processing_status=Processing.RUNNING,
        processing_started_at__lte=now - timedelta(minutes=3),
    )


def process_submission(version):
    now = timezone.now()
    rows = SubmissionVersion.objects.filter(pk=version.pk)
    if not rows.filter(eligible(now)).update(processing_status=Processing.RUNNING, processing_started_at=now):
        return False

    started = monotonic()
    course_id = version.submission.assignment.course_id
    student_id = version.submission.student_id
    files = list(version.files.all())
    if not files and version.attachment_id:
        files = [version.attachment]
    state = Processing.FAILED
    try:
        if (Membership.objects.filter(course_id=course_id, user_id=student_id, role='student', user__is_active=True).exists()
                and (version.text_content.strip() or files)
                and all(file.course_id == course_id and file.file.storage.exists(file.file.name) for file in files)):
            state = Processing.SUCCEEDED
    except OSError:
        pass
    if rows.filter(processing_status=Processing.RUNNING, processing_started_at=now).update(
            processing_status=state, processing_finished_at=timezone.now()):
        record_audit(actor_id=student_id, course_id=course_id, action='submission.process',
                     object_ref=str(version.pk), status=state, request_id=version.processing_request_id,
                     duration_ms=round((monotonic() - started) * 1000))
    return True


def scan_submissions(limit=20):
    versions = SubmissionVersion.objects.filter(eligible(timezone.now())).select_related(
        'submission__assignment', 'attachment',
    ).prefetch_related('files').order_by('pk')[:limit]
    return sum(process_submission(version) for version in versions)
