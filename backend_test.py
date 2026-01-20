#!/usr/bin/env python3
"""
Comprehensive backend API testing for Pilates Loyalty App
Tests all endpoints including auth, users, checkins, levels, badges, config, and notifications
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

class PilatesAPITester:
    def __init__(self, base_url="https://workout-loyalty.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.admin_token = None
        self.user_token = None
        self.test_user_id = None
        self.admin_user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        
    def log(self, message: str):
        """Log test messages"""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
        
    def run_test(self, name: str, method: str, endpoint: str, expected_status: int, 
                 data: Optional[Dict] = None, headers: Optional[Dict] = None, 
                 token: Optional[str] = None, use_cookies: bool = False) -> tuple[bool, Dict]:
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        cookies = {}
        
        if headers:
            test_headers.update(headers)
            
        if token:
            if use_cookies:
                cookies['session_token'] = token
            else:
                test_headers['Authorization'] = f'Bearer {token}'

        self.tests_run += 1
        self.log(f"🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, cookies=cookies, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, cookies=cookies, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, cookies=cookies, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, cookies=cookies, timeout=10)
            else:
                raise ValueError(f"Unsupported method: {method}")

            success = response.status_code == expected_status
            
            if success:
                self.tests_passed += 1
                self.log(f"✅ {name} - Status: {response.status_code}")
                try:
                    return True, response.json()
                except:
                    return True, {}
            else:
                self.log(f"❌ {name} - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    self.log(f"   Error: {error_data}")
                except:
                    self.log(f"   Response: {response.text[:200]}")
                
                self.failed_tests.append({
                    "test": name,
                    "endpoint": endpoint,
                    "expected": expected_status,
                    "actual": response.status_code,
                    "error": response.text[:200]
                })
                return False, {}

        except Exception as e:
            self.log(f"❌ {name} - Exception: {str(e)}")
            self.failed_tests.append({
                "test": name,
                "endpoint": endpoint,
                "expected": expected_status,
                "actual": "Exception",
                "error": str(e)
            })
            return False, {}

    def test_health_check(self):
        """Test basic health endpoints"""
        self.log("\n=== HEALTH CHECK TESTS ===")
        
        # Test root endpoint
        self.run_test("Root endpoint", "GET", "", 200)
        
        # Test health endpoint
        self.run_test("Health check", "GET", "health", 200)

    def test_admin_login(self):
        """Test admin login with seeded credentials"""
        self.log("\n=== ADMIN LOGIN TEST ===")
        
        success, response = self.run_test(
            "Admin login",
            "POST",
            "auth/login",
            200,
            data={"email": "admin@pilates.studio", "password": "admin123"}
        )
        
        if success and 'token' in response:
            self.admin_token = response['token']
            self.admin_user_id = response.get('user', {}).get('user_id')
            self.log(f"✅ Admin token obtained: {self.admin_token[:20]}...")
            return True
        else:
            self.log("❌ Failed to get admin token")
            return False

    def test_user_registration_and_login(self):
        """Test user registration and login flow"""
        self.log("\n=== USER REGISTRATION & LOGIN TESTS ===")
        
        # Generate unique test user
        timestamp = datetime.now().strftime("%H%M%S")
        test_email = f"test_user_{timestamp}@test.com"
        
        # Test user registration
        user_data = {
            "nombre": "Test",
            "apellido": "User",
            "email": test_email,
            "telefono": "+52 55 1234 5678",
            "password": "testpass123"
        }
        
        success, response = self.run_test(
            "User registration",
            "POST",
            "auth/register",
            200,
            data=user_data
        )
        
        if success and 'token' in response:
            self.user_token = response['token']
            self.test_user_id = response.get('user', {}).get('user_id')
            self.log(f"✅ User registered and token obtained")
        else:
            self.log("❌ User registration failed")
            return False
            
        # Test user login
        success, response = self.run_test(
            "User login",
            "POST",
            "auth/login",
            200,
            data={"email": test_email, "password": "testpass123"}
        )
        
        if success and 'token' in response:
            self.log("✅ User login successful")
            return True
        else:
            self.log("❌ User login failed")
            return False

    def test_auth_me_endpoint(self):
        """Test /auth/me endpoint"""
        self.log("\n=== AUTH ME TESTS ===")
        
        # Test with admin token
        if self.admin_token:
            success, response = self.run_test(
                "Get admin user info",
                "GET",
                "auth/me",
                200,
                token=self.admin_token
            )
            
            if success and response.get('role') in ['admin', 'gerencia']:
                self.log("✅ Admin user info retrieved correctly")
            else:
                self.log("❌ Admin user info incorrect")
        
        # Test with user token
        if self.user_token:
            success, response = self.run_test(
                "Get user info",
                "GET",
                "auth/me",
                200,
                token=self.user_token
            )
            
            if success and response.get('role') == 'alumno':
                self.log("✅ User info retrieved correctly")
            else:
                self.log("❌ User info incorrect")

    def test_levels_endpoints(self):
        """Test levels management"""
        self.log("\n=== LEVELS TESTS ===")
        
        # Get all levels
        success, levels = self.run_test(
            "Get all levels",
            "GET",
            "levels",
            200
        )
        
        if success and isinstance(levels, list) and len(levels) >= 3:
            self.log(f"✅ Found {len(levels)} levels (Bronce, Plata, Oro expected)")
            
            # Check default levels exist
            level_names = [level.get('nombre') for level in levels]
            expected_levels = ['Bronce', 'Plata', 'Oro']
            
            for expected in expected_levels:
                if expected in level_names:
                    self.log(f"✅ Level '{expected}' found")
                else:
                    self.log(f"❌ Level '{expected}' missing")
        else:
            self.log("❌ Levels not found or insufficient")

    def test_badges_endpoints(self):
        """Test badges management"""
        self.log("\n=== BADGES TESTS ===")
        
        # Get all badges
        success, badges = self.run_test(
            "Get all badges",
            "GET",
            "badges",
            200
        )
        
        if success and isinstance(badges, list) and len(badges) >= 5:
            self.log(f"✅ Found {len(badges)} badges")
            
            # Check some default badges exist
            badge_names = [badge.get('nombre') for badge in badges]
            expected_badges = ['Primer Paso', 'Comprometido', 'Alumno Regular']
            
            for expected in expected_badges:
                if expected in badge_names:
                    self.log(f"✅ Badge '{expected}' found")
                else:
                    self.log(f"❌ Badge '{expected}' missing")
        else:
            self.log("❌ Badges not found or insufficient")
            
        # Test user badges (should be empty for new user)
        if self.test_user_id:
            success, user_badges = self.run_test(
                "Get user badges",
                "GET",
                f"badges/user/{self.test_user_id}",
                200,
                token=self.user_token
            )
            
            if success and isinstance(user_badges, list):
                self.log(f"✅ User badges retrieved: {len(user_badges)} badges")
            else:
                self.log("❌ Failed to get user badges")

    def test_checkins_flow(self):
        """Test check-in creation and management"""
        self.log("\n=== CHECKINS TESTS ===")
        
        if not self.admin_token or not self.test_user_id:
            self.log("❌ Missing admin token or test user ID for checkin tests")
            return False
            
        # Admin creates check-in for user
        success, checkin = self.run_test(
            "Admin creates check-in",
            "POST",
            "checkins",
            200,
            data={"user_id": self.test_user_id},
            token=self.admin_token
        )
        
        if success and checkin.get('validated'):
            self.log("✅ Check-in created and validated")
            checkin_id = checkin.get('checkin_id')
        else:
            self.log("❌ Check-in creation failed")
            return False
            
        # Get user's check-ins
        success, checkins = self.run_test(
            "Get user check-ins",
            "GET",
            f"checkins?user_id={self.test_user_id}",
            200,
            token=self.user_token
        )
        
        if success and isinstance(checkins, list) and len(checkins) > 0:
            self.log(f"✅ User has {len(checkins)} check-ins")
        else:
            self.log("❌ Failed to retrieve user check-ins")
            
        # Admin gets all check-ins
        success, all_checkins = self.run_test(
            "Admin gets all check-ins",
            "GET",
            "checkins",
            200,
            token=self.admin_token
        )
        
        if success and isinstance(all_checkins, list):
            self.log(f"✅ Admin retrieved {len(all_checkins)} total check-ins")
        else:
            self.log("❌ Admin failed to get all check-ins")

    def test_users_management(self):
        """Test user management endpoints"""
        self.log("\n=== USERS MANAGEMENT TESTS ===")
        
        if not self.admin_token:
            self.log("❌ Missing admin token for user management tests")
            return False
            
        # Admin gets all users
        success, users = self.run_test(
            "Admin gets all users",
            "GET",
            "users/",
            200,
            token=self.admin_token,
            use_cookies=True
        )
        
        if success and isinstance(users, list) and len(users) >= 2:
            self.log(f"✅ Found {len(users)} users (admin + test user)")
        else:
            self.log("❌ Failed to get users list")
            
        # Get specific user
        if self.test_user_id:
            success, user = self.run_test(
                "Get specific user",
                "GET",
                f"users/{self.test_user_id}",
                200,
                token=self.admin_token
            )
            
            if success and user.get('user_id') == self.test_user_id:
                self.log("✅ Specific user retrieved correctly")
            else:
                self.log("❌ Failed to get specific user")

    def test_config_endpoints(self):
        """Test configuration management"""
        self.log("\n=== CONFIG TESTS ===")
        
        # Get config (public endpoint)
        success, config = self.run_test(
            "Get app config",
            "GET",
            "config",
            200
        )
        
        if success and config.get('card_description'):
            self.log("✅ App config retrieved with card description")
        else:
            self.log("❌ Failed to get app config")
            
        # Update config (admin only)
        if self.admin_token:
            success, updated_config = self.run_test(
                "Update app config",
                "PUT",
                "config",
                200,
                data={"card_description": "Test description updated"},
                token=self.admin_token
            )
            
            if success and updated_config.get('card_description') == "Test description updated":
                self.log("✅ App config updated successfully")
            else:
                self.log("❌ Failed to update app config")

    def test_notifications_endpoints(self):
        """Test notifications system"""
        self.log("\n=== NOTIFICATIONS TESTS ===")
        
        if not self.user_token:
            self.log("❌ Missing user token for notifications tests")
            return False
            
        # Get user notifications
        success, notifications = self.run_test(
            "Get user notifications",
            "GET",
            "notifications",
            200,
            token=self.user_token
        )
        
        if success and isinstance(notifications, list):
            self.log(f"✅ User has {len(notifications)} notifications")
            
            # If there are notifications, test marking as read
            if len(notifications) > 0:
                notif_id = notifications[0].get('notification_id')
                if notif_id:
                    success, _ = self.run_test(
                        "Mark notification as read",
                        "PUT",
                        f"notifications/{notif_id}/read",
                        200,
                        token=self.user_token
                    )
                    
                    if success:
                        self.log("✅ Notification marked as read")
                    else:
                        self.log("❌ Failed to mark notification as read")
        else:
            self.log("❌ Failed to get user notifications")

    def test_wallet_endpoint(self):
        """Test wallet pass generation"""
        self.log("\n=== WALLET TESTS ===")
        
        if not self.user_token or not self.test_user_id:
            self.log("❌ Missing user token or user ID for wallet tests")
            return False
            
        # Generate wallet pass
        success, pass_data = self.run_test(
            "Generate wallet pass",
            "GET",
            f"wallet/pass/{self.test_user_id}",
            200,
            token=self.user_token
        )
        
        if success and pass_data.get('type') == 'loyalty':
            self.log("✅ Wallet pass generated successfully")
        else:
            self.log("❌ Failed to generate wallet pass")

    def test_unauthorized_access(self):
        """Test that protected endpoints require authentication"""
        self.log("\n=== UNAUTHORIZED ACCESS TESTS ===")
        
        # Test accessing protected endpoint without token
        success, _ = self.run_test(
            "Access protected endpoint without token",
            "GET",
            "auth/me",
            401
        )
        
        if success:
            self.log("✅ Unauthorized access properly blocked")
        else:
            self.log("❌ Unauthorized access not properly blocked")
            
        # Test user accessing admin endpoint
        if self.user_token:
            success, _ = self.run_test(
                "User accessing admin endpoint",
                "GET",
                "users",
                403,
                token=self.user_token
            )
            
            if success:
                self.log("✅ User properly blocked from admin endpoint")
            else:
                self.log("❌ User not properly blocked from admin endpoint")

    def run_all_tests(self):
        """Run all test suites"""
        self.log("🚀 Starting Pilates Loyalty App API Tests")
        self.log(f"Testing against: {self.base_url}")
        
        # Run test suites in order
        self.test_health_check()
        
        if not self.test_admin_login():
            self.log("❌ Admin login failed - stopping critical tests")
            
        if not self.test_user_registration_and_login():
            self.log("❌ User registration/login failed - stopping user tests")
            
        self.test_auth_me_endpoint()
        self.test_levels_endpoints()
        self.test_badges_endpoints()
        self.test_checkins_flow()
        self.test_users_management()
        self.test_config_endpoints()
        self.test_notifications_endpoints()
        self.test_wallet_endpoint()
        self.test_unauthorized_access()
        
        # Print summary
        self.print_summary()
        
        return self.tests_passed == self.tests_run

    def print_summary(self):
        """Print test results summary"""
        self.log("\n" + "="*50)
        self.log("📊 TEST RESULTS SUMMARY")
        self.log("="*50)
        self.log(f"Total tests run: {self.tests_run}")
        self.log(f"Tests passed: {self.tests_passed}")
        self.log(f"Tests failed: {len(self.failed_tests)}")
        self.log(f"Success rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        
        if self.failed_tests:
            self.log("\n❌ FAILED TESTS:")
            for test in self.failed_tests:
                self.log(f"  - {test['test']}: {test['endpoint']} (Expected {test['expected']}, got {test['actual']})")
                if test['error']:
                    self.log(f"    Error: {test['error']}")
        else:
            self.log("\n🎉 ALL TESTS PASSED!")

def main():
    """Main test runner"""
    tester = PilatesAPITester()
    
    try:
        success = tester.run_all_tests()
        return 0 if success else 1
    except KeyboardInterrupt:
        tester.log("\n⚠️ Tests interrupted by user")
        return 1
    except Exception as e:
        tester.log(f"\n💥 Unexpected error: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())