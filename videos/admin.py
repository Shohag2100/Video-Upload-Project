from django.contrib import admin
from .models import Video, VideoReport

# Register the Video model
admin.site.register(Video)

# Register the VideoReport model
admin.site.register(VideoReport)
