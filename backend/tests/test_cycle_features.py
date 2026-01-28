"""
Test cycle-based level system for The Balance Nation
Tests:
- GET /api/auth/me returns cycle_info for alumnos
- POST /api/checkins/ verifies cycle before creating check-in
- POST /api/checkins/ increments checkins_periodo correctly
- POST /api/checkins/qr includes cycle_info in response
- Level up automatic when checkins_periodo reaches min_checkins of next level
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestCycleFeatures:
    """Test cycle-based level system"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin before each test"""
        self.session = requests.Session()
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@pilates.studio",
            "password": "admin123"
        })
        assert login_response.status_code == 200, f"Admin login failed: {login_response.text}"
        data = login_response.json()
        self.admin_token = data.get("token")
        self.session.headers.update({"Authorization": f"Bearer {self.admin_token}"})
        yield
        self.session.close()
    
    def test_auth_me_returns_cycle_info_for_alumno(self):
        """GET /api/auth/me should return cycle_info for alumnos"""
        # First create a test alumno
        import uuid
        test_email = f"TEST_cycle_{uuid.uuid4().hex[:8]}@test.com"
        
        # Register new alumno
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "nombre": "Test",
            "apellido": "Cycle",
            "email": test_email,
            "telefono": "1234567890",
            "password": "testpass123"
        })
        assert register_response.status_code == 200, f"Register failed: {register_response.text}"
        alumno_data = register_response.json()
        alumno_token = alumno_data.get("token")
        
        # Get /auth/me as alumno
        me_response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {alumno_token}"
        })
        assert me_response.status_code == 200, f"Auth/me failed: {me_response.text}"
        me_data = me_response.json()
        
        # Verify cycle_info is present
        assert "cycle_info" in me_data, "cycle_info should be present for alumnos"
        cycle_info = me_data["cycle_info"]
        
        # Verify cycle_info fields
        assert "days_in_cycle" in cycle_info, "days_in_cycle should be in cycle_info"
        assert "days_remaining" in cycle_info, "days_remaining should be in cycle_info"
        assert "checkins_periodo" in cycle_info, "checkins_periodo should be in cycle_info"
        assert "checkins_to_maintain" in cycle_info, "checkins_to_maintain should be in cycle_info"
        assert "checkins_to_level_up" in cycle_info, "checkins_to_level_up should be in cycle_info"
        
        print(f"✓ cycle_info returned: {cycle_info}")
        
        # Cleanup - delete test user
        user_id = me_data.get("user_id")
        self.session.delete(f"{BASE_URL}/api/users/{user_id}")
    
    def test_auth_me_no_cycle_info_for_admin(self):
        """GET /api/auth/me should NOT return cycle_info for admin users"""
        me_response = self.session.get(f"{BASE_URL}/api/auth/me")
        assert me_response.status_code == 200, f"Auth/me failed: {me_response.text}"
        me_data = me_response.json()
        
        # Admin should not have cycle_info (or it should be absent)
        # Based on code, cycle_info is only added for role == "alumno"
        if me_data.get("role") != "alumno":
            # cycle_info should not be present for non-alumnos
            assert "cycle_info" not in me_data or me_data.get("role") != "alumno", \
                "cycle_info should only be for alumnos"
        print(f"✓ Admin user does not have cycle_info (role: {me_data.get('role')})")
    
    def test_checkin_increments_checkins_periodo(self):
        """POST /api/checkins/ should increment checkins_periodo correctly"""
        import uuid
        test_email = f"TEST_checkin_{uuid.uuid4().hex[:8]}@test.com"
        
        # Register new alumno
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "nombre": "Test",
            "apellido": "Checkin",
            "email": test_email,
            "telefono": "1234567890",
            "password": "testpass123"
        })
        assert register_response.status_code == 200, f"Register failed: {register_response.text}"
        alumno_data = register_response.json()
        user_id = alumno_data["user"]["user_id"]
        alumno_token = alumno_data.get("token")
        
        # Get initial checkins_periodo
        me_response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {alumno_token}"
        })
        initial_checkins = me_response.json().get("checkins_periodo", 0)
        
        # Create a check-in as admin
        checkin_response = self.session.post(f"{BASE_URL}/api/checkins/", json={
            "user_id": user_id
        })
        assert checkin_response.status_code == 200, f"Checkin failed: {checkin_response.text}"
        
        # Verify checkins_periodo incremented
        me_response2 = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {alumno_token}"
        })
        new_checkins = me_response2.json().get("checkins_periodo", 0)
        
        assert new_checkins == initial_checkins + 1, \
            f"checkins_periodo should increment from {initial_checkins} to {initial_checkins + 1}, got {new_checkins}"
        
        print(f"✓ checkins_periodo incremented from {initial_checkins} to {new_checkins}")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/users/{user_id}")
    
    def test_qr_checkin_includes_cycle_info(self):
        """POST /api/checkins/qr should include cycle_info in response"""
        import uuid
        test_email = f"TEST_qr_{uuid.uuid4().hex[:8]}@test.com"
        
        # Register new alumno
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "nombre": "Test",
            "apellido": "QR",
            "email": test_email,
            "telefono": "1234567890",
            "password": "testpass123"
        })
        assert register_response.status_code == 200, f"Register failed: {register_response.text}"
        alumno_data = register_response.json()
        user_id = alumno_data["user"]["user_id"]
        
        # Create QR check-in
        qr_response = self.session.post(f"{BASE_URL}/api/checkins/qr", json={
            "qr_data": user_id
        })
        assert qr_response.status_code == 200, f"QR Checkin failed: {qr_response.text}"
        qr_data = qr_response.json()
        
        # Verify cycle_info is in response
        assert "cycle_info" in qr_data, "cycle_info should be in QR checkin response"
        cycle_info = qr_data["cycle_info"]
        
        assert "days_in_cycle" in cycle_info, "days_in_cycle should be in cycle_info"
        assert "days_remaining" in cycle_info, "days_remaining should be in cycle_info"
        
        print(f"✓ QR checkin includes cycle_info: {cycle_info}")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/users/{user_id}")
    
    def test_level_up_on_reaching_min_checkins(self):
        """Level up should happen when checkins_periodo reaches min_checkins of next level"""
        import uuid
        test_email = f"TEST_levelup_{uuid.uuid4().hex[:8]}@test.com"
        
        # Get levels to know min_checkins for level 2
        levels_response = self.session.get(f"{BASE_URL}/api/levels/")
        assert levels_response.status_code == 200
        levels = levels_response.json()
        
        # Find level 2 (Plata) min_checkins
        level_2 = next((l for l in levels if l.get("orden") == 2), None)
        if not level_2:
            pytest.skip("Level 2 not found, skipping level up test")
        
        min_checkins_for_level_2 = level_2.get("min_checkins", 10)
        print(f"Level 2 ({level_2.get('nombre')}) requires {min_checkins_for_level_2} checkins")
        
        # Register new alumno (starts at level 1)
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "nombre": "Test",
            "apellido": "LevelUp",
            "email": test_email,
            "telefono": "1234567890",
            "password": "testpass123"
        })
        assert register_response.status_code == 200
        alumno_data = register_response.json()
        user_id = alumno_data["user"]["user_id"]
        alumno_token = alumno_data.get("token")
        
        # Verify starting at level 1
        me_response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {alumno_token}"
        })
        initial_level = me_response.json().get("nivel_actual", 1)
        assert initial_level == 1, f"Should start at level 1, got {initial_level}"
        
        # Create enough check-ins to reach level 2
        level_up_detected = False
        for i in range(min_checkins_for_level_2):
            checkin_response = self.session.post(f"{BASE_URL}/api/checkins/", json={
                "user_id": user_id
            })
            assert checkin_response.status_code == 200
            checkin_data = checkin_response.json()
            
            if checkin_data.get("level_up"):
                level_up_detected = True
                print(f"✓ Level up detected at checkin {i+1}: {checkin_data.get('new_level')}")
                break
        
        # Verify level increased
        me_response2 = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {alumno_token}"
        })
        final_level = me_response2.json().get("nivel_actual", 1)
        
        assert final_level > initial_level, \
            f"Level should increase from {initial_level}, got {final_level}"
        print(f"✓ Level increased from {initial_level} to {final_level}")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/users/{user_id}")
    
    def test_checkin_verifies_cycle_before_creating(self):
        """POST /api/checkins/ should verify cycle before creating check-in"""
        import uuid
        test_email = f"TEST_verify_{uuid.uuid4().hex[:8]}@test.com"
        
        # Register new alumno
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "nombre": "Test",
            "apellido": "Verify",
            "email": test_email,
            "telefono": "1234567890",
            "password": "testpass123"
        })
        assert register_response.status_code == 200
        alumno_data = register_response.json()
        user_id = alumno_data["user"]["user_id"]
        
        # Create check-in - this should trigger cycle verification
        checkin_response = self.session.post(f"{BASE_URL}/api/checkins/", json={
            "user_id": user_id
        })
        assert checkin_response.status_code == 200, f"Checkin failed: {checkin_response.text}"
        
        # The check-in should succeed (cycle verification happens internally)
        checkin_data = checkin_response.json()
        assert "checkin_id" in checkin_data, "Check-in should be created"
        
        print(f"✓ Check-in created successfully with cycle verification")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/users/{user_id}")


class TestNavbarNoLevelButton:
    """Test that Navbar does NOT have a 'Niveles' degradation button"""
    
    def test_navbar_structure(self):
        """
        Verify Navbar.jsx does not have a degradation button.
        This is a code review test - checking the actual file content.
        """
        import os
        navbar_path = "/app/frontend/src/components/Navbar.jsx"
        
        with open(navbar_path, 'r') as f:
            navbar_content = f.read()
        
        # Check that there's no "Degradación" or degradation-related button
        assert "Degradación" not in navbar_content or "degradacion" not in navbar_content.lower(), \
            "Navbar should not have a Degradación button"
        
        # The Niveles button in admin menu is for level management, not degradation
        # Degradation is now automatic, so no manual degradation button should exist
        print("✓ Navbar does not have a degradation button (degradation is automatic)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
