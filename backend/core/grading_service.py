"""Shared grading validation and read-only grading queue scopes."""
from decimal import Decimal, InvalidOperation

from django.db.models import OuterRef, Subquery

from .models import QuizAttempt, SubmissionVersion


def score_value(raw, maximum):
    if isinstance(raw, bool) or len(str(raw)) > 30:
        raise ValueError('分数格式无效')
    try:
        value = Decimal(str(raw))
        if not value.is_finite() or value < 0 or value > maximum or value != value.quantize(Decimal('.01')):
            raise ValueError(f'分数须在 0–{maximum} 之间，最多两位小数')
    except InvalidOperation as error:
        raise ValueError('分数格式无效') from error
    return value.quantize(Decimal('.01'))


def pending_assignment_versions(course_ids):
    latest = SubmissionVersion.objects.filter(submission_id=OuterRef('submission_id')).order_by('-number').values('pk')[:1]
    return SubmissionVersion.objects.filter(
        submission__assignment__course_id__in=course_ids, score__isnull=True, pk=Subquery(latest))


def pending_quiz_attempts(course_ids):
    return QuizAttempt.objects.filter(quiz__course_id__in=course_ids, status='submitted').exclude(grading_status='finalized')
