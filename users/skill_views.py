import json

from django.http import JsonResponse

from skills.models import Skill


def method_error(method):
    response = JsonResponse({"error": "Метод не разрешён."}, status=405)
    response["Allow"] = method
    return response


def check_owner(request, user_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Необходим вход в аккаунт."}, status=401)
    if request.user.pk != user_id:
        return JsonResponse({"error": "Можно изменять только свои навыки."}, status=403)
    return None


def skill_search(request):
    if request.method != "GET":
        return method_error("GET")
    query = request.GET.get("q", "").strip()
    skills = []
    if query:
        skills = list(Skill.objects.filter(name__istartswith=query).values("id", "name")[:10])
    return JsonResponse(skills, safe=False)


def skill_add(request, user_id):
    if request.method != "POST":
        return method_error("POST")
    error = check_owner(request, user_id)
    if error is not None:
        return error
    if request.content_type != "application/json":
        return JsonResponse({"error": "Ожидается application/json."}, status=415)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Некорректный JSON."}, status=400)
    if not isinstance(data, dict) or ("skill_id" in data) == ("name" in data):
        return JsonResponse({"error": "Передайте skill_id или name."}, status=400)

    created = False
    if "skill_id" in data:
        skill_id = data["skill_id"]
        if (
            isinstance(skill_id, bool)
            or not isinstance(skill_id, (str, int))
            or not str(skill_id).isascii()
            or not str(skill_id).isdigit()
            or len(str(skill_id)) > 19
            or not 0 < int(skill_id) <= 9223372036854775807
        ):
            return JsonResponse({"error": "Некорректный skill_id."}, status=400)
        skill = Skill.objects.filter(pk=int(skill_id)).first()
        if skill is None:
            return JsonResponse({"error": "Навык не найден."}, status=404)
    else:
        name = data["name"]
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 124:
            return JsonResponse(
                {"error": "Название должно содержать от 1 до 124 символов."}, status=400
            )
        name = name.strip()
        # get_or_create повторяет поиск при конфликте уникального индекса Lower(name).
        skill, created = Skill.objects.get_or_create(name__iexact=name, defaults={"name": name})

    added = not request.user.skills.filter(pk=skill.pk).exists()
    request.user.skills.add(skill)
    return JsonResponse({
        "id": skill.pk, "name": skill.name, "skill_id": skill.pk,
        "created": created, "added": added,
    })


def skill_remove(request, user_id, skill_id):
    if request.method != "POST":
        return method_error("POST")
    error = check_owner(request, user_id)
    if error is not None:
        return error
    if skill_id > 9223372036854775807:
        return JsonResponse({"error": "Навык не найден."}, status=404)
    skill = Skill.objects.filter(pk=skill_id).first()
    if skill is None:
        return JsonResponse({"error": "Навык не найден."}, status=404)
    if not request.user.skills.filter(pk=skill.pk).exists():
        return JsonResponse({"error": "Навык не добавлен в профиль."}, status=404)
    request.user.skills.remove(skill)
    return JsonResponse({"status": "ok"})
