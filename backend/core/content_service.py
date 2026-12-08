"""Teacher deletion of materials and assignments. Rules live here; views only map the outcome to HTTP."""
import logging

from django.db import transaction
from django.db.models import ProtectedError

from .audit import record_audit
from .models import Assignment, Course, Material, MaterialIndexTask, Membership, Submission

logger = logging.getLogger('campus.content')


class ContentNotFound(LookupError):
    """Missing object, or the caller has no membership in its course (indistinguishable on purpose)."""


class ContentForbidden(PermissionError):
    pass


class ContentConflict(ValueError):
    pass


def lock_teacher(user, course_id):
    """Serialise with uploads and index enqueues on the course row, then re-check the real Membership."""
    Course.objects.select_for_update().get(pk=course_id)
    membership = Membership.objects.filter(course_id=course_id, user=user, user__is_active=True).first()
    if membership is None:
        raise ContentNotFound()
    if membership.role != 'teacher':
        raise ContentForbidden()


def remove_stored_files(files):
    """Storage is not transactional: delete only after the database commit, never fail the request on it."""
    for stored in files:
        try:
            stored.file.delete(save=False)
        except OSError:
            logger.warning('stored file removal failed after commit: file_id=%s', stored.pk)


def delete_assignment(user, assignment_id, request_id=''):
    initial = Assignment.objects.filter(pk=assignment_id).values_list('course_id', flat=True).first()
    if initial is None or not Membership.objects.filter(course_id=initial, user=user).exists():
        raise ContentNotFound()
    files = []
    with transaction.atomic():
        lock_teacher(user, initial)
        assignment = Assignment.objects.select_for_update(of=('self',)).select_related('attachment').filter(pk=assignment_id).first()
        if assignment is None:
            raise ContentNotFound()
        if Submission.objects.filter(assignment=assignment).exists():
            raise ContentConflict('已有学生提交，不能删除该作业')
        if assignment.attachment:
            files.append(assignment.attachment)
        try:
            assignment.delete()
            for stored in files:
                stored.delete()
        except ProtectedError:
            raise ContentConflict('作业仍被其他记录引用，不能删除') from None
    record_audit(actor_id=user.pk, course_id=initial, action='assignment.delete',
                 object_ref=f'assignment:{assignment_id}', status='deleted', request_id=request_id)
    remove_stored_files(files)


def delete_material(user, material_id, request_id=''):
    initial = Material.objects.filter(pk=material_id).values_list('course_id', flat=True).first()
    if initial is None or not Membership.objects.filter(course_id=initial, user=user).exists():
        raise ContentNotFound()
    files = []
    with transaction.atomic():
        lock_teacher(user, initial)
        material = Material.objects.select_for_update(of=('self',)).select_related('attachment').filter(pk=material_id).first()
        if material is None:
            raise ContentNotFound()
        if MaterialIndexTask.objects.filter(material=material, status__in=('queued', 'running')).exists():
            raise ContentConflict('该资料正在建立索引，请先取消索引任务或等待完成后再删除')
        files.append(material.attachment)
        try:
            # Cascades to the knowledge entry, chunks, embeddings and index tasks.
            material.delete()
            material.attachment.delete()
        except ProtectedError:
            raise ContentConflict('该资料已关联到知识图谱，请先在图谱中解除关联') from None
    record_audit(actor_id=user.pk, course_id=initial, action='material.delete',
                 object_ref=f'material:{material_id}', status='deleted', request_id=request_id)
    remove_stored_files(files)
