"""
Test suite for new features:
1. Roles system (superadmin/staff)
2. Staff CRUD operations
3. Analytics endpoint
4. Permission checks
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPERADMIN_EMAIL = "admin@pilates.studio"
SUPERADMIN_PASSWORD = "admin123"
ALUMNO_EMAIL = "testalumno@test.com"
ALUMNO_PASSWORD = "test123"

# Staff test data
TEST_STAFF_EMAIL = f"staff_test_{uuid.uuid4().hex[:8]}@test.com"
TEST_STAFF_PASSWORD = "staff123"


class TestAuthRoles:
    """Test authentication and role assignment"""
    
    def test_superadmin_login_returns_correct_role(self):
        """POST /api/auth/login with admin@pilates.studio should return role=superadmin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "user" in data
        assert data["user"]["role"] == "superadmin", f"Expected superadmin role, got {data['user']['role']}"
        assert "token" in data
        print(f"✓ Superadmin login successful, role={data['user']['role']}")
    
    def test_alumno_login_returns_correct_role(self):
        """POST /api/auth/login with alumno should return role=alumno"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "user" in data
        assert data["user"]["role"] == "alumno", f"Expected alumno role, got {data['user']['role']}"
        print(f"✓ Alumno login successful, role={data['user']['role']}")


class TestStaffCRUD:
    """Test staff management endpoints (superadmin only)"""
    
    @pytest.fixture
    def superadmin_token(self):
        """Get superadmin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip("Superadmin authentication failed")
    
    @pytest.fixture
    def alumno_token(self):
        """Get alumno auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip("Alumno authentication failed")
    
    def test_create_staff_superadmin_only(self, superadmin_token):
        """POST /api/users/staff should create a staff member (superadmin only)"""
        response = requests.post(
            f"{BASE_URL}/api/users/staff",
            json={
                "nombre": "Test",
                "apellido": "Staff",
                "email": TEST_STAFF_EMAIL,
                "telefono": "5551234567",
                "password": TEST_STAFF_PASSWORD
            },
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code == 200, f"Create staff failed: {response.text}"
        data = response.json()
        assert data["role"] == "staff"
        assert data["email"] == TEST_STAFF_EMAIL
        assert "user_id" in data
        print(f"✓ Staff created successfully: {data['email']}")
        # Store for cleanup
        self.__class__.created_staff_id = data["user_id"]
    
    def test_create_staff_forbidden_for_alumno(self, alumno_token):
        """POST /api/users/staff should return 403 for alumno"""
        response = requests.post(
            f"{BASE_URL}/api/users/staff",
            json={
                "nombre": "Forbidden",
                "apellido": "Staff",
                "email": f"forbidden_{uuid.uuid4().hex[:8]}@test.com",
                "telefono": "5551234567",
                "password": "test123"
            },
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Alumno correctly forbidden from creating staff")
    
    def test_list_staff_superadmin_only(self, superadmin_token):
        """GET /api/users/staff should list all staff members (superadmin only)"""
        response = requests.get(
            f"{BASE_URL}/api/users/staff",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code == 200, f"List staff failed: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        # All returned users should have role=staff
        for staff in data:
            assert staff["role"] == "staff", f"Non-staff user in list: {staff}"
        print(f"✓ Listed {len(data)} staff members")
    
    def test_list_staff_forbidden_for_alumno(self, alumno_token):
        """GET /api/users/staff should return 403 for alumno"""
        response = requests.get(
            f"{BASE_URL}/api/users/staff",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Alumno correctly forbidden from listing staff")
    
    def test_delete_staff_superadmin_only(self, superadmin_token):
        """DELETE /api/users/staff/{user_id} should delete staff (superadmin only)"""
        # First create a staff to delete
        create_response = requests.post(
            f"{BASE_URL}/api/users/staff",
            json={
                "nombre": "ToDelete",
                "apellido": "Staff",
                "email": f"delete_test_{uuid.uuid4().hex[:8]}@test.com",
                "telefono": "5551234567",
                "password": "test123"
            },
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_response.status_code == 200
        staff_id = create_response.json()["user_id"]
        
        # Now delete
        response = requests.delete(
            f"{BASE_URL}/api/users/staff/{staff_id}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code == 200, f"Delete staff failed: {response.text}"
        print(f"✓ Staff deleted successfully: {staff_id}")
    
    def test_delete_staff_forbidden_for_alumno(self, alumno_token, superadmin_token):
        """DELETE /api/users/staff/{user_id} should return 403 for alumno"""
        # First create a staff to try to delete
        create_response = requests.post(
            f"{BASE_URL}/api/users/staff",
            json={
                "nombre": "NoDelete",
                "apellido": "Staff",
                "email": f"nodelete_{uuid.uuid4().hex[:8]}@test.com",
                "telefono": "5551234567",
                "password": "test123"
            },
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert create_response.status_code == 200
        staff_id = create_response.json()["user_id"]
        
        # Try to delete as alumno
        response = requests.delete(
            f"{BASE_URL}/api/users/staff/{staff_id}",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Alumno correctly forbidden from deleting staff")
        
        # Cleanup - delete as superadmin
        requests.delete(
            f"{BASE_URL}/api/users/staff/{staff_id}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )


class TestStaffPermissions:
    """Test staff role permissions"""
    
    @pytest.fixture
    def superadmin_token(self):
        """Get superadmin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip("Superadmin authentication failed")
    
    @pytest.fixture
    def staff_token(self, superadmin_token):
        """Create and login as staff user"""
        staff_email = f"staff_perm_{uuid.uuid4().hex[:8]}@test.com"
        staff_password = "staff123"
        
        # Create staff
        create_response = requests.post(
            f"{BASE_URL}/api/users/staff",
            json={
                "nombre": "Permission",
                "apellido": "Test",
                "email": staff_email,
                "telefono": "5551234567",
                "password": staff_password
            },
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        if create_response.status_code != 200:
            pytest.skip(f"Failed to create staff: {create_response.text}")
        
        staff_id = create_response.json()["user_id"]
        
        # Login as staff
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": staff_email,
            "password": staff_password
        })
        if login_response.status_code != 200:
            pytest.skip("Staff login failed")
        
        token = login_response.json().get("token")
        
        # Return token and cleanup info
        yield token, staff_id, superadmin_token
        
        # Cleanup - delete staff
        requests.delete(
            f"{BASE_URL}/api/users/staff/{staff_id}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_staff_can_create_checkin(self, staff_token, superadmin_token):
        """Staff user should be able to POST /api/checkins/ (create checkin)"""
        token, staff_id, admin_token = staff_token
        
        # Get an alumno to check in
        users_response = requests.get(
            f"{BASE_URL}/api/users/?tipo=alumnos",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert users_response.status_code == 200
        alumnos = users_response.json()
        if not alumnos:
            pytest.skip("No alumnos available for checkin test")
        
        alumno_id = alumnos[0]["user_id"]
        
        # Try to create checkin as staff
        response = requests.post(
            f"{BASE_URL}/api/checkins/",
            json={"user_id": alumno_id},
            headers={"Authorization": f"Bearer {token}"}
        )
        # May fail with 400 if already checked in today, but should not be 403
        assert response.status_code != 403, "Staff should be allowed to create checkins"
        if response.status_code == 200:
            print("✓ Staff successfully created checkin")
        elif response.status_code == 400:
            print("✓ Staff has permission (got 400 - likely already checked in today)")
        else:
            print(f"✓ Staff has permission (status: {response.status_code})")
    
    def test_staff_cannot_create_level(self, staff_token):
        """Staff user should NOT be able to POST /api/levels/ (403 forbidden)"""
        token, staff_id, admin_token = staff_token
        
        response = requests.post(
            f"{BASE_URL}/api/levels/",
            json={
                "nombre": "Test Level",
                "color_bg": "#000000",
                "color_text": "#ffffff",
                "color_border": "#333333",
                "min_checkins": 100,
                "orden": 99,
                "checkins_requeridos": 10
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Staff correctly forbidden from creating levels")
    
    def test_staff_cannot_update_config(self, staff_token):
        """Staff user should NOT be able to PUT /api/config/ (403 forbidden)"""
        token, staff_id, admin_token = staff_token
        
        response = requests.put(
            f"{BASE_URL}/api/config/",
            json={"retention_period_days": 30},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Staff correctly forbidden from updating config")


class TestAnalytics:
    """Test analytics endpoint"""
    
    @pytest.fixture
    def superadmin_token(self):
        """Get superadmin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip("Superadmin authentication failed")
    
    @pytest.fixture
    def staff_token(self, superadmin_token):
        """Create and login as staff user"""
        staff_email = f"staff_analytics_{uuid.uuid4().hex[:8]}@test.com"
        staff_password = "staff123"
        
        # Create staff
        create_response = requests.post(
            f"{BASE_URL}/api/users/staff",
            json={
                "nombre": "Analytics",
                "apellido": "Test",
                "email": staff_email,
                "telefono": "5551234567",
                "password": staff_password
            },
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        if create_response.status_code != 200:
            pytest.skip(f"Failed to create staff: {create_response.text}")
        
        staff_id = create_response.json()["user_id"]
        
        # Login as staff
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": staff_email,
            "password": staff_password
        })
        if login_response.status_code != 200:
            pytest.skip("Staff login failed")
        
        token = login_response.json().get("token")
        
        yield token, staff_id
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/users/staff/{staff_id}",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
    
    def test_analytics_superadmin_access(self, superadmin_token):
        """GET /api/stats/analytics should return analytics data (superadmin only)"""
        response = requests.get(
            f"{BASE_URL}/api/stats/analytics",
            headers={"Authorization": f"Bearer {superadmin_token}"}
        )
        assert response.status_code == 200, f"Analytics failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "checkins_trend" in data, "Missing checkins_trend"
        assert "level_distribution" in data, "Missing level_distribution"
        assert "retention" in data, "Missing retention"
        assert "top_alumnos" in data, "Missing top_alumnos"
        assert "badge_stats" in data, "Missing badge_stats"
        assert "checkins_by_weekday" in data, "Missing checkins_by_weekday"
        
        # Verify retention structure
        retention = data["retention"]
        assert "monthly_rate" in retention
        assert "total_alumnos" in retention
        assert "active_monthly" in retention
        
        print(f"✓ Analytics data retrieved successfully")
        print(f"  - Total alumnos: {retention['total_alumnos']}")
        print(f"  - Monthly retention: {retention['monthly_rate']}%")
        print(f"  - Top alumnos: {len(data['top_alumnos'])}")
    
    def test_analytics_forbidden_for_staff(self, staff_token):
        """Staff user should NOT access GET /api/stats/analytics (403)"""
        token, staff_id = staff_token
        
        response = requests.get(
            f"{BASE_URL}/api/stats/analytics",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Staff correctly forbidden from accessing analytics")
    
    def test_analytics_forbidden_for_alumno(self):
        """Alumno should NOT access GET /api/stats/analytics (403)"""
        # Login as alumno
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        assert login_response.status_code == 200
        token = login_response.json().get("token")
        
        response = requests.get(
            f"{BASE_URL}/api/stats/analytics",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Alumno correctly forbidden from accessing analytics")


class TestPWAFiles:
    """Test PWA manifest and service worker accessibility"""
    
    def test_manifest_accessible(self):
        """Frontend: manifest.json accessible and valid PWA manifest"""
        response = requests.get(f"{BASE_URL}/manifest.json")
        assert response.status_code == 200, f"Manifest not accessible: {response.status_code}"
        
        data = response.json()
        assert "name" in data
        assert "short_name" in data
        assert "icons" in data
        assert "start_url" in data
        assert "display" in data
        
        # Verify it's a valid PWA manifest
        assert data["display"] in ["standalone", "fullscreen", "minimal-ui", "browser"]
        assert len(data["icons"]) >= 1
        
        print(f"✓ PWA manifest valid: {data['short_name']}")
    
    def test_service_worker_accessible(self):
        """Frontend: sw.js service worker file accessible"""
        response = requests.get(f"{BASE_URL}/sw.js")
        assert response.status_code == 200, f"Service worker not accessible: {response.status_code}"
        
        content = response.text
        assert "addEventListener" in content, "Service worker missing event listeners"
        assert "fetch" in content or "install" in content, "Service worker missing core functionality"
        
        print("✓ Service worker accessible and valid")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
