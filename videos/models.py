from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator, MinLengthValidator
from django.utils import timezone
import os


def video_upload_path(instance, filename):
    """Generate upload path for video files"""
    # Get file extension
    ext = filename.split('.')[-1]
    # Create filename with user id and timestamp
    filename = f"user_{instance.user.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
    # Return the upload path
    return os.path.join('videos', str(instance.user.id), filename)


class Video(models.Model):
    """Model for storing video information"""
    title = models.CharField(max_length=255)
    description = models.TextField()
    video_file = models.FileField(upload_to='videos/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='videos')
    likes = models.IntegerField(default=0)
    dislikes = models.IntegerField(default=0)
    reports = models.IntegerField(default=0)
    
    # New fields - add these gradually
    thumbnail = models.ImageField(upload_to='thumbnails/', null=True, blank=True)
    views = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    file_size = models.PositiveIntegerField(null=True, blank=True)
    duration = models.PositiveIntegerField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        """Override save to set file size"""
        if self.video_file and not self.file_size:
            self.file_size = self.video_file.size
        super().save(*args, **kwargs)
    
    def increment_views(self):
        """Increment view count"""
        self.views += 1
        self.save(update_fields=['views'])


class VideoLike(models.Model):
    """Model for tracking video likes"""
    video = models.ForeignKey(
        Video,
        on_delete=models.CASCADE,
        related_name='video_likes'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='liked_videos'
    )
    liked_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['video', 'user']
        indexes = [
            models.Index(fields=['video', 'user']),
            models.Index(fields=['user', '-liked_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} liked {self.video.title}"


class VideoDislike(models.Model):
    """Model for tracking video dislikes"""
    video = models.ForeignKey(
        Video,
        on_delete=models.CASCADE,
        related_name='video_dislikes'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='disliked_videos'
    )
    disliked_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['video', 'user']
        indexes = [
            models.Index(fields=['video', 'user']),
            models.Index(fields=['user', '-disliked_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} disliked {self.video.title}"


class VideoReport(models.Model):
    """Model for storing video reports"""
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    reason = models.TextField()
    reported_at = models.DateTimeField(auto_now_add=True, null=True)
    
    def __str__(self):
        return f"Report for {self.video.title} by {self.user.username}"


class VideoView(models.Model):
    """Model for tracking video views with user information"""
    video = models.ForeignKey(
        Video,
        on_delete=models.CASCADE,
        related_name='video_views'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='video_views'
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the viewer"
    )
    user_agent = models.TextField(
        blank=True,
        help_text="User agent string"
    )
    viewed_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the video was viewed"
    )
    watch_time = models.PositiveIntegerField(
        default=0,
        help_text="Watch time in seconds"
    )
    
    class Meta:
        indexes = [
            models.Index(fields=['video', '-viewed_at']),
            models.Index(fields=['user', '-viewed_at']),
            models.Index(fields=['-viewed_at']),
        ]
    
    def __str__(self):
        user_info = self.user.username if self.user else f"Anonymous ({self.ip_address})"
        return f"{user_info} viewed {self.video.title}"


class VideoComment(models.Model):
    """Model for video comments"""
    video = models.ForeignKey(
        Video,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='video_comments'
    )
    content = models.TextField(
        validators=[MinLengthValidator(1)],
        max_length=1000,
        help_text="Comment content"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(
        default=True,
        help_text="Whether the comment is active"
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
        help_text="Parent comment for replies"
    )
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['video', '-created_at']),
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['parent']),
        ]
    
    def __str__(self):
        return f"Comment by {self.user.username} on {self.video.title}"
    
    @property
    def is_reply(self):
        """Check if this is a reply to another comment"""
        return self.parent is not None


class UserProfile(models.Model):
    """Extended user profile model"""
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    bio = models.TextField(
        max_length=500,
        blank=True,
        help_text="User biography"
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        help_text="User avatar image"
    )
    date_of_birth = models.DateField(
        null=True,
        blank=True,
        help_text="User's date of birth"
    )
    country = models.CharField(
        max_length=100,
        blank=True,
        help_text="User's country"
    )
    website = models.URLField(
        blank=True,
        help_text="User's website"
    )
    is_verified = models.BooleanField(
        default=False,
        help_text="Whether the user is verified"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Profile of {self.user.username}"
    
    @property
    def total_videos(self):
        """Get total number of videos uploaded by user"""
        return self.user.videos.filter(is_active=True).count()
    
    @property
    def total_likes_received(self):
        """Get total likes received on all user's videos"""
        return sum(video.likes for video in self.user.videos.all())
    
    @property
    def total_views_received(self):
        """Get total views received on all user's videos"""
        return sum(video.views for video in self.user.videos.all())