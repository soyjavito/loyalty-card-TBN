"""
Test cases for new features:
1. Level degradation preview and application
2. QR check-in functionality
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://badge-tracker-12.preview.emergentagent.com')

class TestDegradationFeature:
    """Tests for level degradation functionality"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin before each test"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@pilates.studio",
            "password": "admin123"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        self.token = response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_degradation_preview_endpoint(self):
        """GET /api/config/degradation-preview - Returns preview of at-risk users"""
        response = requests.get(
            f"{BASE_URL}/api/config/degradation-preview",
            headers=self.headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        # Verify response structure
        assert "retention_period_days" in data
        assert "period_start" in data
        assert "at_risk_users" in data
        assert "total_at_risk" in data
        assert "total_alumnos" in data
        
        # Verify data types
        assert isinstance(data["retention_period_days"], int)
        assert isinstance(data["at_risk_users"], list)
        assert isinstance(data["total_at_risk"], int)
        assert isinstance(data["total_alumnos"], int)
        
        print(f"Degradation preview: {data['total_at_risk']} at risk out of {data['total_alumnos']} alumnos")
    
    def test_degradation_preview_requires_auth(self):
        """GET /api/config/degradation-preview - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/config/degradation-preview")
        assert response.status_code == 401
    
    def test_check_degradation_endpoint(self):
        """POST /api/config/check-degradation - Applies degradation to at-risk users"""
        response = requests.post(
            f"{BASE_URL}/api/config/check-degradation",
            headers=self.headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        # Verify response structure
        assert "message" in data
        assert "retention_period_days" in data
        assert "degraded_users" in data
        assert "total_checked" in data
        
        # Verify data types
        assert isinstance(data["degraded_users"], list)
        assert isinstance(data["total_checked"], int)
        
        print(f"Degradation result: {len(data['degraded_users'])} users degraded")
    
    def test_check_degradation_requires_auth(self):
        """POST /api/config/check-degradation - Requires authentication"""
        response = requests.post(f"{BASE_URL}/api/config/check-degradation")
        assert response.status_code == 401


class TestQRCheckinFeature:
    """Tests for QR check-in functionality"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin and get a test user"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@pilates.studio",
            "password": "admin123"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        self.token = response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        # Get a test user (alumno)
        users_response = requests.get(
            f"{BASE_URL}/api/users/?tipo=alumnos",
            headers=self.headers
        )
        if users_response.status_code == 200:
            users = users_response.json()
            if users:
                self.test_user = users[0]
            else:
                self.test_user = None
        else:
            self.test_user = None
    
    def test_get_user_qr_data(self):
        """GET /api/qr/user/{user_id} - Returns QR data for a user"""
        if not self.test_user:
            pytest.skip("No test user available")
        
        response = requests.get(
            f"{BASE_URL}/api/qr/user/{self.test_user['user_id']}",
            headers=self.headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        # Verify response structure
        assert "qr_data" in data
        assert "display_id" in data
        assert "user_name" in data
        
        # Verify qr_data matches user_id
        assert data["qr_data"] == self.test_user["user_id"]
        assert data["display_id"] == self.test_user["numero_socio"]
        
        print(f"QR data for {data['user_name']}: {data['qr_data']}")
    
    def test_get_user_qr_data_requires_auth(self):
        """GET /api/qr/user/{user_id} - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/qr/user/test_user_id")
        assert response.status_code == 401
    
    def test_qr_checkin_with_user_id(self):
        """POST /api/checkins/qr - Check-in using user_id"""
        if not self.test_user:
            pytest.skip("No test user available")
        
        response = requests.post(
            f"{BASE_URL}/api/checkins/qr",
            headers=self.headers,
            json={"qr_data": self.test_user["user_id"]}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        # Verify response structure
        assert "checkin_id" in data
        assert "user_id" in data
        assert "method" in data
        assert "user" in data
        
        # Verify check-in details
        assert data["user_id"] == self.test_user["user_id"]
        assert data["method"] == "qr"
        assert data["validated"] == True
        
        # Verify user info in response
        assert "nombre" in data["user"]
        assert "apellido" in data["user"]
        assert "numero_socio" in data["user"]
        assert "total_checkins" in data["user"]
        
        print(f"QR check-in successful for {data['user']['nombre']} {data['user']['apellido']}")
    
    def test_qr_checkin_with_numero_socio(self):
        """POST /api/checkins/qr - Check-in using numero_socio"""
        if not self.test_user:
            pytest.skip("No test user available")
        
        response = requests.post(
            f"{BASE_URL}/api/checkins/qr",
            headers=self.headers,
            json={"qr_data": self.test_user["numero_socio"]}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert data["user_id"] == self.test_user["user_id"]
        assert data["method"] == "qr"
        
        print(f"QR check-in with numero_socio successful")
    
    def test_qr_checkin_invalid_code(self):
        """POST /api/checkins/qr - Returns 404 for invalid QR code"""
        response = requests.post(
            f"{BASE_URL}/api/checkins/qr",
            headers=self.headers,
            json={"qr_data": "INVALID_QR_CODE_12345"}
        )
        assert response.status_code == 404
        
        data = response.json()
        assert "detail" in data
        print(f"Invalid QR correctly rejected: {data['detail']}")
    
    def test_qr_checkin_empty_code(self):
        """POST /api/checkins/qr - Returns 400 for empty QR code"""
        response = requests.post(
            f"{BASE_URL}/api/checkins/qr",
            headers=self.headers,
            json={"qr_data": ""}
        )
        assert response.status_code == 400
    
    def test_qr_checkin_requires_auth(self):
        """POST /api/checkins/qr - Requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/checkins/qr",
            json={"qr_data": "test"}
        )
        assert response.status_code == 401


class TestNavbarLinks:
    """Tests for new navbar navigation links"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@pilates.studio",
            "password": "admin123"
        })
        assert response.status_code == 200
        self.token = response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_config_endpoint_exists(self):
        """GET /api/config/ - Config endpoint works"""
        response = requests.get(
            f"{BASE_URL}/api/config/",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "retention_period_days" in data
        assert "checkins_required_retention" in data
        print(f"Config: retention={data['retention_period_days']} days")
