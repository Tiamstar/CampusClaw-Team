"""One error contract for every /api/ response: JSON body {"error": <fixed Chinese text>}.

Non-members of a course must not be able to tell "exists in another class" from "does not exist",
so both use NOT_FOUND_MESSAGE with status 404. Course members without the needed role get 403.
"""
from django.http import Http404, JsonResponse
from django.views.defaults import page_not_found, server_error
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

NOT_FOUND_MESSAGE = '资源不存在或无权访问'
SERVER_ERROR_MESSAGE = '服务暂时不可用，请稍后重试'
_FIXED = {
    exceptions.ParseError: '请求体不是有效的 JSON 或格式不正确',
    exceptions.NotAuthenticated: '请先登录',
    exceptions.AuthenticationFailed: '登录状态无效或已过期，请重新登录',
    exceptions.MethodNotAllowed: '不支持此请求方法',
    exceptions.NotAcceptable: '不支持请求的响应格式',
    exceptions.UnsupportedMediaType: '不支持此请求内容类型',
    exceptions.Throttled: '请求过于频繁，请稍后重试',
}
_DEFAULT_PERMISSION = '无权执行此操作'
_DEFAULT_ENGLISH = {str(exceptions.PermissionDenied.default_detail), str(exceptions.NotFound.default_detail)}


def not_found():
    return Response({'error': NOT_FOUND_MESSAGE}, status=404)


def not_found_json():
    """Same body as not_found() for the plain-Django JSON views (agent, platform, confirmation)."""
    return JsonResponse({'error': NOT_FOUND_MESSAGE}, status=404)


def require_member(user, course_id, role=None, denied=_DEFAULT_PERMISSION):
    """Resolve the real Membership. Non-member: 404 (same as a missing course); wrong role: 403."""
    from .models import Membership
    membership = Membership.objects.filter(course_id=course_id, user=user).first()
    if membership is None:
        raise exceptions.NotFound()
    if role is not None and membership.role != role:
        raise exceptions.PermissionDenied(denied)
    return membership


def _first_message(detail):
    if isinstance(detail, dict):
        detail = next(iter(detail.values()), '')
    if isinstance(detail, (list, tuple)):
        detail = detail[0] if detail else ''
    return _first_message(detail) if isinstance(detail, (dict, list, tuple)) else str(detail)


def exception_handler(exc, context):
    if isinstance(exc, Http404):
        return not_found()
    response = drf_exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, exceptions.NotFound):
        message = NOT_FOUND_MESSAGE if str(exc.detail) in _DEFAULT_ENGLISH else str(exc.detail)
    elif isinstance(exc, exceptions.PermissionDenied):
        message = _DEFAULT_PERMISSION if str(exc.detail) in _DEFAULT_ENGLISH else str(exc.detail)
    elif isinstance(exc, exceptions.ValidationError):
        message = _first_message(exc.detail) or '请求参数无效'
    else:
        message = next((text for kind, text in _FIXED.items() if isinstance(exc, kind)), '请求失败')
    response.data = {'error': message}
    return response


def _is_api(request):
    return request.path.startswith('/api/')


def api_not_found(request, exception=None):
    """Django-level 404 (unmatched URL, non-integer path parameter)."""
    if _is_api(request):
        return JsonResponse({'error': NOT_FOUND_MESSAGE}, status=404)
    return page_not_found(request, exception)


def api_server_error(request):
    if _is_api(request):
        return JsonResponse({'error': SERVER_ERROR_MESSAGE}, status=500)
    return server_error(request)
