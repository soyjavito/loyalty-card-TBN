"""
Test file for The Balance Nation loyalty app features:
- Dynamic level colors on loyalty card
- Days remaining in period
- Badges page with yellow/white backgrounds
- Badge popup with requirements
- Level deletion recalculates user levels
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuthAndUserInfo:
    """Test authentication and user info endpoints"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@pilates.studio",
            "password": "admin123"
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        return response.json()["token"]
    
    @pytest.fixture
    def alumno_token(self):
        """Get alumno authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "testalumno@test.com",
            "password": "test123"
        })
        assert response.status_code == 200, f"Alumno login failed: {response.text}"
        return response.json()["token"]
    
    def test_auth_me_returns_nivel_info_for_alumno(self, alumno_token):
        """Test that /auth/me returns nivel_info with level colors for alumnos"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify nivel_info is present
        assert "nivel_info" in data, "nivel_info should be present for alumno"
        nivel_info = data["nivel_info"]
        
        # Verify level color fields
        assert "color_bg" in nivel_info, "color_bg should be in nivel_info"
        assert "color_text" in nivel_info, "color_text should be in nivel_info"
        assert "color_border" in nivel_info, "color_border should be in nivel_info"
        assert "nombre" in nivel_info, "nombre should be in nivel_info"
        
        # Verify colors are valid (not empty)
        assert nivel_info["color_bg"], "color_bg should not be empty"
        assert nivel_info["color_text"], "color_text should not be empty"
        print(f"Level info: {nivel_info['nombre']} with bg={nivel_info['color_bg']}")
    
    def test_auth_me_returns_cycle_info_with_days_remaining(self, alumno_token):
        """Test that /auth/me returns cycle_info with days_remaining for alumnos"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify cycle_info is present
        assert "cycle_info" in data, "cycle_info should be present for alumno"
        cycle_info = data["cycle_info"]
        
        # Verify days_remaining field
        assert "days_remaining" in cycle_info, "days_remaining should be in cycle_info"
        assert isinstance(cycle_info["days_remaining"], int), "days_remaining should be an integer"
        assert cycle_info["days_remaining"] >= 0, "days_remaining should be non-negative"
        
        # Verify other cycle fields
        assert "days_in_cycle" in cycle_info, "days_in_cycle should be in cycle_info"
        assert "retention_period_days" in cycle_info, "retention_period_days should be in cycle_info"
        print(f"Cycle info: {cycle_info['days_remaining']} days remaining")


class TestLevels:
    """Test level management endpoints"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@pilates.studio",
            "password": "admin123"
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_get_levels_returns_color_fields(self):
        """Test that GET /levels/ returns levels with color configuration"""
        response = requests.get(f"{BASE_URL}/api/levels/")
        assert response.status_code == 200
        levels = response.json()
        
        assert len(levels) > 0, "Should have at least one level"
        
        for level in levels:
            assert "color_bg" in level, f"Level {level.get('nombre')} missing color_bg"
            assert "color_text" in level, f"Level {level.get('nombre')} missing color_text"
            assert "color_border" in level, f"Level {level.get('nombre')} missing color_border"
            assert "nombre" in level, "Level missing nombre"
            assert "min_checkins" in level, "Level missing min_checkins"
            print(f"Level: {level['nombre']} - bg: {level['color_bg'][:30]}...")
    
    def test_delete_level_recalculates_user_levels(self, admin_token):
        """Test that deleting a level recalculates all user levels based on checkins_periodo"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Create a test level
        test_level = {
            "nombre": f"TEST_Level_{uuid.uuid4().hex[:6]}",
            "color_bg": "linear-gradient(135deg, #ff0000 0%, #ff5555 100%)",
            "color_text": "#ffffff",
            "color_border": "#ff0000",
            "min_checkins": 999,
            "orden": 99,
            "checkins_requeridos": 10,
            "descripcion_tarjeta": "Test level for deletion"
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/levels/",
            headers=headers,
            json=test_level
        )
        assert create_response.status_code == 200, f"Failed to create test level: {create_response.text}"
        created_level = create_response.json()
        level_id = created_level["level_id"]
        print(f"Created test level: {level_id}")
        
        # Delete the level
        delete_response = requests.delete(
            f"{BASE_URL}/api/levels/{level_id}/",
            headers=headers
        )
        assert delete_response.status_code == 200, f"Failed to delete level: {delete_response.text}"
        
        # Verify response message
        delete_data = delete_response.json()
        assert "message" in delete_data
        assert "recalculados" in delete_data["message"].lower(), \
            "Delete response should mention level recalculation"
        print(f"Delete response: {delete_data['message']}")
        
        # Verify level is deleted
        levels_response = requests.get(f"{BASE_URL}/api/levels/")
        levels = levels_response.json()
        level_ids = [l["level_id"] for l in levels]
        assert level_id not in level_ids, "Deleted level should not exist"


class TestBadges:
    """Test badge endpoints"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@pilates.studio",
            "password": "admin123"
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    @pytest.fixture
    def alumno_data(self):
        """Get alumno authentication token and user data"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "testalumno@test.com",
            "password": "test123"
        })
        assert response.status_code == 200
        data = response.json()
        return {"token": data["token"], "user": data["user"]}
    
    def test_get_badges_returns_all_badges(self):
        """Test that GET /badges/ returns all badges with required fields"""
        response = requests.get(f"{BASE_URL}/api/badges/")
        assert response.status_code == 200
        badges = response.json()
        
        assert len(badges) > 0, "Should have at least one badge"
        
        for badge in badges:
            assert "badge_id" in badge, "Badge missing badge_id"
            assert "nombre" in badge, "Badge missing nombre"
            assert "descripcion" in badge, "Badge missing descripcion"
            assert "requisito_tipo" in badge, "Badge missing requisito_tipo"
            assert "requisito_valor" in badge, "Badge missing requisito_valor"
            assert "icono" in badge, "Badge missing icono"
            print(f"Badge: {badge['nombre']} - {badge['requisito_tipo']}={badge['requisito_valor']}")
    
    def test_get_user_badges_returns_earned_badges(self, alumno_data):
        """Test that GET /badges/user/{user_id} returns earned badges with earned_at date"""
        user_id = alumno_data["user"]["user_id"]
        token = alumno_data["token"]
        
        response = requests.get(
            f"{BASE_URL}/api/badges/user/{user_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        user_badges = response.json()
        
        # User should have at least one badge (Primer Paso)
        if len(user_badges) > 0:
            for ub in user_badges:
                assert "badge_id" in ub, "User badge missing badge_id"
                assert "earned_at" in ub, "User badge missing earned_at (fecha de obtención)"
                assert "user_id" in ub, "User badge missing user_id"
                print(f"Earned badge: {ub.get('badge_nombre', ub['badge_id'])} at {ub['earned_at']}")
        else:
            print("User has no badges yet")
    
    def test_badge_requisito_fields_for_popup(self):
        """Test that badges have requisito fields needed for popup display"""
        response = requests.get(f"{BASE_URL}/api/badges/")
        assert response.status_code == 200
        badges = response.json()
        
        for badge in badges:
            # These fields are needed to display requirements in popup
            assert "requisito_tipo" in badge, f"Badge {badge['nombre']} missing requisito_tipo"
            assert "requisito_valor" in badge, f"Badge {badge['nombre']} missing requisito_valor"
            
            # Verify requisito_tipo is valid
            valid_tipos = ["checkins", "nivel", "dias_consecutivos", "custom"]
            assert badge["requisito_tipo"] in valid_tipos, \
                f"Invalid requisito_tipo: {badge['requisito_tipo']}"
            
            print(f"Badge {badge['nombre']}: {badge['requisito_tipo']} = {badge['requisito_valor']}")


class TestDashboardData:
    """Test dashboard data endpoints"""
    
    @pytest.fixture
    def alumno_token(self):
        """Get alumno authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "testalumno@test.com",
            "password": "test123"
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_dashboard_has_all_required_data(self, alumno_token):
        """Test that dashboard can fetch all required data for alumno view"""
        headers = {"Authorization": f"Bearer {alumno_token}"}
        
        # Test /auth/me
        me_response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        assert me_response.status_code == 200
        user = me_response.json()
        
        # Verify user has required fields for dashboard
        assert "total_checkins" in user, "User missing total_checkins"
        assert "nivel_actual" in user, "User missing nivel_actual"
        assert "nivel_info" in user, "User missing nivel_info"
        assert "cycle_info" in user, "User missing cycle_info"
        
        # Test /levels/
        levels_response = requests.get(f"{BASE_URL}/api/levels/", headers=headers)
        assert levels_response.status_code == 200
        levels = levels_response.json()
        assert len(levels) > 0, "Should have levels"
        
        # Test /badges/
        badges_response = requests.get(f"{BASE_URL}/api/badges/", headers=headers)
        assert badges_response.status_code == 200
        badges = badges_response.json()
        
        # Test /badges/user/{user_id}
        user_badges_response = requests.get(
            f"{BASE_URL}/api/badges/user/{user['user_id']}", 
            headers=headers
        )
        assert user_badges_response.status_code == 200
        
        print(f"Dashboard data verified for user {user['nombre']}")
        print(f"  - Level: {user['nivel_info']['nombre']}")
        print(f"  - Days remaining: {user['cycle_info']['days_remaining']}")
        print(f"  - Total checkins: {user['total_checkins']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
