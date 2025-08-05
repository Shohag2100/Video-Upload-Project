from django.urls import path
from .views import (
    RegisterUserView, LoginUserView, VideoFeedView, VideoUploadView, 
    VideoDetailView, VideoLikeView, VideoDislikeView, VideoReportView,
    UserVideosView, VideoDeleteView
)

urlpatterns = [
    path('api/register/', RegisterUserView.as_view(), name='register'),
    path('api/login/', LoginUserView.as_view(), name='login'),
    path('api/videos/', VideoFeedView.as_view(), name='video_feed'),
    path('api/video/upload/', VideoUploadView.as_view(), name='upload_video'),
    path('api/video/<int:pk>/', VideoDetailView.as_view(), name='video_detail'),
    path('api/video/<int:pk>/like/', VideoLikeView.as_view(), name='like_video'),
    path('api/video/<int:pk>/dislike/', VideoDislikeView.as_view(), name='dislike_video'),
    path('api/video/<int:pk>/report/', VideoReportView.as_view(), name='report_video'),
    path('api/video/<int:pk>/delete/', VideoDeleteView.as_view(), name='delete_video'),
    path('api/my-videos/', UserVideosView.as_view(), name='user_videos'),
]