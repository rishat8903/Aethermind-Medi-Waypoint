from django.conf import settings
from rest_framework import permissions, serializers, views
from rest_framework.response import Response

from apps.common.exceptions import ProviderUnavailableError

from .assistant import execute_confirmed_action, process_assistant_command


class AssistantCommandSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=800)
    role_area = serializers.ChoiceField(choices=["patient", "clinical"])
    locale = serializers.ChoiceField(choices=["bn", "en"], required=False, default="en")
    current_path = serializers.CharField(required=False, allow_blank=True, max_length=300, default="")
    history = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list,
        max_length=10,
    )


class AssistantExecuteSerializer(serializers.Serializer):
    role_area = serializers.ChoiceField(choices=["patient", "clinical"])
    action_type = serializers.CharField(max_length=80)
    params = serializers.DictField(required=False, default=dict)
    locale = serializers.ChoiceField(choices=["bn", "en"], required=False, default="en")


class AssistantCommandView(views.APIView):
    """Musa'id AI voice/text command interpreter (Patient & Clinician dashboards only)."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        ser = AssistantCommandSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        result = process_assistant_command(
            user=request.user,
            text=data["text"],
            role_area=data["role_area"],
            locale=data.get("locale", "en"),
            current_path=data.get("current_path", ""),
            history=data.get("history", []),
        )
        return Response(result)


class AssistantExecuteView(views.APIView):
    """Execute an explicitly user-confirmed Tier-2 Musa'id AI action."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        ser = AssistantExecuteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        result = execute_confirmed_action(
            user=request.user,
            request=request,
            role_area=data["role_area"],
            action_type=data["action_type"],
            params=data.get("params", {}),
            locale=data.get("locale", "en"),
        )
        return Response(result)


class AssistantVoiceView(views.APIView):
    """Vapi web-call credentials for Musa'id voice: Vapi only hears and speaks, Musa'id decides the reply."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not settings.VAPI_PUBLIC_KEY or not settings.VAPI_ASSISTANT_ID:
            raise ProviderUnavailableError("Voice is not available right now. You can type your command instead.")
        # The public key is safe in the browser (Vapi restricts it by allowed origins).
        return Response({"public_key": settings.VAPI_PUBLIC_KEY, "assistant_id": settings.VAPI_ASSISTANT_ID})
