"""
Test suite for Mi Membresia and Terminos y Condiciones features
Tests:
- GET /api/config/ returns terminos_condiciones field
- PUT /api/config/ accepts and stores terminos_condiciones (HTML content)
- GET /api/levels/ returns beneficios field for each level
- PUT /api/levels/{level_id}/ accepts and stores beneficios field (HTML content)
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@pilates.studio"
ADMIN_PASSWORD = "admin123"
ALUMNO_EMAIL = "testalumno@test.com"
ALUMNO_PASSWORD = "test123"


@pytest.fixture(scope="module")
def admin_token():
    """Get admin authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    if response.status_code == 200:
        data = response.json()
        return data.get("session_token") or data.get("token")
    pytest.skip(f"Admin authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def alumno_token():
    """Get alumno authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": ALUMNO_EMAIL,
        "password": ALUMNO_PASSWORD
    })
    if response.status_code == 200:
        data = response.json()
        return data.get("session_token") or data.get("token")
    pytest.skip(f"Alumno authentication failed: {response.status_code} - {response.text}")


class TestConfigTerminosCondiciones:
    """Tests for terminos_condiciones in config endpoint"""
    
    def test_get_config_returns_terminos_condiciones(self, admin_token):
        """GET /api/config/ should return terminos_condiciones field"""
        response = requests.get(
            f"{BASE_URL}/api/config/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "terminos_condiciones" in data, "terminos_condiciones field missing from config response"
        assert "config_id" in data, "config_id field missing"
        assert "retention_period_days" in data, "retention_period_days field missing"
        print(f"Config response contains terminos_condiciones: {data.get('terminos_condiciones', '')[:100]}...")
    
    def test_put_config_stores_terminos_condiciones_html(self, admin_token):
        """PUT /api/config/ should accept and store HTML content for terminos_condiciones"""
        test_html = "<h2>Reglas del Programa</h2><p>Estos son los <strong>terminos y condiciones</strong> de prueba.</p><ul><li>Regla 1</li><li>Regla 2</li></ul>"
        
        response = requests.put(
            f"{BASE_URL}/api/config/",
            headers={
                "Authorization": f"Bearer {admin_token}",
                "Content-Type": "application/json"
            },
            json={"terminos_condiciones": test_html}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Verify the update was stored
        get_response = requests.get(
            f"{BASE_URL}/api/config/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert get_response.status_code == 200
        
        data = get_response.json()
        assert data.get("terminos_condiciones") == test_html, "terminos_condiciones was not stored correctly"
        print(f"Successfully stored HTML content: {test_html[:50]}...")
    
    def test_alumno_can_read_config(self, alumno_token):
        """Alumno should be able to read config (including terminos_condiciones)"""
        response = requests.get(
            f"{BASE_URL}/api/config/",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "terminos_condiciones" in data, "terminos_condiciones field missing for alumno"
        print(f"Alumno can read terminos_condiciones: {data.get('terminos_condiciones', '')[:50]}...")


class TestLevelsBeneficios:
    """Tests for beneficios field in levels endpoint"""
    
    def test_get_levels_returns_beneficios(self, admin_token):
        """GET /api/levels/ should return beneficios field for each level"""
        response = requests.get(
            f"{BASE_URL}/api/levels/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        levels = response.json()
        assert isinstance(levels, list), "Expected list of levels"
        
        if len(levels) > 0:
            for level in levels:
                assert "beneficios" in level, f"beneficios field missing from level {level.get('nombre', 'unknown')}"
                assert "level_id" in level, "level_id field missing"
                assert "nombre" in level, "nombre field missing"
                print(f"Level {level['nombre']} has beneficios: {level.get('beneficios', '')[:50]}...")
        else:
            print("No levels found - creating test level")
    
    def test_create_level_with_beneficios(self, admin_token):
        """POST /api/levels/ should accept beneficios field"""
        test_beneficios = "<h3>Beneficios Test</h3><ul><li>Descuento 10%</li><li>Acceso prioritario</li></ul>"
        
        response = requests.post(
            f"{BASE_URL}/api/levels/",
            headers={
                "Authorization": f"Bearer {admin_token}",
                "Content-Type": "application/json"
            },
            json={
                "nombre": "TEST_Nivel_Beneficios",
                "color_bg": "linear-gradient(135deg, #E6DACE 0%, #D4C5B5 100%)",
                "color_text": "#5C4D3C",
                "color_border": "#C7B299",
                "min_checkins": 999,
                "orden": 99,
                "checkins_requeridos": 4,
                "descripcion_tarjeta": "Test description",
                "beneficios": test_beneficios
            }
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("beneficios") == test_beneficios, "beneficios was not stored correctly on create"
        assert "level_id" in data, "level_id missing from response"
        
        # Store level_id for cleanup
        TestLevelsBeneficios.test_level_id = data["level_id"]
        print(f"Created test level with beneficios: {data['level_id']}")
    
    def test_update_level_beneficios(self, admin_token):
        """PUT /api/levels/{level_id}/ should accept and store beneficios HTML content"""
        # First get existing levels to find one to update
        response = requests.get(
            f"{BASE_URL}/api/levels/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        
        levels = response.json()
        if not levels:
            pytest.skip("No levels available to update")
        
        # Use the test level we created or first available
        level_id = getattr(TestLevelsBeneficios, 'test_level_id', None) or levels[0]["level_id"]
        level_to_update = next((l for l in levels if l["level_id"] == level_id), levels[0])
        
        updated_beneficios = "<h3>Beneficios Actualizados</h3><p>Nuevos beneficios con <strong>formato HTML</strong>.</p><ol><li>Beneficio 1</li><li>Beneficio 2</li></ol>"
        
        update_data = {
            "nombre": level_to_update["nombre"],
            "color_bg": level_to_update["color_bg"],
            "color_text": level_to_update["color_text"],
            "color_border": level_to_update["color_border"],
            "min_checkins": level_to_update["min_checkins"],
            "orden": level_to_update["orden"],
            "checkins_requeridos": level_to_update.get("checkins_requeridos", 4),
            "descripcion_tarjeta": level_to_update.get("descripcion_tarjeta", ""),
            "beneficios": updated_beneficios
        }
        
        response = requests.put(
            f"{BASE_URL}/api/levels/{level_id}/",
            headers={
                "Authorization": f"Bearer {admin_token}",
                "Content-Type": "application/json"
            },
            json=update_data
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Verify the update was stored
        get_response = requests.get(
            f"{BASE_URL}/api/levels/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert get_response.status_code == 200
        
        updated_level = next((l for l in get_response.json() if l["level_id"] == level_id), None)
        assert updated_level is not None, "Updated level not found"
        assert updated_level.get("beneficios") == updated_beneficios, "beneficios was not updated correctly"
        print(f"Successfully updated level {level_id} with new beneficios")
    
    def test_alumno_can_read_levels_with_beneficios(self, alumno_token):
        """Alumno should be able to read levels including beneficios"""
        response = requests.get(
            f"{BASE_URL}/api/levels/",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        levels = response.json()
        assert isinstance(levels, list), "Expected list of levels"
        
        if len(levels) > 0:
            for level in levels:
                assert "beneficios" in level, f"beneficios field missing for alumno view of level {level.get('nombre')}"
            print(f"Alumno can read {len(levels)} levels with beneficios field")
    
    @pytest.fixture(autouse=True, scope="class")
    def cleanup_test_level(self, admin_token):
        """Cleanup test level after all tests in class complete"""
        yield
        # Cleanup
        test_level_id = getattr(TestLevelsBeneficios, 'test_level_id', None)
        if test_level_id:
            try:
                requests.delete(
                    f"{BASE_URL}/api/levels/{test_level_id}/",
                    headers={"Authorization": f"Bearer {admin_token}"}
                )
                print(f"Cleaned up test level: {test_level_id}")
            except Exception as e:
                print(f"Cleanup failed: {e}")


class TestAuthMeEndpoint:
    """Test that /api/auth/me returns user data needed for Mi Membresia page"""
    
    def test_auth_me_returns_user_data(self, alumno_token):
        """GET /api/auth/me should return user data including nivel_actual"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Check essential fields for Mi Membresia page
        assert "user_id" in data, "user_id missing"
        assert "nombre" in data, "nombre missing"
        assert "email" in data, "email missing"
        print(f"User data retrieved: {data.get('nombre')} - nivel_actual: {data.get('nivel_actual')}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
