"""
Test Staff CRUD Operations - Edit, Delete, Create with Brevo email
Tests for PUT /api/users/staff/{user_id}, DELETE /api/users/staff/{user_id}, POST /api/users/staff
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


class TestStaffCRUD:
    """Staff CRUD endpoint tests - superadmin only"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.created_staff_ids = []
        yield
        # Cleanup created staff
        self._cleanup_staff()
    
    def _cleanup_staff(self):
        """Clean up test-created staff members"""
        token = self._get_superadmin_token()
        if token:
            for staff_id in self.created_staff_ids:
                try:
                    self.session.delete(
                        f"{BASE_URL}/api/users/staff/{staff_id}",
                        headers={"Authorization": f"Bearer {token}"}
                    )
                except:
                    pass
    
    def _get_superadmin_token(self):
        """Get superadmin auth token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("token")
        return None
    
    def _get_alumno_token(self):
        """Get alumno auth token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("token")
        return None
    
    def _create_test_staff(self, token, suffix=""):
        """Helper to create a test staff member"""
        unique_id = str(uuid.uuid4())[:8]
        staff_data = {
            "nombre": f"TEST_Staff{suffix}",
            "apellido": f"User{suffix}",
            "email": f"test_staff_{unique_id}@test.com",
            "telefono": "1234567890",
            "password": "testpass123"
        }
        response = self.session.post(
            f"{BASE_URL}/api/users/staff",
            json=staff_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            data = response.json()
            self.created_staff_ids.append(data.get("user_id"))
            return data
        return None
    
    # ============ POST /api/users/staff Tests ============
    
    def test_create_staff_superadmin_success(self):
        """POST /api/users/staff - Superadmin can create staff"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        unique_id = str(uuid.uuid4())[:8]
        staff_data = {
            "nombre": "TEST_NewStaff",
            "apellido": "Member",
            "email": f"test_new_staff_{unique_id}@test.com",
            "telefono": "5551234567",
            "password": "newstaffpass123"
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/users/staff",
            json=staff_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "user_id" in data, "Response should contain user_id"
        assert data["nombre"] == staff_data["nombre"]
        assert data["email"] == staff_data["email"]
        assert data["role"] == "staff"
        
        # Track for cleanup
        self.created_staff_ids.append(data["user_id"])
        print(f"✓ Staff created successfully: {data['email']}")
    
    def test_create_staff_sends_welcome_email(self):
        """POST /api/users/staff - Should send welcome email via Brevo (no error)"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        unique_id = str(uuid.uuid4())[:8]
        staff_data = {
            "nombre": "TEST_EmailStaff",
            "apellido": "Brevo",
            "email": f"test_email_staff_{unique_id}@test.com",
            "telefono": "5559876543",
            "password": "emailstaffpass"
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/users/staff",
            json=staff_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Should succeed even if email fails (email is async/non-blocking)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        self.created_staff_ids.append(data["user_id"])
        print("✓ Staff creation with Brevo email completed (email sent async)")
    
    def test_create_staff_alumno_forbidden(self):
        """POST /api/users/staff - Alumno cannot create staff (403)"""
        token = self._get_alumno_token()
        assert token, "Failed to get alumno token"
        
        unique_id = str(uuid.uuid4())[:8]
        staff_data = {
            "nombre": "TEST_Forbidden",
            "apellido": "User",
            "email": f"forbidden_{unique_id}@test.com",
            "telefono": "1234567890",
            "password": "pass123"
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/users/staff",
            json=staff_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Alumno correctly forbidden from creating staff")
    
    # ============ PUT /api/users/staff/{user_id} Tests ============
    
    def test_edit_staff_superadmin_success(self):
        """PUT /api/users/staff/{user_id} - Superadmin can edit staff"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        # Create a staff member first
        staff = self._create_test_staff(token, "_edit")
        assert staff, "Failed to create test staff"
        
        # Edit the staff member
        update_data = {
            "nombre": "TEST_UpdatedName",
            "apellido": "UpdatedLastName",
            "telefono": "9999999999"
        }
        
        response = self.session.put(
            f"{BASE_URL}/api/users/staff/{staff['user_id']}",
            json=update_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify updates
        assert data["nombre"] == update_data["nombre"]
        assert data["apellido"] == update_data["apellido"]
        assert data["telefono"] == update_data["telefono"]
        print(f"✓ Staff edited successfully: {data['nombre']}")
    
    def test_edit_staff_update_email(self):
        """PUT /api/users/staff/{user_id} - Can update email"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        staff = self._create_test_staff(token, "_email_update")
        assert staff, "Failed to create test staff"
        
        unique_id = str(uuid.uuid4())[:8]
        new_email = f"updated_email_{unique_id}@test.com"
        
        response = self.session.put(
            f"{BASE_URL}/api/users/staff/{staff['user_id']}",
            json={"email": new_email},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data["email"] == new_email
        print(f"✓ Staff email updated to: {new_email}")
    
    def test_edit_staff_update_password(self):
        """PUT /api/users/staff/{user_id} - Can update password"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        staff = self._create_test_staff(token, "_password_update")
        assert staff, "Failed to create test staff"
        
        response = self.session.put(
            f"{BASE_URL}/api/users/staff/{staff['user_id']}",
            json={"password": "newpassword456"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("✓ Staff password updated successfully")
        
        # Verify new password works by logging in
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": staff["email"],
            "password": "newpassword456"
        })
        assert login_response.status_code == 200, "Login with new password should work"
        print("✓ Login with new password verified")
    
    def test_edit_staff_reject_duplicate_email(self):
        """PUT /api/users/staff/{user_id} - Should reject duplicate email"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        # Create two staff members
        staff1 = self._create_test_staff(token, "_dup1")
        staff2 = self._create_test_staff(token, "_dup2")
        assert staff1 and staff2, "Failed to create test staff"
        
        # Try to update staff2's email to staff1's email
        response = self.session.put(
            f"{BASE_URL}/api/users/staff/{staff2['user_id']}",
            json={"email": staff1["email"]},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 400, f"Expected 400 for duplicate email, got {response.status_code}"
        data = response.json()
        assert "email" in data.get("detail", "").lower() or "registrado" in data.get("detail", "").lower()
        print("✓ Duplicate email correctly rejected")
    
    def test_edit_staff_alumno_forbidden(self):
        """PUT /api/users/staff/{user_id} - Alumno cannot edit staff (403)"""
        # First create a staff as superadmin
        superadmin_token = self._get_superadmin_token()
        staff = self._create_test_staff(superadmin_token, "_alumno_edit")
        assert staff, "Failed to create test staff"
        
        # Try to edit as alumno
        alumno_token = self._get_alumno_token()
        assert alumno_token, "Failed to get alumno token"
        
        response = self.session.put(
            f"{BASE_URL}/api/users/staff/{staff['user_id']}",
            json={"nombre": "HackedName"},
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Alumno correctly forbidden from editing staff")
    
    def test_edit_staff_not_found(self):
        """PUT /api/users/staff/{user_id} - Returns 404 for non-existent staff"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        fake_id = "nonexistent_user_id_12345"
        response = self.session.put(
            f"{BASE_URL}/api/users/staff/{fake_id}",
            json={"nombre": "Test"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Non-existent staff returns 404")
    
    def test_edit_staff_no_fields_error(self):
        """PUT /api/users/staff/{user_id} - Returns 400 when no fields to update"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        staff = self._create_test_staff(token, "_no_fields")
        assert staff, "Failed to create test staff"
        
        response = self.session.put(
            f"{BASE_URL}/api/users/staff/{staff['user_id']}",
            json={},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("✓ Empty update correctly returns 400")
    
    # ============ DELETE /api/users/staff/{user_id} Tests ============
    
    def test_delete_staff_superadmin_success(self):
        """DELETE /api/users/staff/{user_id} - Superadmin can delete staff"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        staff = self._create_test_staff(token, "_delete")
        assert staff, "Failed to create test staff"
        staff_id = staff["user_id"]
        
        # Remove from cleanup list since we're deleting it
        self.created_staff_ids.remove(staff_id)
        
        response = self.session.delete(
            f"{BASE_URL}/api/users/staff/{staff_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print(f"✓ Staff deleted successfully: {staff_id}")
        
        # Verify staff no longer exists
        list_response = self.session.get(
            f"{BASE_URL}/api/users/staff",
            headers={"Authorization": f"Bearer {token}"}
        )
        staff_list = list_response.json()
        assert not any(s["user_id"] == staff_id for s in staff_list), "Deleted staff should not appear in list"
        print("✓ Deleted staff verified not in list")
    
    def test_delete_staff_alumno_forbidden(self):
        """DELETE /api/users/staff/{user_id} - Alumno cannot delete staff (403)"""
        superadmin_token = self._get_superadmin_token()
        staff = self._create_test_staff(superadmin_token, "_alumno_delete")
        assert staff, "Failed to create test staff"
        
        alumno_token = self._get_alumno_token()
        assert alumno_token, "Failed to get alumno token"
        
        response = self.session.delete(
            f"{BASE_URL}/api/users/staff/{staff['user_id']}",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Alumno correctly forbidden from deleting staff")
    
    def test_delete_staff_not_found(self):
        """DELETE /api/users/staff/{user_id} - Returns 404 for non-existent staff"""
        token = self._get_superadmin_token()
        assert token, "Failed to get superadmin token"
        
        fake_id = "nonexistent_delete_id_12345"
        response = self.session.delete(
            f"{BASE_URL}/api/users/staff/{fake_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Delete non-existent staff returns 404")


class TestStaffListEndpoint:
    """GET /api/users/staff endpoint tests"""
    
    def test_list_staff_superadmin(self):
        """GET /api/users/staff - Superadmin can list staff"""
        session = requests.Session()
        
        # Login as superadmin
        login_response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPERADMIN_EMAIL,
            "password": SUPERADMIN_PASSWORD
        })
        assert login_response.status_code == 200
        token = login_response.json().get("token")
        
        response = session.get(
            f"{BASE_URL}/api/users/staff",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        print(f"✓ Staff list retrieved: {len(data)} members")
    
    def test_list_staff_alumno_forbidden(self):
        """GET /api/users/staff - Alumno cannot list staff (403)"""
        session = requests.Session()
        
        login_response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        assert login_response.status_code == 200
        token = login_response.json().get("token")
        
        response = session.get(
            f"{BASE_URL}/api/users/staff",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Alumno correctly forbidden from listing staff")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
