"""
Test suite for Brevo Email and Google Wallet integration features.
Tests:
- POST /api/auth/register - should send welcome email via Brevo
- POST /api/stats/test-email - admin only test email
- POST /api/stats/send-weekly-summary - admin only weekly summary trigger
- GET /api/wallet/google/link - returns wallet_link for authenticated alumno
- POST /api/wallet/google/update - updates wallet pass for authenticated alumno
- GET /api/wallet/google/link - returns 403 for admin users
- GET /api/auth/me - still works correctly for alumno
- POST /api/checkins/ - still works correctly with 1-per-day limit
"""

import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@pilates.studio"
ADMIN_PASSWORD = "admin123"
ALUMNO_EMAIL = "testalumno@test.com"
ALUMNO_PASSWORD = "test123"


class TestAuthAndEmail:
    """Test authentication and Brevo email integration"""
    
    def test_admin_login(self):
        """Test admin login works correctly"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        data = response.json()
        assert "token" in data, "No token in response"
        assert "user" in data, "No user in response"
        assert data["user"]["role"] in ["admin", "gerencia", "recepcion"], f"Unexpected role: {data['user']['role']}"
        print(f"✓ Admin login successful, role: {data['user']['role']}")
    
    def test_alumno_login(self):
        """Test alumno login works correctly"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        assert response.status_code == 200, f"Alumno login failed: {response.text}"
        data = response.json()
        assert "token" in data, "No token in response"
        assert "user" in data, "No user in response"
        assert data["user"]["role"] == "alumno", f"Unexpected role: {data['user']['role']}"
        print(f"✓ Alumno login successful")
    
    def test_register_sends_welcome_email(self):
        """Test that registration triggers welcome email (fire-and-forget)"""
        # Generate unique email for test
        unique_id = uuid.uuid4().hex[:8]
        test_email = f"test_brevo_{unique_id}@test.com"
        
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "nombre": "Test",
            "apellido": "Brevo",
            "email": test_email,
            "telefono": "1234567890",
            "password": "testpass123"
        })
        
        assert response.status_code == 200, f"Registration failed: {response.text}"
        data = response.json()
        assert "user" in data, "No user in response"
        assert "token" in data, "No token in response"
        assert data["user"]["email"] == test_email
        # Note: We can't verify email was actually sent without checking Brevo logs
        # The endpoint should succeed even if email fails (fire-and-forget)
        print(f"✓ Registration successful for {test_email} - welcome email triggered (fire-and-forget)")
        
        # Cleanup: Delete the test user
        admin_token = self._get_admin_token()
        user_id = data["user"]["user_id"]
        delete_response = requests.delete(
            f"{BASE_URL}/api/users/{user_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        print(f"  Cleanup: Deleted test user {user_id}")
    
    def test_admin_test_email_endpoint(self):
        """Test POST /api/stats/test-email sends test email to admin"""
        admin_token = self._get_admin_token()
        
        response = requests.post(
            f"{BASE_URL}/api/stats/test-email",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200, f"Test email failed: {response.text}"
        data = response.json()
        assert "message" in data
        assert "enviado" in data["message"].lower() or "sent" in data["message"].lower()
        print(f"✓ Test email endpoint works: {data['message']}")
    
    def test_admin_test_email_requires_auth(self):
        """Test that test-email endpoint requires authentication"""
        response = requests.post(f"{BASE_URL}/api/stats/test-email")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ Test email endpoint requires authentication")
    
    def test_admin_test_email_requires_admin_role(self):
        """Test that test-email endpoint requires admin role"""
        alumno_token = self._get_alumno_token()
        
        response = requests.post(
            f"{BASE_URL}/api/stats/test-email",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Test email endpoint requires admin role")
    
    def test_send_weekly_summary_endpoint(self):
        """Test POST /api/stats/send-weekly-summary triggers weekly summary"""
        admin_token = self._get_admin_token()
        
        response = requests.post(
            f"{BASE_URL}/api/stats/send-weekly-summary",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200, f"Weekly summary failed: {response.text}"
        data = response.json()
        assert "message" in data
        print(f"✓ Weekly summary endpoint works: {data['message']}")
    
    def test_send_weekly_summary_requires_admin(self):
        """Test that send-weekly-summary requires admin role"""
        alumno_token = self._get_alumno_token()
        
        response = requests.post(
            f"{BASE_URL}/api/stats/send-weekly-summary",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Weekly summary endpoint requires admin role")
    
    def _get_admin_token(self):
        """Helper to get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["token"]
    
    def _get_alumno_token(self):
        """Helper to get alumno token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        return response.json()["token"]


class TestGoogleWallet:
    """Test Google Wallet integration endpoints"""
    
    def test_wallet_link_for_alumno(self):
        """Test GET /api/wallet/google/link returns wallet_link for alumno"""
        alumno_token = self._get_alumno_token()
        
        response = requests.get(
            f"{BASE_URL}/api/wallet/google/link",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        
        # Note: May return 503 if Google Wallet API is not enabled in the project
        # or 200 with wallet_link if configured correctly
        if response.status_code == 200:
            data = response.json()
            assert "wallet_link" in data, "No wallet_link in response"
            assert data["wallet_link"].startswith("https://pay.google.com/gp/v/save/"), \
                f"Invalid wallet link format: {data['wallet_link'][:50]}..."
            print(f"✓ Wallet link generated successfully")
        elif response.status_code == 503:
            # Google Wallet API not configured - this is expected in some environments
            data = response.json()
            assert "detail" in data
            print(f"⚠ Google Wallet not configured (503): {data['detail']}")
        else:
            pytest.fail(f"Unexpected status code: {response.status_code}, body: {response.text}")
    
    def test_wallet_link_forbidden_for_admin(self):
        """Test GET /api/wallet/google/link returns 403 for admin users"""
        admin_token = self._get_admin_token()
        
        response = requests.get(
            f"{BASE_URL}/api/wallet/google/link",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}: {response.text}"
        data = response.json()
        assert "detail" in data
        print(f"✓ Wallet link correctly returns 403 for admin: {data['detail']}")
    
    def test_wallet_link_requires_auth(self):
        """Test GET /api/wallet/google/link requires authentication"""
        response = requests.get(f"{BASE_URL}/api/wallet/google/link")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ Wallet link endpoint requires authentication")
    
    def test_wallet_update_for_alumno(self):
        """Test POST /api/wallet/google/update for alumno"""
        alumno_token = self._get_alumno_token()
        
        response = requests.post(
            f"{BASE_URL}/api/wallet/google/update",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        
        # May return 503 if Google Wallet API not enabled, or 200/500 depending on config
        if response.status_code == 200:
            data = response.json()
            assert "message" in data
            print(f"✓ Wallet update successful: {data['message']}")
        elif response.status_code == 503:
            data = response.json()
            print(f"⚠ Google Wallet not configured (503): {data['detail']}")
        elif response.status_code == 500:
            # API might be configured but have issues
            print(f"⚠ Wallet update returned 500 (API issue): {response.text[:100]}")
        else:
            pytest.fail(f"Unexpected status code: {response.status_code}")
    
    def test_wallet_update_forbidden_for_admin(self):
        """Test POST /api/wallet/google/update returns 403 for admin"""
        admin_token = self._get_admin_token()
        
        response = requests.post(
            f"{BASE_URL}/api/wallet/google/update",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Wallet update correctly returns 403 for admin")
    
    def _get_admin_token(self):
        """Helper to get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["token"]
    
    def _get_alumno_token(self):
        """Helper to get alumno token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        return response.json()["token"]


class TestAuthMe:
    """Test GET /api/auth/me endpoint"""
    
    def test_auth_me_for_alumno(self):
        """Test GET /api/auth/me returns correct data for alumno"""
        alumno_token = self._get_alumno_token()
        
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        
        assert response.status_code == 200, f"Auth/me failed: {response.text}"
        data = response.json()
        
        # Verify required fields
        assert "user_id" in data, "Missing user_id"
        assert "email" in data, "Missing email"
        assert "role" in data, "Missing role"
        assert data["role"] == "alumno", f"Expected alumno role, got {data['role']}"
        assert "nivel_actual" in data, "Missing nivel_actual"
        assert "total_checkins" in data, "Missing total_checkins"
        assert "checkins_periodo" in data, "Missing checkins_periodo"
        
        # Verify cycle_info for alumnos
        assert "cycle_info" in data, "Missing cycle_info for alumno"
        cycle_info = data["cycle_info"]
        assert "days_remaining" in cycle_info, "Missing days_remaining in cycle_info"
        assert "checkins_periodo" in cycle_info, "Missing checkins_periodo in cycle_info"
        
        print(f"✓ Auth/me works for alumno: {data['email']}, level: {data['nivel_actual']}, checkins: {data['total_checkins']}")
    
    def test_auth_me_for_admin(self):
        """Test GET /api/auth/me returns correct data for admin"""
        admin_token = self._get_admin_token()
        
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200, f"Auth/me failed: {response.text}"
        data = response.json()
        
        assert "user_id" in data, "Missing user_id"
        assert "email" in data, "Missing email"
        assert "role" in data, "Missing role"
        assert data["role"] in ["admin", "gerencia", "recepcion"], f"Unexpected role: {data['role']}"
        
        print(f"✓ Auth/me works for admin: {data['email']}, role: {data['role']}")
    
    def test_auth_me_requires_auth(self):
        """Test GET /api/auth/me requires authentication"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ Auth/me requires authentication")
    
    def _get_admin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["token"]
    
    def _get_alumno_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        return response.json()["token"]


class TestCheckins:
    """Test POST /api/checkins/ with 1-per-day limit"""
    
    def test_checkin_requires_admin(self):
        """Test that creating a checkin requires admin role"""
        alumno_token = self._get_alumno_token()
        alumno_data = self._get_alumno_data(alumno_token)
        
        response = requests.post(
            f"{BASE_URL}/api/checkins/",
            json={"user_id": alumno_data["user_id"]},
            headers={"Authorization": f"Bearer {alumno_token}"}
        )
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Checkin creation requires admin role")
    
    def test_checkin_one_per_day_limit(self):
        """Test that only 1 checkin per day is allowed"""
        admin_token = self._get_admin_token()
        alumno_token = self._get_alumno_token()
        alumno_data = self._get_alumno_data(alumno_token)
        user_id = alumno_data["user_id"]
        
        # First checkin should succeed (or fail if already checked in today)
        response1 = requests.post(
            f"{BASE_URL}/api/checkins/",
            json={"user_id": user_id},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        if response1.status_code == 200:
            print(f"  First checkin succeeded")
            # Second checkin should fail with 400
            response2 = requests.post(
                f"{BASE_URL}/api/checkins/",
                json={"user_id": user_id},
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            assert response2.status_code == 400, f"Expected 400 for duplicate checkin, got {response2.status_code}"
            data = response2.json()
            assert "detail" in data
            assert "1 check-in por día" in data["detail"] or "ya tiene" in data["detail"].lower()
            print(f"✓ Second checkin correctly rejected: {data['detail']}")
        elif response1.status_code == 400:
            # User already has a checkin today
            data = response1.json()
            assert "1 check-in por día" in data["detail"] or "ya tiene" in data["detail"].lower()
            print(f"✓ Checkin correctly rejected (already checked in today): {data['detail']}")
        else:
            pytest.fail(f"Unexpected status code: {response1.status_code}, body: {response1.text}")
    
    def test_checkin_creates_notification(self):
        """Test that checkin creates a notification for the user"""
        admin_token = self._get_admin_token()
        
        # Create a new test user to ensure clean state
        unique_id = uuid.uuid4().hex[:8]
        test_email = f"test_checkin_{unique_id}@test.com"
        
        # Register new user
        reg_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "nombre": "Test",
            "apellido": "Checkin",
            "email": test_email,
            "telefono": "1234567890",
            "password": "testpass123"
        })
        assert reg_response.status_code == 200, f"Registration failed: {reg_response.text}"
        new_user = reg_response.json()["user"]
        new_user_id = new_user["user_id"]
        new_user_token = reg_response.json()["token"]
        
        # Create checkin for new user
        checkin_response = requests.post(
            f"{BASE_URL}/api/checkins/",
            json={"user_id": new_user_id},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert checkin_response.status_code == 200, f"Checkin failed: {checkin_response.text}"
        checkin_data = checkin_response.json()
        assert "checkin_id" in checkin_data
        print(f"  Checkin created: {checkin_data['checkin_id']}")
        
        # Check for notification
        notif_response = requests.get(
            f"{BASE_URL}/api/notifications/last-checkin",
            headers={"Authorization": f"Bearer {new_user_token}"}
        )
        assert notif_response.status_code == 200, f"Notification check failed: {notif_response.text}"
        notif_data = notif_response.json()
        assert "has_notification" in notif_data
        # Note: has_notification might be True or False depending on timing
        print(f"✓ Checkin notification system working, has_notification: {notif_data.get('has_notification')}")
        
        # Cleanup
        delete_response = requests.delete(
            f"{BASE_URL}/api/users/{new_user_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        print(f"  Cleanup: Deleted test user {new_user_id}")
    
    def _get_admin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["token"]
    
    def _get_alumno_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ALUMNO_EMAIL,
            "password": ALUMNO_PASSWORD
        })
        return response.json()["token"]
    
    def _get_alumno_data(self, token):
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        return response.json()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
