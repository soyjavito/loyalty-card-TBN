"""
Backend API Tests for The Balance Nation Loyalty App
Tests: Authentication, Levels CRUD, Badges CRUD, Admin Dashboard
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthAndBasics:
    """Basic health and connectivity tests"""
    
    def test_health_endpoint(self):
        """Test health endpoint returns healthy status"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ Health endpoint working")
    
    def test_root_api_endpoint(self):
        """Test root API endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print("✓ Root API endpoint working")


class TestAuthentication:
    """Authentication flow tests"""
    
    def test_login_with_admin_credentials(self):
        """Test login with admin@pilates.studio / admin123"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "admin@pilates.studio",
                "password": "admin123"
            }
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "user" in data, "Response should contain user object"
        assert "token" in data, "Response should contain token"
        
        # Verify user data
        user = data["user"]
        assert user["email"] == "admin@pilates.studio"
        assert user["role"] == "admin"
        assert "user_id" in user
        assert "nombre" in user
        
        print(f"✓ Admin login successful - User: {user['nombre']} {user.get('apellido', '')}")
        return data["token"]
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials returns 401"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "wrong@email.com",
                "password": "wrongpassword"
            }
        )
        assert response.status_code == 401
        print("✓ Invalid credentials correctly rejected")
    
    def test_get_me_with_token(self):
        """Test /auth/me endpoint with valid token"""
        # First login
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "admin@pilates.studio",
                "password": "admin123"
            }
        )
        token = login_response.json()["token"]
        
        # Get user info
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "admin@pilates.studio"
        assert "nivel_info" in data
        print("✓ /auth/me endpoint working with token")


class TestLevelsCRUD:
    """Levels management CRUD tests"""
    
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
    
    def test_get_levels(self):
        """Test GET /api/levels/ returns list of levels"""
        response = requests.get(
            f"{BASE_URL}/api/levels/",
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ GET /api/levels/ returned {len(data)} levels")
        
        # Verify default levels exist
        level_names = [l["nombre"] for l in data]
        assert "Bronce" in level_names or len(data) > 0, "Should have at least one level"
        return data
    
    def test_create_level(self):
        """Test POST /api/levels/ creates a new level"""
        new_level = {
            "nombre": "TEST_Diamante",
            "color_bg": "linear-gradient(135deg, #E0F7FA 0%, #B2EBF2 100%)",
            "color_text": "#006064",
            "color_border": "#80DEEA",
            "min_checkins": 100,
            "orden": 99,
            "checkins_requeridos": 8,
            "descripcion_tarjeta": "Nivel de prueba"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/levels/",
            headers=self.headers,
            json=new_level
        )
        assert response.status_code == 200, f"Create level failed: {response.text}"
        data = response.json()
        
        assert data["nombre"] == "TEST_Diamante"
        assert "level_id" in data
        assert data["min_checkins"] == 100
        print(f"✓ POST /api/levels/ created level: {data['level_id']}")
        return data["level_id"]
    
    def test_update_level(self):
        """Test PUT /api/levels/{level_id}/ updates a level"""
        # First create a level
        create_response = requests.post(
            f"{BASE_URL}/api/levels/",
            headers=self.headers,
            json={
                "nombre": "TEST_UpdateLevel",
                "color_bg": "linear-gradient(135deg, #E6DACE 0%, #D4C5B5 100%)",
                "color_text": "#5C4D3C",
                "color_border": "#C7B299",
                "min_checkins": 50,
                "orden": 98,
                "checkins_requeridos": 4,
                "descripcion_tarjeta": "Original description"
            }
        )
        level_id = create_response.json()["level_id"]
        
        # Update the level - NOTE: trailing slash required
        update_data = {
            "nombre": "TEST_UpdatedLevel",
            "color_bg": "linear-gradient(135deg, #F5F5F7 0%, #E2E2E5 100%)",
            "color_text": "#4A4A4F",
            "color_border": "#D1D1D6",
            "min_checkins": 55,
            "orden": 98,
            "checkins_requeridos": 5,
            "descripcion_tarjeta": "Updated description"
        }
        
        response = requests.put(
            f"{BASE_URL}/api/levels/{level_id}/",
            headers=self.headers,
            json=update_data
        )
        assert response.status_code == 200, f"Update level failed: {response.text}"
        data = response.json()
        
        assert data["nombre"] == "TEST_UpdatedLevel"
        assert data["min_checkins"] == 55
        print(f"✓ PUT /api/levels/{level_id}/ updated successfully")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/levels/{level_id}/", headers=self.headers)
        return level_id
    
    def test_delete_level(self):
        """Test DELETE /api/levels/{level_id}/ deletes a level"""
        # First create a level
        create_response = requests.post(
            f"{BASE_URL}/api/levels/",
            headers=self.headers,
            json={
                "nombre": "TEST_DeleteLevel",
                "color_bg": "linear-gradient(135deg, #E6DACE 0%, #D4C5B5 100%)",
                "color_text": "#5C4D3C",
                "color_border": "#C7B299",
                "min_checkins": 200,
                "orden": 97,
                "checkins_requeridos": 4,
                "descripcion_tarjeta": "To be deleted"
            }
        )
        level_id = create_response.json()["level_id"]
        
        # Delete the level - NOTE: trailing slash required
        response = requests.delete(
            f"{BASE_URL}/api/levels/{level_id}/",
            headers=self.headers
        )
        assert response.status_code == 200, f"Delete level failed: {response.text}"
        
        # Verify deletion
        get_response = requests.get(f"{BASE_URL}/api/levels/", headers=self.headers)
        levels = get_response.json()
        level_ids = [l["level_id"] for l in levels]
        assert level_id not in level_ids, "Level should be deleted"
        print(f"✓ DELETE /api/levels/{level_id}/ deleted successfully")


class TestBadgesCRUD:
    """Badges management CRUD tests"""
    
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
    
    def test_get_badges(self):
        """Test GET /api/badges/ returns list of badges"""
        response = requests.get(
            f"{BASE_URL}/api/badges/",
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ GET /api/badges/ returned {len(data)} badges")
        return data
    
    def test_create_badge(self):
        """Test POST /api/badges/ creates a new badge"""
        new_badge = {
            "nombre": "TEST_SuperBadge",
            "descripcion": "Badge de prueba para testing",
            "icono": "Star",
            "icono_tipo": "lucide",
            "requisito_tipo": "checkins",
            "requisito_valor": 50,
            "activo": True
        }
        
        response = requests.post(
            f"{BASE_URL}/api/badges/",
            headers=self.headers,
            json=new_badge
        )
        assert response.status_code == 200, f"Create badge failed: {response.text}"
        data = response.json()
        
        assert data["nombre"] == "TEST_SuperBadge"
        assert "badge_id" in data
        assert data["requisito_valor"] == 50
        assert data["activo"] == True
        print(f"✓ POST /api/badges/ created badge: {data['badge_id']}")
        return data["badge_id"]
    
    def test_update_badge(self):
        """Test PUT /api/badges/{badge_id}/ updates a badge"""
        # First create a badge
        create_response = requests.post(
            f"{BASE_URL}/api/badges/",
            headers=self.headers,
            json={
                "nombre": "TEST_UpdateBadge",
                "descripcion": "Original description",
                "icono": "Award",
                "icono_tipo": "lucide",
                "requisito_tipo": "checkins",
                "requisito_valor": 10,
                "activo": True
            }
        )
        badge_id = create_response.json()["badge_id"]
        
        # Update the badge - NOTE: trailing slash required
        update_data = {
            "nombre": "TEST_UpdatedBadge",
            "descripcion": "Updated description",
            "icono": "Trophy",
            "icono_tipo": "lucide",
            "requisito_tipo": "nivel",
            "requisito_valor": 2,
            "activo": False
        }
        
        response = requests.put(
            f"{BASE_URL}/api/badges/{badge_id}/",
            headers=self.headers,
            json=update_data
        )
        assert response.status_code == 200, f"Update badge failed: {response.text}"
        data = response.json()
        
        assert data["nombre"] == "TEST_UpdatedBadge"
        assert data["requisito_tipo"] == "nivel"
        assert data["activo"] == False
        print(f"✓ PUT /api/badges/{badge_id}/ updated successfully")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/{badge_id}/", headers=self.headers)
        return badge_id
    
    def test_delete_badge(self):
        """Test DELETE /api/badges/{badge_id}/ deletes a badge"""
        # First create a badge
        create_response = requests.post(
            f"{BASE_URL}/api/badges/",
            headers=self.headers,
            json={
                "nombre": "TEST_DeleteBadge",
                "descripcion": "To be deleted",
                "icono": "Trash2",
                "icono_tipo": "lucide",
                "requisito_tipo": "checkins",
                "requisito_valor": 100,
                "activo": True
            }
        )
        badge_id = create_response.json()["badge_id"]
        
        # Delete the badge - NOTE: trailing slash required
        response = requests.delete(
            f"{BASE_URL}/api/badges/{badge_id}/",
            headers=self.headers
        )
        assert response.status_code == 200, f"Delete badge failed: {response.text}"
        
        # Verify deletion
        get_response = requests.get(f"{BASE_URL}/api/badges/", headers=self.headers)
        badges = get_response.json()
        badge_ids = [b["badge_id"] for b in badges]
        assert badge_id not in badge_ids, "Badge should be deleted"
        print(f"✓ DELETE /api/badges/{badge_id}/ deleted successfully")


class TestAdminDashboard:
    """Admin dashboard stats tests"""
    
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
    
    def test_get_dashboard_stats(self):
        """Test GET /api/stats/dashboard returns admin statistics"""
        response = requests.get(
            f"{BASE_URL}/api/stats/dashboard",
            headers=self.headers
        )
        assert response.status_code == 200, f"Dashboard stats failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "usuarios" in data, "Should contain usuarios stats"
        assert "checkins" in data, "Should contain checkins stats"
        assert "badges" in data, "Should contain badges stats"
        assert "usuarios_por_nivel" in data, "Should contain users by level"
        
        # Verify usuarios structure
        usuarios = data["usuarios"]
        assert "total_alumnos" in usuarios
        assert "total_staff" in usuarios
        
        # Verify checkins structure
        checkins = data["checkins"]
        assert "hoy" in checkins
        assert "semana" in checkins
        assert "mes" in checkins
        assert "total" in checkins
        
        print(f"✓ Dashboard stats: {usuarios['total_alumnos']} alumnos, {checkins['total']} total check-ins")
        return data


class TestCleanup:
    """Cleanup test data"""
    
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
    
    def test_cleanup_test_badges(self):
        """Clean up TEST_ prefixed badges"""
        response = requests.get(f"{BASE_URL}/api/badges/", headers=self.headers)
        badges = response.json()
        
        deleted_count = 0
        for badge in badges:
            if badge["nombre"].startswith("TEST_"):
                del_response = requests.delete(
                    f"{BASE_URL}/api/badges/{badge['badge_id']}/",
                    headers=self.headers
                )
                if del_response.status_code == 200:
                    deleted_count += 1
        
        print(f"✓ Cleaned up {deleted_count} test badges")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
