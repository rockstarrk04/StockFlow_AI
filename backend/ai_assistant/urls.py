from django.urls import path

from .views import AssistantChatView

urlpatterns = [
    path(
        'ai-assistant/chat/',
        AssistantChatView.as_view(),
        name='business-ai-assistant-chat',
    ),
]
