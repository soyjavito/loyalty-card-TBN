"""
Backend API Tests for New Features - The Balance Nation Loyalty App
Tests: Level deletion with reordering, Badge validation, Users with badges_count and nivel_nombre
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestLevelDeletionReordering:
    """Test level deletion with automatic reordering"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get admin token for authenticated requests"""
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "admin@pilates.studio",
                "password": "admin123"
            }
        )
        self.token = login_response.json()["token"]
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def test_delete_level_reorders_remaining(self):
        """Test that deleting a level reorders remaining levels consecutively"""
        # Get initial levels
        initial_response = requests.get(f"{BASE_URL}/api/levels/", headers=self.headers)
        initial_levels = initial_response.json()
        initial_count = len(initial_levels)
        print(f"Initial levels count: {initial_count}")
        
        # Create 3 test levels with specific orden values
        test_levels = []
        for i, orden in enumerate([100, 101, 102]):
            level_data = {
                "nombre": f"TEST_ReorderLevel_{i}",
                "color_bg": "linear-gradient(135deg, #E6DACE 0%, #D4C5B5 100%)",
                "color_text": "#5C4D3C",
                "color_border": "#C7B299",
                "min_checkins": 1000 + i * 10,
                "orden": orden,
                "checkins_requeridos": 4,
                "descripcion_tarjeta": f"Test level {i}"
            }
            response = requests.post(f"{BASE_URL}/api/levels/", headers=self.headers, json=level_data)
            assert response.status_code == 200, f"Failed to create test level: {response.text}"
            test_levels.append(response.json())
        
        print(f"Created 3 test levels with orden: 100, 101, 102")
        
        # Delete the middle level (orden 101)
        middle_level_id = test_levels[1]["level_id"]
        delete_response = requests.delete(f"{BASE_URL}/api/levels/{middle_level_id}/", headers=self.headers)
        assert delete_response.status_code == 200, f"Delete failed: {delete_response.text}"
        
        data = delete_response.json()
        assert "reordenados" in data.get("message", "").lower() or "eliminado" in data.get("message", "").lower()
        print(f"✓ Deleted middle level (orden 101)")
        
        # Verify remaining levels
        after_response = requests.get(f"{BASE_URL}/api/levels/", headers=self.headers)
        after_levels = after_response.json()
        
        # Find our test levels
        remaining_test_levels = [l for l in after_levels if l["nombre"].startswith("TEST_ReorderLevel_")]
        assert len(remaining_test_levels) == 2, f"Expected 2 remaining test levels, got {len(remaining_test_levels)}"
        
        # Verify the level with orden 102 was decremented to 101
        level_with_102 = next((l for l in remaining_test_levels if l["nombre"] == "TEST_ReorderLevel_2"), None)
        if level_with_102:
            # After deletion of orden 101, orden 102 should become 101
            assert level_with_102["orden"] == 101, f"Expected orden 101 after reorder, got {level_with_102['orden']}"
            print(f"✓ Level with original orden 102 now has orden {level_with_102['orden']}")
        
        # Cleanup remaining test levels
        for level in remaining_test_levels:
            requests.delete(f"{BASE_URL}/api/levels/{level['level_id']}/", headers=self.headers)
        print("✓ Cleaned up test levels")


class TestBadgeAward:
    """Test manual badge award functionality"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get admin token and create test user"""
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "admin@pilates.studio",
                "password": "admin123"
            }
        )
        self.token = login_response.json()["token"]
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        # Create a test user for badge award
        self.test_user_email = f"test_badge_user_{os.urandom(4).hex()}@test.com"
        register_response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={
                "nombre": "TEST_BadgeUser",
                "apellido": "Testing",
                "email": self.test_user_email,
                "telefono": "1234567890",
                "password": "testpass123"
            }
        )
        if register_response.status_code == 200:
            self.test_user_id = register_response.json()["user"]["user_id"]
        else:
            self.test_user_id = None
    
    def test_award_badge_to_user(self):
        """Test POST /api/badges/award awards badge to user"""
        if not self.test_user_id:
            pytest.skip("Test user creation failed")
        
        # Get available badges
        badges_response = requests.get(f"{BASE_URL}/api/badges/", headers=self.headers)
        badges = badges_response.json()
        assert len(badges) > 0, "No badges available"
        
        badge_to_award = badges[0]
        print(f"Awarding badge: {badge_to_award['nombre']} to user {self.test_user_id}")
        
        # Award badge
        award_response = requests.post(
            f"{BASE_URL}/api/badges/award",
            headers=self.headers,
            json={
                "user_id": self.test_user_id,
                "badge_id": badge_to_award["badge_id"]
            }
        )
        assert award_response.status_code == 200, f"Award badge failed: {award_response.text}"
        
        data = award_response.json()
        assert "user_badge_id" in data, "Response should contain user_badge_id"
        assert data["user_id"] == self.test_user_id
        assert data["badge_id"] == badge_to_award["badge_id"]
        print(f"✓ Badge awarded successfully: {data['user_badge_id']}")
        
        # Verify badge was awarded by checking user badges
        user_badges_response = requests.get(
            f"{BASE_URL}/api/badges/user/{self.test_user_id}",
            headers=self.headers
        )
        assert user_badges_response.status_code == 200
        user_badges = user_badges_response.json()
        
        awarded_badge_ids = [ub["badge_id"] for ub in user_badges]
        assert badge_to_award["badge_id"] in awarded_badge_ids, "Badge should be in user's badges"
        print(f"✓ Verified badge in user's badge list")
        
        # Cleanup - delete test user
        requests.delete(f"{BASE_URL}/api/users/{self.test_user_id}", headers=self.headers)
    
    def test_award_badge_already_awarded(self):
        """Test that awarding same badge twice returns error"""
        if not self.test_user_id:
            pytest.skip("Test user creation failed")
        
        # Get available badges
        badges_response = requests.get(f"{BASE_URL}/api/badges/", headers=self.headers)
        badges = badges_response.json()
        badge_to_award = badges[0]
        
        # Award badge first time
        requests.post(
            f"{BASE_URL}/api/badges/award",
            headers=self.headers,
            json={
                "user_id": self.test_user_id,
                "badge_id": badge_to_award["badge_id"]
            }
        )
        
        # Try to award same badge again
        second_award_response = requests.post(
            f"{BASE_URL}/api/badges/award",
            headers=self.headers,
            json={
                "user_id": self.test_user_id,
                "badge_id": badge_to_award["badge_id"]
            }
        )
        assert second_award_response.status_code == 400, "Should return 400 for duplicate badge"
        print(f"✓ Duplicate badge award correctly rejected")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/users/{self.test_user_id}", headers=self.headers)
    
    def test_award_badge_missing_params(self):
        """Test that missing parameters return error"""
        # Missing user_id
        response1 = requests.post(
            f"{BASE_URL}/api/badges/award",
            headers=self.headers,
            json={"badge_id": "some_badge"}
        )
        assert response1.status_code == 400, "Should return 400 for missing user_id"
        
        # Missing badge_id
        response2 = requests.post(
            f"{BASE_URL}/api/badges/award",
            headers=self.headers,
            json={"user_id": "some_user"}
        )
        assert response2.status_code == 400, "Should return 400 for missing badge_id"
        print(f"✓ Missing parameters correctly rejected")


class TestUsersWithBadgesAndLevel:
    """Test users endpoint returns badges_count and nivel_nombre"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get admin token"""
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "admin@pilates.studio",
                "password": "admin123"
            }
        )
        self.token = login_response.json()["token"]
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def test_users_endpoint_returns_badges_count(self):
        """Test GET /api/users/?tipo=alumnos returns badges_count for each user"""
        response = requests.get(
            f"{BASE_URL}/api/users/?tipo=alumnos",
            headers=self.headers
        )
        assert response.status_code == 200, f"Get users failed: {response.text}"
        
        users = response.json()
        print(f"Got {len(users)} alumnos")
        
        if len(users) > 0:
            # Check first user has badges_count field
            first_user = users[0]
            assert "badges_count" in first_user, "User should have badges_count field"
            assert isinstance(first_user["badges_count"], int), "badges_count should be integer"
            print(f"✓ User {first_user['nombre']} has badges_count: {first_user['badges_count']}")
        else:
            print("No alumnos found, skipping badges_count verification")
    
    def test_users_endpoint_returns_nivel_nombre(self):
        """Test GET /api/users/?tipo=alumnos returns nivel_nombre for each user"""
        response = requests.get(
            f"{BASE_URL}/api/users/?tipo=alumnos",
            headers=self.headers
        )
        assert response.status_code == 200
        
        users = response.json()
        
        if len(users) > 0:
            first_user = users[0]
            assert "nivel_nombre" in first_user, "User should have nivel_nombre field"
            assert isinstance(first_user["nivel_nombre"], str), "nivel_nombre should be string"
            print(f"✓ User {first_user['nombre']} has nivel_nombre: {first_user['nivel_nombre']}")
        else:
            print("No alumnos found, skipping nivel_nombre verification")
    
    def test_users_endpoint_with_include_badges(self):
        """Test GET /api/users/?tipo=alumnos&include_badges=true"""
        response = requests.get(
            f"{BASE_URL}/api/users/?tipo=alumnos&include_badges=true",
            headers=self.headers
        )
        assert response.status_code == 200
        
        users = response.json()
        if len(users) > 0:
            first_user = users[0]
            assert "badges_count" in first_user
            assert "nivel_nombre" in first_user
            print(f"✓ include_badges=true returns enriched user data")


class TestCleanupNewFeatures:
    """Cleanup test data from new features tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get admin token"""
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "admin@pilates.studio",
                "password": "admin123"
            }
        )
        self.token = login_response.json()["token"]
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def test_cleanup_test_users(self):
        """Clean up TEST_ prefixed users"""
        response = requests.get(f"{BASE_URL}/api/users/?tipo=todos", headers=self.headers)
        if response.status_code == 200:
            users = response.json()
            deleted_count = 0
            for user in users:
                if user.get("nombre", "").startswith("TEST_"):
                    del_response = requests.delete(
                        f"{BASE_URL}/api/users/{user['user_id']}",
                        headers=self.headers
                    )
                    if del_response.status_code == 200:
                        deleted_count += 1
            print(f"✓ Cleaned up {deleted_count} test users")
    
    def test_cleanup_test_levels(self):
        """Clean up TEST_ prefixed levels"""
        response = requests.get(f"{BASE_URL}/api/levels/", headers=self.headers)
        levels = response.json()
        
        deleted_count = 0
        for level in levels:
            if level["nombre"].startswith("TEST_"):
                del_response = requests.delete(
                    f"{BASE_URL}/api/levels/{level['level_id']}/",
                    headers=self.headers
                )
                if del_response.status_code == 200:
                    deleted_count += 1
        print(f"✓ Cleaned up {deleted_count} test levels")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
