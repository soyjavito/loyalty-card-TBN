"""
Test suite for Badge System Restructuring
Tests: Categories, Families, Badge CRUD with new fields, Validate endpoint, Daily category restriction
"""
import pytest
import requests
import os
import time
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPERADMIN_EMAIL = "admin@pilates.studio"
SUPERADMIN_PASSWORD = "admin123"
ALUMNO_EMAIL = "testalumno@test.com"
ALUMNO_PASSWORD = "test123"


class TestSetup:
    """Setup and authentication tests"""
    
    @pytest.fixture(scope="class")
    def superadmin_token(self):
        """Get superadmin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Superadmin login failed: {response.text}"
        data = response.json()
        assert "token" in data, "No token in login response"
        return data["token"]
    
    @pytest.fixture(scope="class")
    def alumno_token(self):
        """Get alumno auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        assert response.status_code == 200, f"Alumno login failed: {response.text}"
        data = response.json()
        assert "token" in data, "No token in login response"
        return data["token"]
    
    @pytest.fixture(scope="class")
    def alumno_user_id(self, alumno_token):
        """Get alumno user_id"""
        response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {alumno_token}"
        })
        assert response.status_code == 200
        return response.json()["user_id"]
    
    def test_superadmin_login(self, superadmin_token):
        """Verify superadmin can login"""
        assert superadmin_token is not None
        assert len(superadmin_token) > 0
        print(f"Superadmin token obtained: {superadmin_token[:20]}...")
    
    def test_alumno_login(self, alumno_token):
        """Verify alumno can login"""
        assert alumno_token is not None
        assert len(alumno_token) > 0
        print(f"Alumno token obtained: {alumno_token[:20]}...")


class TestBadgeCategories:
    """Test badge categories CRUD"""
    
    @pytest.fixture(scope="class")
    def superadmin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def test_category_id(self, superadmin_token):
        """Create a test category and return its ID"""
        response = requests.post(f"{BASE_URL}/api/badges/categories", 
            json={"nombre": "TEST_Categoria_Prueba"},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        if response.status_code == 200:
            return response.json()["category_id"]
        return None
    
    def test_get_categories(self, superadmin_token):
        """GET /api/badges/categories - list categories"""
        response = requests.get(f"{BASE_URL}/api/badges/categories",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code == 200, f"Failed to get categories: {response.text}"
        data = response.json()
        assert isinstance(data, list), "Categories should be a list"
        print(f"Found {len(data)} categories")
    
    def test_create_category(self, superadmin_token):
        """POST /api/badges/categories - create category"""
        unique_name = f"TEST_Cat_{int(time.time())}"
        response = requests.post(f"{BASE_URL}/api/badges/categories",
            json={"nombre": unique_name},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code == 200, f"Failed to create category: {response.text}"
        data = response.json()
        assert "category_id" in data, "Response should contain category_id"
        assert data["nombre"] == unique_name, "Category name mismatch"
        print(f"Created category: {data['category_id']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/categories/{data['category_id']}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_create_duplicate_category_fails(self, superadmin_token):
        """POST /api/badges/categories - duplicate should fail"""
        unique_name = f"TEST_DupCat_{int(time.time())}"
        # Create first
        response1 = requests.post(f"{BASE_URL}/api/badges/categories",
            json={"nombre": unique_name},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response1.status_code == 200
        cat_id = response1.json()["category_id"]
        
        # Try duplicate
        response2 = requests.post(f"{BASE_URL}/api/badges/categories",
            json={"nombre": unique_name},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response2.status_code == 400, "Duplicate category should fail with 400"
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/categories/{cat_id}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_delete_category(self, superadmin_token):
        """DELETE /api/badges/categories/{id} - delete category"""
        # Create a category to delete
        unique_name = f"TEST_DelCat_{int(time.time())}"
        create_resp = requests.post(f"{BASE_URL}/api/badges/categories",
            json={"nombre": unique_name},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp.status_code == 200
        cat_id = create_resp.json()["category_id"]
        
        # Delete it
        delete_resp = requests.delete(f"{BASE_URL}/api/badges/categories/{cat_id}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert delete_resp.status_code == 200, f"Failed to delete category: {delete_resp.text}"
        print(f"Deleted category: {cat_id}")
        
        # Verify it's gone
        get_resp = requests.get(f"{BASE_URL}/api/badges/categories",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        categories = get_resp.json()
        assert not any(c["category_id"] == cat_id for c in categories), "Category should be deleted"


class TestBadgeFamilies:
    """Test badge families CRUD"""
    
    @pytest.fixture(scope="class")
    def superadmin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        return response.json()["token"]
    
    def test_get_families(self, superadmin_token):
        """GET /api/badges/families - list families"""
        response = requests.get(f"{BASE_URL}/api/badges/families",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code == 200, f"Failed to get families: {response.text}"
        data = response.json()
        assert isinstance(data, list), "Families should be a list"
        print(f"Found {len(data)} families")
    
    def test_create_family(self, superadmin_token):
        """POST /api/badges/families - create family"""
        unique_name = f"TEST_Fam_{int(time.time())}"
        response = requests.post(f"{BASE_URL}/api/badges/families",
            json={"nombre": unique_name},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code == 200, f"Failed to create family: {response.text}"
        data = response.json()
        assert "family_id" in data, "Response should contain family_id"
        assert data["nombre"] == unique_name, "Family name mismatch"
        print(f"Created family: {data['family_id']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/families/{data['family_id']}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_create_duplicate_family_fails(self, superadmin_token):
        """POST /api/badges/families - duplicate should fail"""
        unique_name = f"TEST_DupFam_{int(time.time())}"
        # Create first
        response1 = requests.post(f"{BASE_URL}/api/badges/families",
            json={"nombre": unique_name},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response1.status_code == 200
        fam_id = response1.json()["family_id"]
        
        # Try duplicate
        response2 = requests.post(f"{BASE_URL}/api/badges/families",
            json={"nombre": unique_name},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response2.status_code == 400, "Duplicate family should fail with 400"
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/families/{fam_id}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_delete_family(self, superadmin_token):
        """DELETE /api/badges/families/{id} - delete family"""
        unique_name = f"TEST_DelFam_{int(time.time())}"
        create_resp = requests.post(f"{BASE_URL}/api/badges/families",
            json={"nombre": unique_name},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp.status_code == 200
        fam_id = create_resp.json()["family_id"]
        
        delete_resp = requests.delete(f"{BASE_URL}/api/badges/families/{fam_id}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert delete_resp.status_code == 200, f"Failed to delete family: {delete_resp.text}"
        print(f"Deleted family: {fam_id}")


class TestBadgeCRUD:
    """Test badge CRUD with new fields"""
    
    @pytest.fixture(scope="class")
    def superadmin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def test_category(self, superadmin_token):
        """Create a test category for badge tests"""
        response = requests.post(f"{BASE_URL}/api/badges/categories",
            json={"nombre": f"TEST_BadgeCat_{int(time.time())}"},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        if response.status_code == 200:
            yield response.json()
            # Cleanup
            requests.delete(f"{BASE_URL}/api/badges/categories/{response.json()['category_id']}",
                headers={"Authorization": f"Bearer {superadmin_token}"}
            )
    
    @pytest.fixture(scope="class")
    def test_family(self, superadmin_token):
        """Create a test family for badge tests"""
        response = requests.post(f"{BASE_URL}/api/badges/families",
            json={"nombre": f"TEST_BadgeFam_{int(time.time())}"},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        if response.status_code == 200:
            yield response.json()
            # Cleanup
            requests.delete(f"{BASE_URL}/api/badges/families/{response.json()['family_id']}",
                headers={"Authorization": f"Bearer {superadmin_token}"}
            )
    
    def test_create_badge_with_new_fields(self, superadmin_token, test_category, test_family):
        """POST /api/badges/ - create badge with condicion, categoria_id, familia_id, dificultad, requisito_tipo"""
        badge_data = {
            "nombre": f"TEST_Badge_{int(time.time())}",
            "descripcion": "Test badge with new fields",
            "condicion": "Completar 5 clases de reformer",
            "categoria_id": test_category["category_id"],
            "familia_id": test_family["family_id"],
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "individual",
            "requisito_valor": 1,
            "dificultad": "2",
            "orden_familia": 1,
            "activo": True
        }
        
        response = requests.post(f"{BASE_URL}/api/badges/",
            json=badge_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code == 200, f"Failed to create badge: {response.text}"
        data = response.json()
        
        # Verify all new fields
        assert "badge_id" in data, "Response should contain badge_id"
        assert data["condicion"] == badge_data["condicion"], "Condicion mismatch"
        assert data["categoria_id"] == badge_data["categoria_id"], "Categoria_id mismatch"
        assert data["familia_id"] == badge_data["familia_id"], "Familia_id mismatch"
        assert data["dificultad"] == badge_data["dificultad"], "Dificultad mismatch"
        assert data["requisito_tipo"] == badge_data["requisito_tipo"], "Requisito_tipo mismatch"
        print(f"Created badge with new fields: {data['badge_id']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/{data['badge_id']}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_create_badge_all_requisito_tipos(self, superadmin_token):
        """Test creating badges with all requisito_tipo values"""
        tipos = ["checkins", "racha", "individual", "progresivo", "acumulativo"]
        created_badges = []
        
        for tipo in tipos:
            badge_data = {
                "nombre": f"TEST_Badge_{tipo}_{int(time.time())}",
                "descripcion": f"Test badge with requisito_tipo={tipo}",
                "condicion": "",
                "icono": "Award",
                "icono_tipo": "lucide",
                "requisito_tipo": tipo,
                "requisito_valor": 5,
                "dificultad": "1",
                "activo": True
            }
            
            response = requests.post(f"{BASE_URL}/api/badges/",
                json=badge_data,
                headers={"Authorization": f"Bearer {superadmin_token}"}
            )
            assert response.status_code == 200, f"Failed to create badge with tipo={tipo}: {response.text}"
            created_badges.append(response.json()["badge_id"])
            print(f"Created badge with requisito_tipo={tipo}")
        
        # Cleanup
        for badge_id in created_badges:
            requests.delete(f"{BASE_URL}/api/badges/{badge_id}/",
                headers={"Authorization": f"Bearer {superadmin_token}"}
            )
    
    def test_get_badges_enriched(self, superadmin_token, test_category, test_family):
        """GET /api/badges/ - returns badges enriched with categoria_nombre and familia_nombre"""
        # Create a badge with category and family
        badge_data = {
            "nombre": f"TEST_EnrichedBadge_{int(time.time())}",
            "descripcion": "Test enriched badge",
            "condicion": "",
            "categoria_id": test_category["category_id"],
            "familia_id": test_family["family_id"],
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "individual",
            "requisito_valor": 1,
            "dificultad": "3",
            "activo": True
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/badges/",
            json=badge_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp.status_code == 200
        badge_id = create_resp.json()["badge_id"]
        
        # Get all badges
        get_resp = requests.get(f"{BASE_URL}/api/badges/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert get_resp.status_code == 200
        badges = get_resp.json()
        
        # Find our badge
        our_badge = next((b for b in badges if b["badge_id"] == badge_id), None)
        assert our_badge is not None, "Created badge not found in list"
        
        # Verify enrichment
        assert "categoria_nombre" in our_badge, "Badge should have categoria_nombre"
        assert "familia_nombre" in our_badge, "Badge should have familia_nombre"
        assert our_badge["categoria_nombre"] == test_category["nombre"], "Categoria_nombre mismatch"
        assert our_badge["familia_nombre"] == test_family["nombre"], "Familia_nombre mismatch"
        print(f"Badge enriched with categoria_nombre={our_badge['categoria_nombre']}, familia_nombre={our_badge['familia_nombre']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/{badge_id}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )


class TestBadgeValidation:
    """Test POST /api/badges/validate endpoint"""
    
    @pytest.fixture(scope="class")
    def superadmin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def alumno_user_id(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        token = response.json()["token"]
        me_resp = requests.get(f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        return me_resp.json()["user_id"]
    
    @pytest.fixture(scope="class")
    def test_category_for_validation(self, superadmin_token):
        """Create a test category for validation tests"""
        response = requests.post(f"{BASE_URL}/api/badges/categories",
            json={"nombre": f"TEST_ValCat_{int(time.time())}"},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        if response.status_code == 200:
            yield response.json()
            requests.delete(f"{BASE_URL}/api/badges/categories/{response.json()['category_id']}",
                headers={"Authorization": f"Bearer {superadmin_token}"}
            )
    
    def test_validate_individual_badge(self, superadmin_token, alumno_user_id, test_category_for_validation):
        """POST /api/badges/validate - validate individual badge (direct award)"""
        # Create an individual badge
        badge_data = {
            "nombre": f"TEST_IndividualBadge_{int(time.time())}",
            "descripcion": "Test individual badge",
            "condicion": "",
            "categoria_id": test_category_for_validation["category_id"],
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "individual",
            "requisito_valor": 1,
            "dificultad": "1",
            "activo": True
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/badges/",
            json=badge_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp.status_code == 200
        badge_id = create_resp.json()["badge_id"]
        
        # Validate the badge
        validate_resp = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp.status_code == 200, f"Failed to validate individual badge: {validate_resp.text}"
        data = validate_resp.json()
        assert data["badge_earned"] == True, "Individual badge should be earned immediately"
        assert data["current_progress"] == 1
        assert data["required"] == 1
        print(f"Individual badge validated and earned: {badge_id}")
        
        # Cleanup - delete badge and user_badge
        requests.delete(f"{BASE_URL}/api/badges/{badge_id}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_validate_progresivo_badge(self, superadmin_token, alumno_user_id):
        """POST /api/badges/validate - validate progresivo badge (increments by 1)"""
        # Create a progresivo badge
        badge_data = {
            "nombre": f"TEST_ProgresivoBadge_{int(time.time())}",
            "descripcion": "Test progresivo badge",
            "condicion": "",
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "progresivo",
            "requisito_valor": 3,
            "dificultad": "2",
            "activo": True
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/badges/",
            json=badge_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp.status_code == 200
        badge_id = create_resp.json()["badge_id"]
        
        # First validation - should increment to 1
        validate_resp1 = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp1.status_code == 200, f"First validation failed: {validate_resp1.text}"
        data1 = validate_resp1.json()
        assert data1["badge_earned"] == False, "Badge should not be earned yet"
        assert data1["current_progress"] == 1, "Progress should be 1"
        assert data1["required"] == 3
        print(f"Progresivo badge progress: 1/3")
        
        # Second validation - should increment to 2
        validate_resp2 = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp2.status_code == 200
        data2 = validate_resp2.json()
        assert data2["current_progress"] == 2, "Progress should be 2"
        print(f"Progresivo badge progress: 2/3")
        
        # Third validation - should complete the badge
        validate_resp3 = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp3.status_code == 200
        data3 = validate_resp3.json()
        assert data3["badge_earned"] == True, "Badge should be earned now"
        assert data3["current_progress"] == 3
        print(f"Progresivo badge completed: 3/3")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/{badge_id}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_validate_acumulativo_badge(self, superadmin_token, alumno_user_id):
        """POST /api/badges/validate - validate acumulativo badge (increments by amount)"""
        # Create an acumulativo badge
        badge_data = {
            "nombre": f"TEST_AcumulativoBadge_{int(time.time())}",
            "descripcion": "Test acumulativo badge",
            "condicion": "",
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "acumulativo",
            "requisito_valor": 10,
            "dificultad": "3",
            "activo": True
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/badges/",
            json=badge_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp.status_code == 200
        badge_id = create_resp.json()["badge_id"]
        
        # First validation with amount=3
        validate_resp1 = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id, "amount": 3},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp1.status_code == 200, f"First validation failed: {validate_resp1.text}"
        data1 = validate_resp1.json()
        assert data1["badge_earned"] == False
        assert data1["current_progress"] == 3, "Progress should be 3"
        print(f"Acumulativo badge progress: 3/10")
        
        # Second validation with amount=7 - should complete
        validate_resp2 = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id, "amount": 7},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp2.status_code == 200
        data2 = validate_resp2.json()
        assert data2["badge_earned"] == True, "Badge should be earned now"
        assert data2["current_progress"] == 10
        print(f"Acumulativo badge completed: 10/10")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/{badge_id}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_validate_already_earned_fails(self, superadmin_token, alumno_user_id):
        """POST /api/badges/validate - badge already earned should fail with 400"""
        # Create an individual badge
        badge_data = {
            "nombre": f"TEST_AlreadyEarnedBadge_{int(time.time())}",
            "descripcion": "Test already earned badge",
            "condicion": "",
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "individual",
            "requisito_valor": 1,
            "dificultad": "1",
            "activo": True
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/badges/",
            json=badge_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp.status_code == 200
        badge_id = create_resp.json()["badge_id"]
        
        # First validation - should succeed
        validate_resp1 = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp1.status_code == 200
        
        # Second validation - should fail with 400
        validate_resp2 = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp2.status_code == 400, f"Expected 400 for already earned badge, got {validate_resp2.status_code}"
        data = validate_resp2.json()
        assert "ya tiene" in data.get("detail", "").lower() or "already" in data.get("detail", "").lower(), f"Error message should mention already earned: {data}"
        print(f"Correctly rejected already earned badge validation")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/{badge_id}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_validate_auto_type_fails(self, superadmin_token, alumno_user_id):
        """POST /api/badges/validate - auto types (checkins, racha) should fail with 400"""
        # Create a checkins badge (auto type)
        badge_data = {
            "nombre": f"TEST_AutoBadge_{int(time.time())}",
            "descripcion": "Test auto badge",
            "condicion": "",
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "checkins",
            "requisito_valor": 5,
            "dificultad": "1",
            "activo": True
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/badges/",
            json=badge_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp.status_code == 200
        badge_id = create_resp.json()["badge_id"]
        
        # Try to validate - should fail
        validate_resp = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp.status_code == 400, f"Expected 400 for auto type badge, got {validate_resp.status_code}"
        data = validate_resp.json()
        assert "no soporta" in data.get("detail", "").lower() or "manual" in data.get("detail", "").lower(), f"Error message should mention manual validation not supported: {data}"
        print(f"Correctly rejected auto type badge validation")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/{badge_id}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_validate_racha_type_fails(self, superadmin_token, alumno_user_id):
        """POST /api/badges/validate - racha type should fail with 400"""
        badge_data = {
            "nombre": f"TEST_RachaBadge_{int(time.time())}",
            "descripcion": "Test racha badge",
            "condicion": "",
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "racha",
            "requisito_valor": 7,
            "dificultad": "2",
            "activo": True
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/badges/",
            json=badge_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp.status_code == 200
        badge_id = create_resp.json()["badge_id"]
        
        validate_resp = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp.status_code == 400, f"Expected 400 for racha type badge, got {validate_resp.status_code}"
        print(f"Correctly rejected racha type badge validation")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/{badge_id}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )


class TestCategoryDailyRestriction:
    """Test category daily restriction (max 1 validation per category per day per student)"""
    
    @pytest.fixture(scope="class")
    def superadmin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def alumno_user_id(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        token = response.json()["token"]
        me_resp = requests.get(f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        return me_resp.json()["user_id"]
    
    def test_category_daily_restriction(self, superadmin_token, alumno_user_id):
        """Second validation in same category same day should fail with 400"""
        # Create a unique category for this test
        cat_resp = requests.post(f"{BASE_URL}/api/badges/categories",
            json={"nombre": f"TEST_DailyRestrictionCat_{int(time.time())}"},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert cat_resp.status_code == 200
        category_id = cat_resp.json()["category_id"]
        
        # Create two badges in the same category
        badge1_data = {
            "nombre": f"TEST_DailyBadge1_{int(time.time())}",
            "descripcion": "First badge in category",
            "condicion": "",
            "categoria_id": category_id,
            "icono": "Award",
            "icono_tipo": "lucide",
            "requisito_tipo": "individual",
            "requisito_valor": 1,
            "dificultad": "1",
            "activo": True
        }
        
        badge2_data = {
            "nombre": f"TEST_DailyBadge2_{int(time.time())}",
            "descripcion": "Second badge in category",
            "condicion": "",
            "categoria_id": category_id,
            "icono": "Star",
            "icono_tipo": "lucide",
            "requisito_tipo": "individual",
            "requisito_valor": 1,
            "dificultad": "1",
            "activo": True
        }
        
        create_resp1 = requests.post(f"{BASE_URL}/api/badges/",
            json=badge1_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp1.status_code == 200
        badge1_id = create_resp1.json()["badge_id"]
        
        create_resp2 = requests.post(f"{BASE_URL}/api/badges/",
            json=badge2_data,
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_resp2.status_code == 200
        badge2_id = create_resp2.json()["badge_id"]
        
        # First validation - should succeed
        validate_resp1 = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge1_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp1.status_code == 200, f"First validation should succeed: {validate_resp1.text}"
        print(f"First badge in category validated successfully")
        
        # Second validation in same category - should fail with 400
        validate_resp2 = requests.post(f"{BASE_URL}/api/badges/validate",
            json={"user_id": alumno_user_id, "badge_id": badge2_id},
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert validate_resp2.status_code == 400, f"Expected 400 for second validation in same category, got {validate_resp2.status_code}"
        data = validate_resp2.json()
        assert "categoría" in data.get("detail", "").lower() or "hoy" in data.get("detail", "").lower() or "mañana" in data.get("detail", "").lower(), f"Error message should mention category daily limit: {data}"
        print(f"Correctly rejected second validation in same category today")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/badges/{badge1_id}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        requests.delete(f"{BASE_URL}/api/badges/{badge2_id}/",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        requests.delete(f"{BASE_URL}/api/badges/categories/{category_id}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
