from django.urls import path

from .views import CommentCreateView, HomeView, PostDetailView, SubscribeView

app_name = 'blog'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('blog/<slug:slug>/', PostDetailView.as_view(), name='detail'),
    path('blog/<slug:slug>/comment/', CommentCreateView.as_view(), name='comment'),
    path('subscribe/', SubscribeView.as_view(), name='subscribe'),
]
