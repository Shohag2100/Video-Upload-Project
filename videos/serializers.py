from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Video, VideoReport, VideoLike, VideoDislike
from django.contrib.auth import authenticate
import re


class UserSerializer(serializers.ModelSerializer):
    """Serializer for basic user information"""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'date_joined']


class VideoSerializer(serializers.ModelSerializer):
    """Serializer for Video model"""
    user = UserSerializer(read_only=True)
    video_file_url = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()
    user_has_liked = serializers.SerializerMethodField()
    user_has_disliked = serializers.SerializerMethodField()
    user_has_reported = serializers.SerializerMethodField()
    
    class Meta:
        model = Video
        fields = [
            'id', 'title', 'description', 'video_file', 'video_file_url',
            'uploaded_at', 'user', 'likes', 'dislikes', 'reports', 'views',
            'is_active', 'thumbnail', 'is_owner', 'user_has_liked', 
            'user_has_disliked', 'user_has_reported'
        ]
        read_only_fields = ['uploaded_at', 'user', 'likes', 'dislikes', 'reports', 'views']
    
    def get_video_file_url(self, obj):
        """Return the full URL of the video file"""
        if obj.video_file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.video_file.url)
            return obj.video_file.url
        return None
    
    def get_is_owner(self, obj):
        """Check if the current user is the owner of the video"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.user == request.user
        return False
    
    def get_user_has_liked(self, obj):
        """Check if the current user has liked this video"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return VideoLike.objects.filter(video=obj, user=request.user).exists()
        return False
    
    def get_user_has_disliked(self, obj):
        """Check if the current user has disliked this video"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return VideoDislike.objects.filter(video=obj, user=request.user).exists()
        return False
    
    def get_user_has_reported(self, obj):
        """Check if the current user has reported this video"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return VideoReport.objects.filter(video=obj, user=request.user).exists()
        return False


class VideoUploadSerializer(serializers.ModelSerializer):
    """Serializer for video upload with basic validation"""
    
    class Meta:
        model = Video
        fields = ['title', 'description', 'video_file', 'thumbnail']
    
    def validate_title(self, value):
        """Validate video title"""
        if not value or not value.strip():
            raise serializers.ValidationError("Title cannot be empty.")
        
        if len(value.strip()) < 3:
            raise serializers.ValidationError("Title must be at least 3 characters long.")
        
        return value.strip()
    
    def validate_description(self, value):
        """Validate video description"""
        if not value or not value.strip():
            raise serializers.ValidationError("Description cannot be empty.")
        
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Description must be at least 10 characters long.")
        
        return value.strip()
    
    def validate_video_file(self, value):
        """Validate video file"""
        if not value:
            raise serializers.ValidationError("Video file is required.")
        
        # Check file size (100MB limit)
        max_size = 100 * 1024 * 1024  # 100MB in bytes
        if value.size > max_size:
            raise serializers.ValidationError("File size cannot exceed 100MB.")
        
        return value


class VideoReportSerializer(serializers.ModelSerializer):
    """Serializer for video reports"""
    user = UserSerializer(read_only=True)
    video_title = serializers.CharField(source='video.title', read_only=True)
    
    class Meta:
        model = VideoReport
        fields = ['id', 'video', 'video_title', 'user', 'reason', 'reported_at']
        read_only_fields = ['reported_at', 'user']
    
    def validate_reason(self, value):
        """Validate report reason"""
        if not value or not value.strip():
            raise serializers.ValidationError("Reason cannot be empty.")
        
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Reason must be at least 10 characters long.")
        
        return value.strip()


class VideoLikeSerializer(serializers.ModelSerializer):
    """Serializer for video likes"""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = VideoLike
        fields = ['id', 'video', 'user', 'liked_at']
        read_only_fields = ['liked_at', 'user']


class VideoDislikeSerializer(serializers.ModelSerializer):
    """Serializer for video dislikes"""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = VideoDislike
        fields = ['id', 'video', 'user', 'disliked_at']
        read_only_fields = ['disliked_at', 'user']


# Serializer for user registration
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password2')

    def validate_username(self, value):
        """Validate username"""
        if not value or not value.strip():
            raise serializers.ValidationError("Username cannot be empty.")
        
        if len(value) < 3:
            raise serializers.ValidationError("Username must be at least 3 characters long.")
        
        # Check if username already exists
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        
        return value
    
    def validate_email(self, value):
        """Validate email"""
        if not value or not value.strip():
            raise serializers.ValidationError("Email cannot be empty.")
        
        # Check if email already exists
        if User.objects.filter(email=value.lower()).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        
        return value.lower()
    
    def validate_password(self, value):
        """Validate password"""
        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters long.")
        
        return value

    def validate(self, data):
        """Validate password confirmation"""
        if data['password'] != data['password2']:
            raise serializers.ValidationError("Passwords do not match.")
        return data

    def create(self, validated_data):
        """Create user"""
        # Remove password2 from validated_data as it's not needed for user creation
        validated_data.pop('password2', None)
        
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password']
        )
        return user


# Serializer for user login
class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)

    def validate_username(self, value):
        """Validate username"""
        if not value or not value.strip():
            raise serializers.ValidationError("Username cannot be empty.")
        return value.strip()
    
    def validate_password(self, value):
        """Validate password"""
        if not value:
            raise serializers.ValidationError("Password cannot be empty.")
        return value

    def validate(self, data):
        """Authenticate user"""
        username = data.get('username')
        password = data.get('password')

        if username and password:
            user = authenticate(username=username, password=password)
            if user:
                if not user.is_active:
                    raise serializers.ValidationError("User account is disabled.")
                return user
            raise serializers.ValidationError("Invalid username or password.")
        raise serializers.ValidationError("Username and password are required.")