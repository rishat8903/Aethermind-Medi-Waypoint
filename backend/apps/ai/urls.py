from django.urls import path
from .views import AssistantCommandView, AssistantExecuteView

urlpatterns = [
    path("assistant/command", AssistantCommandView.as_view(), name="ai-assistant-command"),
    path("assistant/execute", AssistantExecuteView.as_view(), name="ai-assistant-execute"),
]
