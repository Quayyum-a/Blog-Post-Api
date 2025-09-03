from django.db import models
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.decorators import permission_classes, api_view
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from blog_project.models import Post
from blog_project.serializers import PostSerializer
from rest_framework.generics import get_object_or_404


User = get_user_model()

@api_view(['GET', 'POST'])
@permission_classes([])
def posts_view(request):
    # Handle creating a new post (authenticated users only)
    if request.method == 'POST':
        # Require authentication for creating posts
        if not request.user or not request.user.is_authenticated:
            return Response({"detail": "Authentication credentials were not provided."}, status=status.HTTP_401_UNAUTHORIZED)
        serializer = PostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        author = get_object_or_404(User, pk=request.user.pk)
        post = Post.objects.create(
            title=serializer.validated_data['title'],
            content=serializer.validated_data['content'],
            author=author,
        )
        return Response(PostSerializer(post).data, status=status.HTTP_201_CREATED)

    # Handle listing posts (public: permission overridden below for GET)
    posts = Post.objects.select_related('author').order_by('-created_at')
    data = PostSerializer(posts, many=True).data
    return Response(data, status=status.HTTP_200_OK)


