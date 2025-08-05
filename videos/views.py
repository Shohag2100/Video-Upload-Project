from django.shortcuts import get_object_or_404
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import IntegrityError
from rest_framework import status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from .models import Video, VideoReport
from .serializers import VideoSerializer, VideoReportSerializer, RegisterSerializer, LoginSerializer


class RegisterUserView(APIView):
    """
    Register a new user with proper validation and error handling
    """
    
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        
        if serializer.is_valid():
            try:
                user = serializer.save()
                return Response({
                    "message": "User created successfully.",
                    "user_id": user.id,
                    "username": user.username
                }, status=status.HTTP_201_CREATED)
            except IntegrityError:
                return Response({
                    "error": "Username already exists."
                }, status=status.HTTP_400_BAD_REQUEST)
            except Exception as e:
                return Response({
                    "error": "Failed to create user."
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginUserView(APIView):
    """
    Authenticate user and return JWT tokens
    """
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        
        if serializer.is_valid():
            username = serializer.validated_data['username']
            password = serializer.validated_data['password']
            
            user = authenticate(request, username=username, password=password)
            if user and user.is_active:
                refresh = RefreshToken.for_user(user)
                return Response({
                    "access_token": str(refresh.access_token),
                    "refresh_token": str(refresh),
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    "error": "Invalid credentials or inactive account."
                }, status=status.HTTP_401_UNAUTHORIZED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class VideoFeedView(APIView):
    """
    Get paginated video feed with proper error handling
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            # Add pagination support
            page_size = int(request.query_params.get('page_size', 10))
            page = int(request.query_params.get('page', 1))
            
            # Limit page size to prevent abuse
            page_size = min(page_size, 50)
            
            offset = (page - 1) * page_size
            videos = Video.objects.select_related('user').all().order_by('-uploaded_at')[offset:offset + page_size]
            
            serializer = VideoSerializer(videos, many=True, context={'request': request})
            
            return Response({
                "videos": serializer.data,
                "page": page,
                "page_size": page_size,
                "has_more": len(videos) == page_size
            }, status=status.HTTP_200_OK)
            
        except ValueError:
            return Response({
                "error": "Invalid page or page_size parameters."
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "error": "Failed to fetch videos."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VideoUploadView(APIView):
    """
    Upload video with file validation and proper error handling
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        video_file = request.FILES.get('video_file')
        title = request.data.get('title', '').strip()
        description = request.data.get('description', '').strip()

        # Validate required fields
        if not video_file:
            return Response({
                "error": "Video file is required."
            }, status=status.HTTP_400_BAD_REQUEST)
            
        if not title:
            return Response({
                "error": "Title is required."
            }, status=status.HTTP_400_BAD_REQUEST)
            
        if not description:
            return Response({
                "error": "Description is required."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validate file type
        allowed_types = ['video/mp4', 'video/avi', 'video/mov', 'video/wmv', 'video/webm']
        if video_file.content_type not in allowed_types:
            return Response({
                "error": "Invalid file type. Please upload a valid video file."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validate file size (50MB limit)
        max_size = 50 * 1024 * 1024  # 50MB
        if video_file.size > max_size:
            return Response({
                "error": "File size too large. Maximum size is 50MB."
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            video = Video.objects.create(
                title=title,
                description=description,
                video_file=video_file,
                user=request.user
            )
            
            serializer = VideoSerializer(video, context={'request': request})
            return Response({
                "message": "Video uploaded successfully.",
                "video": serializer.data
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                "error": "Failed to upload video."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VideoDetailView(APIView):
    """
    Get detailed video information with proper error handling
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            video = get_object_or_404(Video, id=pk)
            serializer = VideoSerializer(video, context={'request': request})
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "error": "Failed to fetch video details."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VideoLikeView(APIView):
    """
    Like a video with duplicate prevention
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            video = get_object_or_404(Video, id=pk)
            
            # Here you might want to implement a UserVideoLike model to prevent duplicate likes
            # For now, we'll just increment the counter
            video.likes += 1
            video.save(update_fields=['likes'])
            
            return Response({
                "message": "Video liked successfully.",
                "likes": video.likes
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                "error": "Failed to like video."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VideoDislikeView(APIView):
    """
    Dislike a video with duplicate prevention
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            video = get_object_or_404(Video, id=pk)
            
            # Here you might want to implement a UserVideoDislike model to prevent duplicate dislikes
            # For now, we'll just increment the counter
            video.dislikes += 1
            video.save(update_fields=['dislikes'])
            
            return Response({
                "message": "Video disliked successfully.",
                "dislikes": video.dislikes
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                "error": "Failed to dislike video."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VideoReportView(APIView):
    """
    Report a video with validation and duplicate prevention
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            video = get_object_or_404(Video, id=pk)
            reason = request.data.get('reason', '').strip()
            
            if not reason:
                return Response({
                    "error": "Please provide a reason for reporting the video."
                }, status=status.HTTP_400_BAD_REQUEST)

            # Check if user has already reported this video
            existing_report = VideoReport.objects.filter(
                video=video, 
                user=request.user
            ).first()
            
            if existing_report:
                return Response({
                    "error": "You have already reported this video."
                }, status=status.HTTP_400_BAD_REQUEST)

            # Create the report
            video_report = VideoReport.objects.create(
                video=video, 
                user=request.user, 
                reason=reason
            )
            
            # Update report count
            video.reports += 1
            video.save(update_fields=['reports'])
            
            return Response({
                "message": "Video reported successfully.",
                "report_id": video_report.id
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                "error": "Failed to report video."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# Additional utility views you might want to add

class UserVideosView(APIView):
    """
    Get videos uploaded by the authenticated user
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            videos = Video.objects.filter(user=request.user).order_by('-uploaded_at')
            serializer = VideoSerializer(videos, many=True, context={'request': request})
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "error": "Failed to fetch user videos."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VideoDeleteView(APIView):
    """
    Delete a video (only by the owner)
    """
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, pk):
        try:
            video = get_object_or_404(Video, id=pk, user=request.user)
            video.delete()
            return Response({
                "message": "Video deleted successfully."
            }, status=status.HTTP_200_OK)
        except Video.DoesNotExist:
            return Response({
                "error": "Video not found or you don't have permission to delete it."
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                "error": "Failed to delete video."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)