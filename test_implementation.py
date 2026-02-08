"""
Test script to verify the backend integration and production-readiness implementation.
This script tests the key features that were implemented as part of the specification.
"""
import os
import sys
from pathlib import Path

# Add backend to path to import modules
sys.path.insert(0, str(Path(__file__).parent / "backend"))

def test_imports():
    """Test that all the new modules can be imported without errors"""
    try:
        from backend.schemas.response import BaseResponse, StandardResponse, PaginatedResponse
        from backend.utils.errors import BaseError, TaskNotFoundError, UnauthorizedError, InvalidTokenError, ValidationError, LoginError
        from backend.auth.dependencies import get_current_user
        from backend.auth.jwt import verify_token, create_access_token
        from backend.db import engine
        print("PASS: All modules imported successfully")
        return True
    except ImportError as e:
        print(f"FAIL: Import error: {e}")
        return False

def test_response_models():
    """Test the new response models"""
    try:
        from backend.schemas.response import BaseResponse, StandardResponse, PaginatedResponse

        # Test BaseResponse
        base_resp = BaseResponse(detail="Test error", status=400)
        assert base_resp.detail == "Test error"
        assert base_resp.status == 400

        # Test StandardResponse
        std_resp = StandardResponse(success=True, data={"test": "data"}, message="Success")
        assert std_resp.success is True
        assert std_resp.data == {"test": "data"}
        assert std_resp.message == "Success"

        # Test PaginatedResponse
        paginated_resp = PaginatedResponse(data=[{"id": 1}, {"id": 2}], total=10, limit=20, offset=0, has_next=False)
        assert paginated_resp.data == [{"id": 1}, {"id": 2}]
        assert paginated_resp.total == 10
        assert paginated_resp.has_next is False

        print("PASS: Response models work correctly")
        return True
    except Exception as e:
        print(f"FAIL: Response model test failed: {e}")
        return False

def test_error_classes():
    """Test the new error classes"""
    try:
        from backend.utils.errors import TaskNotFoundError, UnauthorizedError, InvalidTokenError, ValidationError, LoginError

        # Test that error classes can be instantiated
        try:
            raise TaskNotFoundError("test_id")
        except TaskNotFoundError:
            pass  # Expected

        try:
            raise UnauthorizedError()
        except UnauthorizedError:
            pass  # Expected

        try:
            raise InvalidTokenError()
        except InvalidTokenError:
            pass  # Expected

        try:
            raise ValidationError("Test validation error")
        except ValidationError:
            pass  # Expected

        try:
            raise LoginError()
        except LoginError:
            pass  # Expected

        print("PASS: Error classes work correctly")
        return True
    except Exception as e:
        print(f"FAIL: Error class test failed: {e}")
        return False

def test_environment_validation():
    """Test environment variable validation"""
    import os
    # Set the required environment variable for the test
    os.environ["BETTER_AUTH_SECRET"] = "test-secret-key-for-testing"

    try:
        # This should work if BETTER_AUTH_SECRET is set
        from backend.main import validate_environment
        validate_environment()
        print("PASS: Environment validation passed")
        return True
    except ValueError as e:
        print(f"FAIL: Environment validation failed: {e}")
        return False
    except Exception as e:
        print(f"FAIL: Environment validation error: {e}")
        return False

def run_all_tests():
    """Run all tests"""
    print("Running implementation verification tests...\n")

    tests = [
        ("Module imports", test_imports),
        ("Response models", test_response_models),
        ("Error classes", test_error_classes),
        ("Environment validation", test_environment_validation),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        print(f"Testing {test_name}...")
        if test_func():
            passed += 1
        print()

    print(f"Tests passed: {passed}/{total}")

    if passed == total:
        print("SUCCESS: All tests passed! Implementation is successful.")
        return True
    else:
        print("FAILURE: Some tests failed. Implementation needs fixes.")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)