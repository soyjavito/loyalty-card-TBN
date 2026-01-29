"""
Test suite for check-in notification features:
- P0: GET /api/notifications/last-checkin endpoint
- P0: Check-in creates 'checkin_validado' notification
- P0: Notification is marked as read automatically
- P1: Manual and QR check-in create notifications
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@pilates.studio"
ADMIN_PASSWORD = "admin123"
ALUMNO_EMAIL = "testalumno@test.com"
ALUMNO_PASSWORD = "test123"


@pytest.fixture(scope="module")
def admin_auth():
    """Get admin authentication token"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    response = session.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    assert response.status_code == 200, f"Admin login failed: {response.text}"
    return response.json().get("token")


@pytest.fixture(scope="module")
def alumno_auth():
    """Get alumno authentication token and user_id"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    response = session.post(f"{BASE_URL}/api/auth/login", json={
        "email": ALUMNO_EMAIL,
        "password": ALUMNO_PASSWORD
    })
    assert response.status_code == 200, f"Alumno login failed: {response.text}"
    token = response.json().get("token")
    
    # Get user_id
    me_response = session.get(
        f"{BASE_URL}/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert me_response.status_code == 200
    user_id = me_response.json().get("user_id")
    
    return {"token": token, "user_id": user_id}


class TestCheckinNotificationsP0:
    """P0: Critical check-in notification tests"""
    
    def test_last_checkin_endpoint_exists(self, alumno_auth):
        """P0: GET /api/notifications/last-checkin endpoint exists and works for alumnos"""
        response = requests.get(
            f"{BASE_URL}/api/notifications/last-checkin",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        assert response.status_code == 200, f"Endpoint failed: {response.text}"
        data = response.json()
        assert "has_notification" in data, "Response should have 'has_notification' field"
        print(f"✓ P0: GET /api/notifications/last-checkin works - has_notification: {data['has_notification']}")
    
    def test_last_checkin_endpoint_returns_false_for_admin(self, admin_auth):
        """P0: GET /api/notifications/last-checkin returns has_notification=False for admin"""
        response = requests.get(
            f"{BASE_URL}/api/notifications/last-checkin",
            headers={"Authorization": f"Bearer {admin_auth}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("has_notification") == False, "Admin should not receive checkin notifications"
        print("✓ P0: Admin correctly gets has_notification=False")
    
    def test_manual_checkin_creates_notification(self, admin_auth, alumno_auth):
        """P0: When admin creates a check-in, a 'checkin_validado' notification is created"""
        # First, mark all existing notifications as read
        requests.put(
            f"{BASE_URL}/api/notifications/read-all",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        # Admin creates a check-in for the alumno
        checkin_response = requests.post(
            f"{BASE_URL}/api/checkins/",
            json={"user_id": alumno_auth['user_id']},
            headers={
                "Authorization": f"Bearer {admin_auth}",
                "Content-Type": "application/json"
            }
        )
        
        assert checkin_response.status_code == 200, f"Check-in creation failed: {checkin_response.text}"
        checkin_data = checkin_response.json()
        print(f"✓ Check-in created: {checkin_data.get('checkin_id')}")
        
        # Now check if alumno can get the notification
        notification_response = requests.get(
            f"{BASE_URL}/api/notifications/last-checkin",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        assert notification_response.status_code == 200
        notification_data = notification_response.json()
        
        assert notification_data.get("has_notification") == True, "Alumno should have a checkin notification"
        assert "notification" in notification_data, "Response should contain notification data"
        assert notification_data["notification"]["tipo"] == "checkin_validado", "Notification type should be 'checkin_validado'"
        
        # Verify extra_data contains checkin info
        extra_data = notification_data["notification"].get("extra_data", {})
        assert "checkin_id" in extra_data, "extra_data should contain checkin_id"
        assert "total_checkins" in extra_data, "extra_data should contain total_checkins"
        assert "nivel_nombre" in extra_data, "extra_data should contain nivel_nombre"
        
        print(f"✓ P0: Manual check-in created 'checkin_validado' notification with extra_data")
        print(f"  - checkin_id: {extra_data.get('checkin_id')}")
        print(f"  - total_checkins: {extra_data.get('total_checkins')}")
        print(f"  - nivel_nombre: {extra_data.get('nivel_nombre')}")
    
    def test_notification_marked_as_read_automatically(self, admin_auth, alumno_auth):
        """P0: When alumno gets the notification, it's marked as read automatically"""
        # Mark all existing notifications as read first
        requests.put(
            f"{BASE_URL}/api/notifications/read-all",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        # Admin creates a check-in
        requests.post(
            f"{BASE_URL}/api/checkins/",
            json={"user_id": alumno_auth['user_id']},
            headers={
                "Authorization": f"Bearer {admin_auth}",
                "Content-Type": "application/json"
            }
        )
        
        # First call - should get the notification
        first_response = requests.get(
            f"{BASE_URL}/api/notifications/last-checkin",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        assert first_response.status_code == 200
        first_data = first_response.json()
        assert first_data.get("has_notification") == True, "First call should have notification"
        
        # Second call - notification should be marked as read, so no new notification
        second_response = requests.get(
            f"{BASE_URL}/api/notifications/last-checkin",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        assert second_response.status_code == 200
        second_data = second_response.json()
        assert second_data.get("has_notification") == False, "Second call should not have notification (already read)"
        
        print("✓ P0: Notification is automatically marked as read after first retrieval")


class TestCheckinNotificationsP1:
    """P1: Additional check-in notification tests"""
    
    def test_qr_checkin_creates_notification(self, admin_auth, alumno_auth):
        """P1: QR check-in also creates 'checkin_validado' notification"""
        # Mark all existing notifications as read
        requests.put(
            f"{BASE_URL}/api/notifications/read-all",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        # Admin creates a QR check-in
        qr_response = requests.post(
            f"{BASE_URL}/api/checkins/qr",
            json={"qr_data": alumno_auth['user_id']},
            headers={
                "Authorization": f"Bearer {admin_auth}",
                "Content-Type": "application/json"
            }
        )
        
        assert qr_response.status_code == 200, f"QR check-in failed: {qr_response.text}"
        qr_data = qr_response.json()
        print(f"✓ QR Check-in created: {qr_data.get('checkin_id')}")
        
        # Check if alumno gets the notification
        notification_response = requests.get(
            f"{BASE_URL}/api/notifications/last-checkin",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        assert notification_response.status_code == 200
        notification_data = notification_response.json()
        
        assert notification_data.get("has_notification") == True, "Alumno should have a checkin notification from QR"
        assert notification_data["notification"]["tipo"] == "checkin_validado"
        
        print("✓ P1: QR check-in creates 'checkin_validado' notification")
    
    def test_notification_contains_user_data(self, admin_auth, alumno_auth):
        """P1: Notification response contains user_data for display"""
        # Mark all existing notifications as read
        requests.put(
            f"{BASE_URL}/api/notifications/read-all",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        # Admin creates a check-in
        requests.post(
            f"{BASE_URL}/api/checkins/",
            json={"user_id": alumno_auth['user_id']},
            headers={
                "Authorization": f"Bearer {admin_auth}",
                "Content-Type": "application/json"
            }
        )
        
        # Get notification
        response = requests.get(
            f"{BASE_URL}/api/notifications/last-checkin",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "user_data" in data, "Response should contain user_data"
        user_data = data["user_data"]
        
        assert "nombre" in user_data, "user_data should contain nombre"
        assert "apellido" in user_data, "user_data should contain apellido"
        assert "total_checkins" in user_data, "user_data should contain total_checkins"
        assert "nivel_nombre" in user_data, "user_data should contain nivel_nombre"
        
        print(f"✓ P1: Notification contains user_data for display:")
        print(f"  - nombre: {user_data.get('nombre')}")
        print(f"  - apellido: {user_data.get('apellido')}")
        print(f"  - total_checkins: {user_data.get('total_checkins')}")
        print(f"  - nivel_nombre: {user_data.get('nivel_nombre')}")


class TestBadgesDisplay:
    """Test badges display for alumno dashboard"""
    
    def test_get_user_badges(self, alumno_auth):
        """P1: Alumno can get their completed badges"""
        # Get user badges
        badges_response = requests.get(
            f"{BASE_URL}/api/badges/user/{alumno_auth['user_id']}",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        assert badges_response.status_code == 200
        badges = badges_response.json()
        
        print(f"✓ P1: User has {len(badges)} completed badges")
        for badge in badges:
            print(f"  - {badge.get('badge_nombre', 'Unknown')} (earned: {badge.get('earned_at', 'N/A')})")
    
    def test_get_all_badges(self, alumno_auth):
        """P1: Can get all available badges"""
        response = requests.get(
            f"{BASE_URL}/api/badges/",
            headers={"Authorization": f"Bearer {alumno_auth['token']}"}
        )
        
        assert response.status_code == 200
        badges = response.json()
        
        assert len(badges) > 0, "Should have at least one badge defined"
        
        for badge in badges:
            assert "badge_id" in badge
            assert "nombre" in badge
            assert "descripcion" in badge
            assert "icono" in badge
            assert "requisito_tipo" in badge
            assert "requisito_valor" in badge
        
        print(f"✓ P1: Retrieved {len(badges)} badges with all required fields")


class TestEndpointAuthentication:
    """Test authentication requirements for endpoints"""
    
    def test_last_checkin_requires_auth(self):
        """Endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/notifications/last-checkin")
        assert response.status_code == 401, "Should require authentication"
        print("✓ GET /api/notifications/last-checkin requires authentication")
    
    def test_checkins_requires_admin(self, alumno_auth):
        """POST /api/checkins/ requires admin role"""
        # Try to create checkin as alumno
        response = requests.post(
            f"{BASE_URL}/api/checkins/",
            json={"user_id": "some_user_id"},
            headers={
                "Authorization": f"Bearer {alumno_auth['token']}",
                "Content-Type": "application/json"
            }
        )
        
        assert response.status_code == 403, "Alumno should not be able to create checkins"
        print("✓ POST /api/checkins/ requires admin role")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
