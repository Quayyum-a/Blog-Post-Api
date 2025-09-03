from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.urls import reverse
from blog_project.models import Post

User = get_user_model()


class AuthAndPostFlowTests(APITestCase):
    def setUp(self):
        self.register_url = "/auth/users/"
        self.token_url = "/api/token/"
        self.posts_url = "/api/posts/"

    def test_user_register_login_create_and_list_posts(self):
        # Register
        reg_payload = {
            "username": "alice",
            "password": "StrongPass123!",
            "re_password": "StrongPass123!",
        }
        r = self.client.post(self.register_url, reg_payload, format='json')
        self.assertIn(r.status_code, (status.HTTP_201_CREATED, status.HTTP_200_OK))

        # Obtain JWT
        token_payload = {"username": "alice", "password": "StrongPass123!"}
        t = self.client.post(self.token_url, token_payload, format='json')
        self.assertEqual(t.status_code, status.HTTP_200_OK)
        access = t.data.get("access")
        self.assertTrue(access)

        # Create a post (auth required)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        p = self.client.post(self.posts_url, {"title": "My first post", "content": "Hello world"}, format='json')
        self.assertEqual(p.status_code, status.HTTP_201_CREATED)
        self.assertEqual(p.data["title"], "My first post")
        self.assertEqual(p.data["author_username"], "alice")

        # List posts (public)
        self.client.credentials()  # remove auth
        l = self.client.get(self.posts_url)
        self.assertEqual(l.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(l.data), 1)

    def test_user_can_create_multiple_posts_and_get_all(self):
        # Register user
        reg_payload = {
            "username": "bob",
            "password": "AnotherStrong123!",
            "re_password": "AnotherStrong123!",
        }
        r = self.client.post(self.register_url, reg_payload, format='json')
        self.assertIn(r.status_code, (status.HTTP_201_CREATED, status.HTTP_200_OK))

        # Login to get JWT
        token_payload = {"username": "bob", "password": "AnotherStrong123!"}
        t = self.client.post(self.token_url, token_payload, format='json')
        self.assertEqual(t.status_code, status.HTTP_200_OK)
        access = t.data.get("access")
        self.assertTrue(access)

        # Create multiple posts
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        titles = ["Post 1", "Post 2", "Post 3"]
        for i, title in enumerate(titles, start=1):
            resp = self.client.post(self.posts_url, {"title": title, "content": f"Content {i}"}, format='json')
            self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
            self.assertEqual(resp.data["title"], title)
            self.assertEqual(resp.data["author_username"], "bob")

        # Public can get all posts and count matches
        self.client.credentials()
        l = self.client.get(self.posts_url)
        self.assertEqual(l.status_code, status.HTTP_200_OK)
        # Filter by author_username to ensure we have exactly 3 by bob
        bobs_posts = [p for p in l.data if p.get("author_username") == "bob"]
        self.assertEqual(len(bobs_posts), 3)
        
    def test_unauthenticated_post_creation_fails(self):
        """Test that unauthenticated users cannot create posts"""
        response = self.client.post(
            self.posts_url, 
            {"title": "Unauthenticated Post", "content": "Should fail"}, 
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_post_creation_with_invalid_data(self):
        """Test post creation with invalid data"""
        # Register and login
        self.client.post(
            self.register_url,
            {"username": "testuser", "password": "testpass123", "re_password": "testpass123"},
            format='json'
        )
        token = self.client.post(
            self.token_url,
            {"username": "testuser", "password": "testpass123"},
            format='json'
        ).data.get("access")
        
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        
        # Test empty title
        response = self.client.post(
            self.posts_url,
            {"title": "", "content": "Content"},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Test empty content
        response = self.client.post(
            self.posts_url,
            {"title": "Title", "content": ""},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_post_ordering(self):
        """Test that posts are ordered by creation date (newest first)"""
        # Create test user and get token
        self.client.post(
            self.register_url,
            {"username": "testuser2", "password": "testpass123", "re_password": "testpass123"},
            format='json'
        )
        token = self.client.post(
            self.token_url,
            {"username": "testuser2", "password": "testpass123"},
            format='json'
        ).data.get("access")
        
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        
        # Create two posts
        post1 = self.client.post(
            self.posts_url,
            {"title": "First Post", "content": "First content"},
            format='json'
        ).data
        
        post2 = self.client.post(
            self.posts_url,
            {"title": "Second Post", "content": "Second content"},
            format='json'
        ).data
        
        # Get all posts (should be ordered by created_at desc)
        self.client.credentials()
        response = self.client.get(self.posts_url)
        
        # The most recent post should be first
        self.assertEqual(response.data[0]["id"], post2["id"])
        self.assertEqual(response.data[1]["id"], post1["id"])
    
    def test_authentication_with_invalid_credentials(self):
        """Test authentication with invalid credentials"""
        # Try to get token with invalid credentials
        response = self.client.post(
            self.token_url,
            {"username": "nonexistent", "password": "wrongpassword"},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
    def test_duplicate_username_registration(self):
        """Test that duplicate usernames cannot be registered"""
        # First registration
        response1 = self.client.post(
            self.register_url,
            {"username": "duplicate", "password": "testpass123", "re_password": "testpass123"},
            format='json'
        )
        self.assertIn(response1.status_code, (status.HTTP_201_CREATED, status.HTTP_200_OK))
        
        # Second registration with same username
        response2 = self.client.post(
            self.register_url,
            {"username": "duplicate", "password": "anotherpass123", "re_password": "anotherpass123"},
            format='json'
        )
        self.assertEqual(response2.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response2.data)
