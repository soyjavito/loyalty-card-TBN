import requests
import sys
import json
from datetime import datetime

class PilatesLoyaltyTester:
    def __init__(self, base_url="https://badge-tracker-12.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.admin_token = None
        self.user_token = None
        self.test_user_id = None
        self.tests_run = 0
        self.tests_passed = 0

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json() if response.text else {}
                except:
                    return success, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json() if response.text else {}
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_endpoints(self):
        """Test basic health endpoints"""
        print("\n=== TESTING HEALTH ENDPOINTS ===")
        self.run_test("API Root", "GET", "", 200)
        self.run_test("Health Check", "GET", "health", 200)

    def test_admin_login(self):
        """Test admin login with seeded credentials"""
        print("\n=== TESTING ADMIN LOGIN ===")
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data={"email": "admin@pilates.studio", "password": "admin123"}
        )
        if success and 'token' in response:
            self.admin_token = response['token']
            print(f"   Admin token obtained: {self.admin_token[:20]}...")
            return True
        return False

    def test_user_registration(self):
        """Test user registration"""
        print("\n=== TESTING USER REGISTRATION ===")
        timestamp = datetime.now().strftime('%H%M%S')
        test_user = {
            "nombre": "Test",
            "apellido": "User",
            "email": f"test_user_{timestamp}@test.com",
            "telefono": "1234567890",
            "password": "TestPass123!"
        }
        
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data=test_user
        )
        
        if success and 'user' in response:
            self.test_user_id = response['user']['user_id']
            self.user_token = response.get('token')
            print(f"   User created with ID: {self.test_user_id}")
            return True
        return False

    def test_user_login(self):
        """Test user login"""
        print("\n=== TESTING USER LOGIN ===")
        timestamp = datetime.now().strftime('%H%M%S')
        login_data = {
            "email": f"test_user_{timestamp}@test.com",
            "password": "TestPass123!"
        }
        
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data=login_data
        )
        
        if success and 'token' in response:
            self.user_token = response['token']
            return True
        return False

    def test_auth_me(self):
        """Test auth/me endpoint"""
        print("\n=== TESTING AUTH/ME ===")
        if not self.admin_token:
            print("❌ No admin token available")
            return False
            
        headers = {'Authorization': f'Bearer {self.admin_token}'}
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200,
            headers=headers
        )
        return success

    def test_levels_endpoints(self):
        """Test levels endpoints"""
        print("\n=== TESTING LEVELS ENDPOINTS ===")
        
        # Get levels (public)
        success, levels = self.run_test("Get Levels", "GET", "levels", 200)
        if success:
            print(f"   Found {len(levels)} levels")
            
        # Create level (admin only)
        if self.admin_token:
            headers = {'Authorization': f'Bearer {self.admin_token}'}
            new_level = {
                "nombre": "Test Level",
                "color_bg": "#FF0000",
                "color_text": "#FFFFFF",
                "color_border": "#000000",
                "min_checkins": 50,
                "orden": 4
            }
            self.run_test("Create Level", "POST", "levels", 200, data=new_level, headers=headers)

    def test_badges_endpoints(self):
        """Test badges endpoints"""
        print("\n=== TESTING BADGES ENDPOINTS ===")
        
        # Get badges (public)
        success, badges = self.run_test("Get Badges", "GET", "badges", 200)
        if success:
            print(f"   Found {len(badges)} badges")
            
        # Create badge (admin only)
        if self.admin_token:
            headers = {'Authorization': f'Bearer {self.admin_token}'}
            new_badge = {
                "nombre": "Test Badge",
                "descripcion": "Test badge description",
                "icono": "TestIcon",
                "requisito_tipo": "checkins",
                "requisito_valor": 15,
                "activo": True
            }
            self.run_test("Create Badge", "POST", "badges", 200, data=new_badge, headers=headers)

    def test_checkins_endpoints(self):
        """Test checkins endpoints"""
        print("\n=== TESTING CHECKINS ENDPOINTS ===")
        
        if not self.admin_token or not self.test_user_id:
            print("❌ Need admin token and test user ID")
            return False
            
        headers = {'Authorization': f'Bearer {self.admin_token}'}
        
        # Create checkin
        checkin_data = {"user_id": self.test_user_id}
        success, response = self.run_test(
            "Create Check-in",
            "POST",
            "checkins",
            200,
            data=checkin_data,
            headers=headers
        )
        
        # Get checkins
        self.run_test("Get Check-ins", "GET", "checkins", 200, headers=headers)

    def test_users_endpoints(self):
        """Test users endpoints"""
        print("\n=== TESTING USERS ENDPOINTS ===")
        
        if not self.admin_token:
            print("❌ Need admin token")
            return False
            
        headers = {'Authorization': f'Bearer {self.admin_token}'}
        
        # Get all users (admin only)
        self.run_test("Get All Users", "GET", "users", 200, headers=headers)
        
        # Get specific user
        if self.test_user_id:
            self.run_test("Get Specific User", "GET", f"users/{self.test_user_id}", 200, headers=headers)

    def test_config_endpoints(self):
        """Test config endpoints"""
        print("\n=== TESTING CONFIG ENDPOINTS ===")
        
        # Get config (public)
        self.run_test("Get Config", "GET", "config", 200)
        
        # Update config (admin only)
        if self.admin_token:
            headers = {'Authorization': f'Bearer {self.admin_token}'}
            config_update = {
                "retention_period_days": 45,
                "checkins_required_retention": 5,
                "card_description": "Updated card description"
            }
            self.run_test("Update Config", "PUT", "config", 200, data=config_update, headers=headers)

    def test_notifications_endpoints(self):
        """Test notifications endpoints"""
        print("\n=== TESTING NOTIFICATIONS ENDPOINTS ===")
        
        if not self.user_token:
            print("❌ Need user token")
            return False
            
        headers = {'Authorization': f'Bearer {self.user_token}'}
        self.run_test("Get Notifications", "GET", "notifications", 200, headers=headers)

    def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting Pilates Loyalty App Backend Tests")
        print(f"Testing against: {self.base_url}")
        
        # Basic tests
        self.test_health_endpoints()
        
        # Authentication tests
        admin_login_success = self.test_admin_login()
        user_reg_success = self.test_user_registration()
        
        if admin_login_success:
            self.test_auth_me()
        
        # Core functionality tests
        self.test_levels_endpoints()
        self.test_badges_endpoints()
        self.test_config_endpoints()
        
        # User-specific tests (require successful registration)
        if user_reg_success and admin_login_success:
            self.test_checkins_endpoints()
            self.test_users_endpoints()
            
        if user_reg_success:
            self.test_notifications_endpoints()
        
        # Print results
        print(f"\n📊 FINAL RESULTS")
        print(f"Tests passed: {self.tests_passed}/{self.tests_run}")
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"Success rate: {success_rate:.1f}%")
        
        return success_rate >= 80

def main():
    tester = PilatesLoyaltyTester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())