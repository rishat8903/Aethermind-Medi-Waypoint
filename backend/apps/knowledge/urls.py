from django.urls import path

from .article_views import (
    KnowledgeArticleDetailView,
    KnowledgeArticleListCreateView,
    KnowledgeArticleTestSearchView,
)
from .views import (
    KnowledgeDocumentApproveView,
    KnowledgeDocumentDetailView,
    KnowledgeDocumentListView,
    KnowledgeDocumentRetireView,
    KnowledgeDocumentRetryView,
    KnowledgeSearchView,
)

urlpatterns = [
    path("documents", KnowledgeDocumentListView.as_view(), name="knowledge-documents"),
    path("documents/<uuid:public_id>", KnowledgeDocumentDetailView.as_view(), name="knowledge-document-detail"),
    path("documents/<uuid:public_id>/approve", KnowledgeDocumentApproveView.as_view(), name="knowledge-document-approve"),
    path("documents/<uuid:public_id>/retire", KnowledgeDocumentRetireView.as_view(), name="knowledge-document-retire"),
    path("documents/<uuid:public_id>/retry", KnowledgeDocumentRetryView.as_view(), name="knowledge-document-retry"),
    path("search", KnowledgeSearchView.as_view(), name="knowledge-search"),
    path("articles", KnowledgeArticleListCreateView.as_view(), name="knowledge-articles"),
    path("articles/<uuid:public_id>", KnowledgeArticleDetailView.as_view(), name="knowledge-article-detail"),
    path("articles/test-search", KnowledgeArticleTestSearchView.as_view(), name="knowledge-article-test-search"),
]
