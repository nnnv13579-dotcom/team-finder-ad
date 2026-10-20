import json
from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from core.constants import BIGINT_MAX, NAME_MAX_LENGTH, SKILL_SUGGESTIONS_LIMIT

from .models import Skill


def check_owner(request, user_id):
    if request.user.id != user_id:
        return JsonResponse(
            {"error": "Можно изменять только свои навыки."}, status=HTTPStatus.FORBIDDEN
        )
    return None


@require_GET
def skill_search(request):
    query = request.GET.get("q", "").strip()
    skills = []
    if query:
        skills = list(Skill.objects.filter(name__istartswith=query).values("id", "name")[
            :SKILL_SUGGESTIONS_LIMIT
        ])
    return JsonResponse(skills, safe=False)


@require_POST
@login_required
def skill_add(request, user_id):
    error = check_owner(request, user_id)
    if error is not None:
        return error
    if request.content_type != "application/json":
        return JsonResponse(
            {"error": "Ожидается application/json."}, status=HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
        )
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Некорректный JSON."}, status=HTTPStatus.BAD_REQUEST)
    if not isinstance(data, dict) or ("skill_id" in data) == ("name" in data):
        return JsonResponse(
            {"error": "Передайте skill_id или name."}, status=HTTPStatus.BAD_REQUEST,
        )

    created = False
    if "skill_id" in data:
        skill_id = data["skill_id"]
        if (
            isinstance(skill_id, bool)
            or not isinstance(skill_id, (str, int))
            or not str(skill_id).isascii()
            or not str(skill_id).isdigit()
            or len(str(skill_id)) > len(str(BIGINT_MAX))
            or not 0 < int(skill_id) <= BIGINT_MAX
        ):
            return JsonResponse({"error": "Некорректный skill_id."}, status=HTTPStatus.BAD_REQUEST)
        skill = get_object_or_404(Skill, id=int(skill_id))
    else:
        name = data["name"]
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > NAME_MAX_LENGTH:
            return JsonResponse(
                {"error": f"Название должно содержать от 1 до {NAME_MAX_LENGTH} символов."},
                status=HTTPStatus.BAD_REQUEST,
            )
        name = name.strip()
        skill, created = Skill.objects.get_or_create(name__iexact=name, defaults={"name": name})

    added = not request.user.skills.filter(pk=skill.pk).exists()
    request.user.skills.add(skill)
    return JsonResponse({
        "id": skill.pk, "name": skill.name, "skill_id": skill.pk,
        "created": created, "added": added,
        "remove_url": reverse("users:skill_remove", args=[user_id, skill.id]),
    })


@require_POST
@login_required
def skill_remove(request, user_id, skill_id):
    error = check_owner(request, user_id)
    if error is not None:
        return error
    if skill_id > BIGINT_MAX:
        return JsonResponse({"error": "Навык не найден."}, status=HTTPStatus.NOT_FOUND)
    skill = get_object_or_404(Skill, id=skill_id)
    if not request.user.skills.filter(pk=skill.pk).exists():
        return JsonResponse({"error": "Навык не добавлен в профиль."}, status=HTTPStatus.NOT_FOUND)
    request.user.skills.remove(skill)
    return JsonResponse({"status": "ok"})
