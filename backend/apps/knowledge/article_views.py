from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.selectors import active_memberships
from apps.common.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.knowledge.article_rules import compute_article_hash, search_facility_articles, validate_article_text
from apps.knowledge.models import KnowledgeArticle
from apps.organizations.models import Facility


def _article_scope(user) -> tuple[bool, list[int]]:
    memberships = list(active_memberships(user))
    if user.is_superuser or any(m.role == "platform_admin" for m in memberships):
        return True, []
    fac_ids = [m.facility_id for m in memberships if m.facility_id and m.role == "facility_admin"]
    if not fac_ids:
        raise PermissionDeniedError("Admin access required.")
    return False, fac_ids


class KnowledgeArticleSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    facility_id = serializers.UUIDField(source="facility.public_id", read_only=True)
    facility_name = serializers.CharField(source="facility.name", read_only=True)

    class Meta:
        model = KnowledgeArticle
        fields = [
            "id",
            "facility_id",
            "facility_name",
            "title",
            "answer",
            "category",
            "language",
            "enabled",
            "updated_at",
        ]


class KnowledgeArticleInputSerializer(serializers.Serializer):
    facility_id = serializers.UUIDField(required=False)
    title = serializers.CharField(max_length=200)
    answer = serializers.CharField()
    category = serializers.ChoiceField(choices=KnowledgeArticle.CATEGORY_CHOICES, default="general")
    language = serializers.CharField(max_length=5, default="bn")
    enabled = serializers.BooleanField(default=True)


class KnowledgeArticleListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        is_plat, fac_ids = _article_scope(request.user)
        qs = KnowledgeArticle.objects.select_related("facility")
        if not is_plat:
            qs = qs.filter(facility_id__in=fac_ids)
        fac_param = request.query_params.get("facility_id")
        if fac_param:
            qs = qs.filter(facility__public_id=fac_param)
        return Response({"results": KnowledgeArticleSerializer(qs, many=True).data})

    def post(self, request):
        is_plat, fac_ids = _article_scope(request.user)
        ser = KnowledgeArticleInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data

        if d.get("facility_id"):
            facility = Facility.objects.filter(public_id=d["facility_id"]).first()
        elif not is_plat and fac_ids:
            facility = Facility.objects.filter(pk=fac_ids[0]).first()
        else:
            facility = None
        if not facility:
            raise ValidationError("facility_id is required.")
        if not is_plat and facility.pk not in fac_ids:
            raise PermissionDeniedError("Cannot create articles for another facility.")

        validate_article_text(d["title"], d["answer"])
        art = KnowledgeArticle.objects.create(
            facility=facility,
            title=d["title"],
            answer=d["answer"],
            category=d["category"],
            language=d["language"],
            enabled=d["enabled"],
            content_hash=compute_article_hash(d["title"], d["answer"]),
        )
        return Response(KnowledgeArticleSerializer(art).data, status=status.HTTP_201_CREATED)


class KnowledgeArticleDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, public_id):
        is_plat, fac_ids = _article_scope(request.user)
        art = KnowledgeArticle.objects.select_related("facility").filter(public_id=public_id).first()
        if not art:
            raise NotFoundError("Article not found.")
        if not is_plat and art.facility_id not in fac_ids:
            raise PermissionDeniedError("Cannot edit another facility's article.")

        title = request.data.get("title", art.title)
        answer = request.data.get("answer", art.answer)
        validate_article_text(title, answer)
        art.title = title
        art.answer = answer
        if "category" in request.data:
            art.category = request.data["category"]
        if "language" in request.data:
            art.language = request.data["language"]
        if "enabled" in request.data:
            art.enabled = bool(request.data["enabled"])
        art.content_hash = compute_article_hash(art.title, art.answer)
        art.save()
        return Response(KnowledgeArticleSerializer(art).data)

    def delete(self, request, public_id):
        is_plat, fac_ids = _article_scope(request.user)
        art = KnowledgeArticle.objects.filter(public_id=public_id).first()
        if not art:
            raise NotFoundError("Article not found.")
        if not is_plat and art.facility_id not in fac_ids:
            raise PermissionDeniedError("Cannot delete another facility's article.")
        art.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class KnowledgeArticleTestSearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        is_plat, fac_ids = _article_scope(request.user)
        q = request.query_params.get("q", "")
        fac_param = request.query_params.get("facility_id")
        facility_pk = None
        if fac_param:
            fac = Facility.objects.filter(public_id=fac_param).first()
            if fac and (is_plat or fac.pk in fac_ids):
                facility_pk = fac.pk
        elif not is_plat and fac_ids:
            facility_pk = fac_ids[0]
        return Response({"results": search_facility_articles(q, facility_id=facility_pk, limit=5)})
